"""Bridge to YouTube Music through Pear Desktop's API Server plugin.

Pear Desktop (https://github.com/pear-devs/pear-desktop) is a free, open
source desktop app for YouTube Music. Its "API Server" plugin listens on the
local network (port 26538 by default) and lets other apps read the song,
control playback and edit the queue. YouTube Music itself offers no such
API; Pear is the door the community built.

The first time VibeDeck connects, Pear shows a window asking to allow it.
The token it gives back is kept in vibedeck-pear.json (next to config.json).

The bridge answers with the same shape the Sonos bridge used, so the server,
Auto-DJ and console stay the same. "tidal_id" is kept as the field name for
the track id; here it holds the YouTube videoId.
"""

from __future__ import annotations

import json
import logging
import socket
import threading
import time
from pathlib import Path

import requests

from .ytmusic_client import VIDEO_ID, _secs

log = logging.getLogger("vibedeck.pear")

API = "/api/v1"


def _text(obj) -> str:
    if not obj:
        return ""
    if isinstance(obj, str):
        return obj
    if obj.get("simpleText"):
        return obj["simpleText"]
    return "".join(r.get("text", "") for r in obj.get("runs") or [])


def _renderer(item: dict) -> dict | None:
    if "playlistPanelVideoRenderer" in item:
        return item["playlistPanelVideoRenderer"]
    w = item.get("playlistPanelVideoWrapperRenderer")
    if w:
        return ((w.get("primaryRenderer") or {}).get("playlistPanelVideoRenderer"))
    return None


def parse_queue(raw: dict | None) -> tuple[list[dict], int]:
    """Pear's /queue answer (YouTube Music's own panel data) ->
    ([{n, id, title, artist, art, duration}], current 1-based position)."""
    items, current = [], 0
    for it in (raw or {}).get("items") or []:
        r = _renderer(it)
        if not r or not r.get("videoId"):
            continue   # automix preview and other non-song rows
        thumbs = ((r.get("thumbnail") or {}).get("thumbnails")) or []
        byline = _text(r.get("shortBylineText")) or _text(r.get("longBylineText")).split(" • ")[0]
        items.append({
            "n": len(items) + 1,
            "id": r["videoId"],
            "title": _text(r.get("title")),
            "artist": byline,
            "art": thumbs[-1].get("url", "") if thumbs else f"https://i.ytimg.com/vi/{r['videoId']}/hqdefault.jpg",
            "duration": _secs(_text(r.get("lengthText"))) or 0,
        })
        if r.get("selected"):
            current = len(items)
    return items, current


QUIET_PAUSE = 1.5   # seconds of total silence that count as a pause


class PearBridge:
    def __init__(self, host: str = "127.0.0.1", port: int = 26538, token_file: Path | None = None,
                 session: requests.Session | None = None, client_id: str = "", mixer=None):
        self.host = (host or "127.0.0.1").strip()
        self.port = int(port or 26538)
        self.base = f"http://{self.host}:{self.port}"
        self.http = session or requests.Session()
        self.client_id = client_id or f"VibeDeck-Rebel-{socket.gethostname()}"[:64]
        self.token_file = Path(token_file) if token_file else None
        self.room = "YouTube Music"
        self._token = self._load_token()
        self._lock = threading.Lock()
        self._auth_lock = threading.Lock()
        self._asking = False          # an Allow window is open in Pear right now
        self._auth_error = ""
        self._q_cache: tuple[float, list[dict], int] | None = None
        # Pear's API only refreshes the time and volume on some page events,
        # so VibeDeck keeps its own clock and remembers the volume it set.
        self._clock = {"vid": None, "pos": 0.0, "at": 0.0, "reported": None, "playing": False}
        self._quiet_since = None  # when Pear's sound went silent while its API still says "playing"
        self._vol = {"reported": None, "mine": None}
        if mixer is None and self.host in ("127.0.0.1", "localhost", "::1"):
            from . import win_volume
            mixer = win_volume if win_volume.available() else None
        self.mixer = mixer        # Windows mixer slider of the Pear app (same PC only)

    # ------------------------------------------------------------- auth
    def _load_token(self) -> str:
        if self.token_file and self.token_file.is_file():
            try:
                d = json.loads(self.token_file.read_text(encoding="utf-8"))
                if d.get("base") == self.base:
                    return d.get("token", "")
            except (OSError, ValueError):
                pass
        return ""

    def _save_token(self, tok: str):
        if not self.token_file:
            return
        try:
            self.token_file.write_text(json.dumps({"base": self.base, "token": tok}), encoding="utf-8")
        except OSError as e:
            log.warning("could not keep the Pear token: %s", e)

    def _ask_in_background(self):
        """Pear keeps the request open until someone presses Allow or Deny, so
        ask from a side thread; the console and the deck keep answering."""
        with self._auth_lock:
            if self._asking:
                return
            self._asking = True
        log.warning("Pear Desktop is asking for permission: press 'Allow' in Pear's window "
                    "(it may be behind other windows).")

        def run():
            try:
                self.authorize()
                self._auth_error = ""
            except Exception as e:  # noqa: BLE001
                self._auth_error = str(e)
                log.warning("Pear Desktop permission: %s", e)
            finally:
                self._asking = False
        threading.Thread(target=run, name="pear-auth", daemon=True).start()

    def authorize(self) -> str:
        """Ask Pear for a token. Pear shows an Allow/Deny window the first time."""
        r = self.http.post(f"{self.base}/auth/{self.client_id}", timeout=300)
        if r.status_code == 403:
            raise RuntimeError("Pear Desktop denied access. Press 'Allow' in Pear's window, then try again.")
        r.raise_for_status()
        tok = r.json().get("accessToken", "")
        self._save_token(tok)          # on disk first, then in use
        self._token = tok
        log.info("Pear Desktop authorized VibeDeck")
        return self._token

    def _req(self, method: str, path: str, body: dict | None = None, retry: bool = True):
        headers = {"Authorization": f"Bearer {self._token}"} if self._token else {}
        try:
            r = self.http.request(method, self.base + API + path, json=body, headers=headers, timeout=6)
        except requests.ConnectionError as e:
            raise RuntimeError(
                f"Pear Desktop is not answering at {self.base}. Open Pear and turn on "
                "Plugins → API Server.") from e
        if r.status_code in (401, 403):
            if f"Bearer {self._token}" != headers.get("Authorization", "") and self._token and retry:
                return self._req(method, path, body, retry=False)   # a new token just arrived
            self._ask_in_background()
            raise RuntimeError(self._auth_error or "Waiting for permission: press 'Allow' in Pear Desktop.")
        if r.status_code == 204 or not r.content:
            return None
        r.raise_for_status()
        return r.json()

    # ------------------------------------------------------------ rooms
    def rooms(self) -> list[dict]:
        return [{"name": self.room, "label": "YouTube Music · Pear"}]

    def set_room(self, name: str):
        pass

    # ------------------------------------------------------------- queue
    def _queue(self, fresh: bool = False) -> tuple[list[dict], int]:
        with self._lock:
            hit = self._q_cache
        if hit and not fresh and time.time() - hit[0] < 2.5:
            return hit[1], hit[2]
        items, cur = parse_queue(self._req("GET", "/queue"))
        with self._lock:
            self._q_cache = (time.time(), items, cur)
        return items, cur

    def _forget_queue(self):
        with self._lock:
            self._q_cache = None

    # ------------------------------------------------------------ clock
    def _position(self, vid: str, reported: float, playing: bool, duration: int) -> int:
        c, now = self._clock, time.time()
        est = c["pos"] + ((now - c["at"]) if c["playing"] else 0)
        if vid != c["vid"]:
            c.update(vid=vid, pos=float(reported or 0), at=now, reported=reported, playing=playing)
        elif reported != c["reported"]:
            c.update(pos=float(reported or 0), at=now, reported=reported, playing=playing)   # Pear moved: trust it
        elif playing != c["playing"]:
            if not playing and self._quiet_since:                                         # paused when the sound stopped,
                est -= max(0.0, now - self._quiet_since)                                  # not when we noticed it
            c.update(pos=max(0.0, est), at=now, playing=playing)                            # freeze / resume
        pos = c["pos"] + ((now - c["at"]) if c["playing"] else 0)
        return int(min(pos, duration) if duration else pos)

    def _silent_pause(self, now: float | None = None) -> bool:
        """Pear says it's playing, but has it been fully silent for 1.5 s?
        (A pause made from Pear, the media keys or Windows isn't always
        reported by its API; the app's sound level tells the truth.)"""
        try:
            loud = self.mixer.sounding()
        except Exception as e:  # noqa: BLE001
            log.debug("mixer meter unavailable: %s", e)
            loud = None
        now = time.time() if now is None else now
        if loud is not False:
            self._quiet_since = None
            return False
        if self._quiet_since is None:
            self._quiet_since = now
        return now - self._quiet_since >= QUIET_PAUSE

    def _volume(self, reported):
        v = self._vol
        if reported != v["reported"]:      # Pear really reported a change
            v["reported"] = reported
            if v["mine"] is None or reported not in (0, None):
                v["mine"] = None
                return reported
        return v["mine"] if v["mine"] is not None else reported

    # ------------------------------------------------------------- state
    def state(self, queue_preview: int = 5) -> dict:
        song = self._req("GET", "/song") or {}
        try:
            items, cur = self._queue()
        except Exception as e:  # noqa: BLE001
            log.debug("queue unavailable: %s", e)
            items, cur = [], 0
        vid = song.get("videoId") or ""
        if vid and (not cur or items[cur - 1]["id"] != vid):
            cur = next((i["n"] for i in items if i["id"] == vid), cur)
        vol = None
        if self.mixer:
            try:
                vol = self.mixer.get()
            except Exception as e:  # noqa: BLE001
                log.debug("mixer volume unavailable: %s", e)
        if vol is None:
            try:
                vol = self._volume((self._req("GET", "/volume") or {}).get("state"))
            except Exception:  # noqa: BLE001
                vol = self._vol["mine"]
        nxt = [{"title": i["title"], "artist": i["artist"], "art": i["art"]}
               for i in items[cur:cur + queue_preview]] if queue_preview else []
        playing = bool(song) and not song.get("isPaused")
        if playing and self.mixer and hasattr(self.mixer, "sounding"):
            playing = not self._silent_pause()
        duration = int(song.get("songDuration") or 0)
        position = self._position(vid, song.get("elapsedSeconds"), playing, duration) if vid else 0
        return {
            "room": self.room,
            "state": "PLAYING" if playing else ("PAUSED_PLAYBACK" if song else "STOPPED"),
            "title": song.get("title", ""),
            "artist": song.get("artist", ""),
            "album": song.get("album") or "",
            "art": song.get("imageSrc") or (f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg" if vid else ""),
            "position": position,
            "duration": duration,
            "uri": song.get("url", ""),
            "tidal_id": vid or None,          # the track id (YouTube videoId)
            "from_queue": bool(items),
            "queue_pos": cur,
            "next": nxt,
            "queue_left": max(0, len(items) - cur) if items else None,
            "volume": vol,
            "speaker_ip": self.host,
        }

    def queue_list(self, max_items: int = 300) -> dict:
        st = self.state(queue_preview=0)
        items, cur = self._queue()
        return {"from_queue": bool(items), "current": cur,
                "position": st["position"], "duration": st["duration"],
                "items": [dict(i, tidal_id=i["id"]) for i in items[:max_items]]}

    def upcoming_ids(self) -> list[str]:
        items, cur = self._queue(fresh=True)
        return [i["id"] for i in items[cur:]]

    def queue_ids(self, max_items: int = 1000) -> set[str]:
        items, _ = self._queue()
        return {i["id"] for i in items[:max_items]}

    # ---------------------------------------------------------- controls
    def control(self, action: str, value=None):
        if action == "play":
            self._req("POST", "/play")
        elif action == "pause":
            self._req("POST", "/pause")
        elif action == "toggle":
            self._req("POST", "/toggle-play")
        elif action == "next":
            self._req("POST", "/next")
        elif action == "previous":
            self._req("POST", "/previous")
        elif action == "seek":
            s = max(0, int(float(value)))
            self._req("POST", "/seek-to", {"seconds": s})
            self._clock.update(pos=float(s), at=time.time())
        elif action == "volume":
            v = max(0, min(100, int(value)))
            handled = False
            if self.mixer:
                try:
                    handled = self.mixer.set(v)
                except Exception as e:  # noqa: BLE001
                    log.debug("mixer volume failed: %s", e)
            if not handled:
                self._req("POST", "/volume", {"volume": v})
            self._vol["mine"] = v
        else:
            raise ValueError(f"unknown action {action}")
        self._forget_queue()

    # ------------------------------------------------------------ queueing
    def enqueue_tidal(self, track_id: str, mode: str = "next", title: str = "",
                      artist: str = "", album: str = "", art: str = "") -> dict:
        """mode: 'next' | 'end' | 'now'. (Name kept from the Sonos bridge.)"""
        vid = str(track_id)
        if not VIDEO_ID.match(vid):
            raise ValueError("invalid YouTube Music video id")
        items, cur = self._queue(fresh=True)
        where = "INSERT_AT_END" if mode == "end" else "INSERT_AFTER_CURRENT_VIDEO"
        self._req("POST", "/queue", {"videoId": vid, "insertPosition": where})
        self._forget_queue()
        if mode == "now":
            self._req("POST", "/next")
        added_at = cur + 1 if where == "INSERT_AFTER_CURRENT_VIDEO" else len(items) + 1
        try:   # where did it land, really?
            after, cur2 = self._queue(fresh=True)
            spots = [i["n"] for i in after if i["id"] == vid and i["n"] > (cur2 or 0)]
            if spots:
                added_at, cur = spots[0], cur2
        except Exception as e:  # noqa: BLE001
            log.debug("queue re-read failed: %s", e)
        eta = None
        if mode != "now" and cur and added_at > cur:
            try:
                st = self.state(queue_preview=0)
                left = max(0, st["duration"] - st["position"])
                q, _ = self._queue()
                eta = left + sum(i["duration"] for i in q if cur < i["n"] < added_at)
            except Exception as e:  # noqa: BLE001
                log.debug("eta unavailable: %s", e)
        return {"ok": True, "position": added_at, "mode": mode, "note": "",
                "current": cur, "ahead": max(0, added_at - cur - 1) if cur else None, "eta": eta}
