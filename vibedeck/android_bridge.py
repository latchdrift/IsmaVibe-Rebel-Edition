"""Plays through a music app on this same Android phone or tablet.

In the Android app of IsmaVibe Rebel Edition the player is the YouTube Music
app itself (Premium: without it, YouTube Music pauses when it isn't on
screen). The Android side (MediaBridge.kt) reads and controls it through
Android's public media session API, like a Bluetooth remote or Android Auto.

What a remote can't do is put songs in the app's own queue. So IsmaVibe
keeps its own queue here and starts each song itself when the current one
is about to end. To start one particular song it tries the standard ways
Android offers (play-from-search, the song's link, play-from-URI, the
Assistant's intent), checks which one really changed the song and
remembers it for next time.
"""

from __future__ import annotations

import json
import logging
import re
import threading
import time

from .explore import norm, same_artist

log = logging.getLogger("vibedeck.android")

VIDEO_ID = re.compile(r"^[A-Za-z0-9_-]{11}$")

# One entry per player app. The methods are tried in this order until one works.
YTMUSIC = {
    "name": "YouTube Music",
    "jclass": "io.github.latchdrift.vibedeckrebel.MediaBridge",
    # media_id is only tried once IsmaVibe has learned how the app writes its ids
    "methods": ("media_id", "search", "link", "uri_web", "intent"),
    "valid_id": lambda i: bool(VIDEO_ID.match(i)),
}
WAIT = {"media_id": 6.0, "search": 7.0, "link": 9.0, "uri_web": 6.0, "intent": 9.0}
END_MS = 1500          # start the next song this close to the end
JUMP_WINDOW_MS = 12000  # the app moved on by itself this close to the end: our song wins


def same_title(wanted: str, found: str) -> bool:
    """'Enter Sandman' vs 'Enter Sandman (Remastered 2021)'."""
    a, b = norm(wanted), norm(found)
    if not a or not b:
        return (wanted or "").strip().lower() == (found or "").strip().lower()
    return a == b or b.startswith(a + " ") or a.startswith(b + " ")


def _mb(app: dict):
    from java import jclass   # Chaquopy, only inside the app
    return jclass(app["jclass"])


def pick(cands: list[dict], artist: str, title: str) -> dict | None:
    """Best catalog result for what the app is playing: same title and artist first,
    then same title (featured artists are written differently by each app), then
    the same artist with a title that starts the same way."""
    for c in cands:
        if same_title(title, c.get("title", "")) and same_artist(artist, c.get("artist", "")):
            return c
    for c in cands:
        if same_title(title, c.get("title", "")):
            return c
    a = norm(title)[:12]
    for c in cands:
        if a and same_artist(artist, c.get("artist", "")) and norm(c.get("title", "")).startswith(a):
            return c
    return None


class AndroidBridge:

    def __init__(self, resolver=None, method: str = "", on_method=None, mb=None,
                 interval: float = 0.5, start: bool = True, picker=None, app: dict = YTMUSIC):
        self.app = app
        self.room = app["name"]
        self.mb = mb or _mb(app)
        self.resolver = resolver          # (artist, title) -> catalog track dict or None
        self.method = method if method in app["methods"] else ""
        self.on_method = on_method        # called when a working method is found
        self.queue: list[dict] = []       # IsmaVibe's own "up next"
        self.played: list[str] = []       # ids started by IsmaVibe this session
        self.current: dict | None = None  # the song IsmaVibe started last
        self.error = ""
        self.busy = False
        self.starting = None              # {"title", "artist"} while IsmaVibe starts a song
        self.attempts: list[dict] = []    # last tries, for /api/diag
        self.mid_tpl = ""                 # how the app writes media ids, e.g. "{id}" or "vid:{id}"
        self.last_lookup = ""             # last catalog lookup problem, for /api/diag
        self.picker = picker              # state -> best suggestion (for ⏭ with an empty queue)
        self.history: list[dict] = []     # songs IsmaVibe started, for ⏮
        self._ids: dict[str, dict | None] = {}
        self._resolving: set[str] = set()
        self._lock = threading.RLock()
        self._last = None                 # (key, remaining_ms, state) of the previous look
        self._stop = threading.Event()
        self.interval = interval
        if start:
            threading.Thread(target=self._watch, name="vibedeck-android", daemon=True).start()

    # ---------------------------------------------------------------- raw
    def raw(self) -> dict:
        try:
            return json.loads(str(self.mb.state()))
        except Exception as e:  # noqa: BLE001
            log.debug("media state unavailable: %s", e)
            return {}

    def has_access(self) -> bool:
        try:
            return bool(self.mb.hasAccess())
        except Exception:  # noqa: BLE001
            return False

    def open_access(self):
        self.mb.openAccessSettings()

    def open_app(self):
        self.mb.openApp()

    # ----------------------------------------------------------- catalog ids
    def _key(self, artist: str, title: str) -> str:
        return f"{norm(artist)}|{norm(title)}"

    def _resolve_bg(self, artist: str, title: str):
        k = self._key(artist, title)
        with self._lock:
            if k in self._ids or k in self._resolving or not self.resolver:
                return
            self._resolving.add(k)

        def run():
            hit, seen = None, []
            tries = [(artist, title)]
            if " - " in title:      # some uploads come as "Artist - Title" with another name as artist
                a2, t2 = title.split(" - ", 1)
                tries.append((a2.strip(), t2.strip()))
            for a, t_ in tries:
                try:
                    found = self.resolver(a, t_)
                except Exception as e:  # noqa: BLE001
                    self.last_lookup = f"{a} - {t_}: {type(e).__name__}: {e}"
                    log.debug("catalog lookup failed for %s - %s: %s", a, t_, e)
                    continue
                cands = [f for f in (found if isinstance(found, list) else [found]) if f and f.get("id")]
                seen += [f"{c.get('artist', '')} - {c.get('title', '')}" for c in cands[:3]]
                hit = pick(cands, a, t_)
                if hit:
                    break
            if hit is None and not self.last_lookup.startswith(f"{artist} - {title}:"):
                self.last_lookup = (f"no match for {artist} - {title}"
                                    + (f" (got: {'; '.join(seen)})" if seen else " (no results)"))
            with self._lock:
                self._ids[k] = hit
                self._resolving.discard(k)
                if len(self._ids) > 500:
                    for old in list(self._ids)[:200]:
                        self._ids.pop(old, None)
        threading.Thread(target=run, daemon=True).start()

    def _track_for(self, r: dict) -> dict | None:
        title, artist = r.get("title", ""), r.get("artist", "")
        if not title:
            return None
        cur = self.current
        if cur and same_title(cur.get("title", ""), title):
            return cur
        mid = str(r.get("media_id") or "")
        vid = self._id_from_media(mid)
        if vid:
            # the app shares the song's own id: no search needed
            return {"id": vid, "title": title, "artist": artist}
        k = self._key(artist, title)
        with self._lock:
            hit = self._ids.get(k) if k in self._ids else False
        if hit is False:
            self._resolve_bg(artist, title)
            return None
        if hit and mid and hit["id"] in mid and not self.mid_tpl:
            # learn how the app writes its media ids ("…{id}…"), to read them
            # directly from now on and to start songs by id
            self.mid_tpl = mid.replace(hit["id"], "{id}", 1)
            log.info("media ids look like %s", self.mid_tpl)
        return hit

    def _id_from_media(self, mid: str) -> str:
        if not mid:
            return ""
        if self.app["valid_id"](mid):
            return mid
        tpl = self.mid_tpl
        if tpl and "{id}" in tpl:
            pre, post = tpl.split("{id}", 1)
            if mid.startswith(pre) and mid.endswith(post):
                cand = mid[len(pre):len(mid) - len(post) if post else None]
                if self.app["valid_id"](cand):
                    return cand
        m = re.search(r"(?:v=|videoId[=:]|/watch/|^)([A-Za-z0-9_-]{11})(?:$|[&?#/])", mid)
        return m.group(1) if m else ''

    # --------------------------------------------------------- state
    def rooms(self) -> list[dict]:
        return [{"name": self.room, "label": f"{self.room} · este dispositivo"}]

    def set_room(self, name: str):
        pass

    def reset(self):
        pass

    def state(self, queue_preview: int = 5) -> dict:
        r = self.raw()
        t = self._track_for(r) or {}
        title = r.get("title", "")
        with self._lock:
            q = list(self.queue)
        return {
            "room": self.room,
            "state": r.get("state", "STOPPED"),
            "title": title,
            "artist": r.get("artist", ""),
            "album": r.get("album") or t.get("album", ""),
            "art": r.get("art") or (f"/api/localart?k={r['art_local']}" if r.get("art_local") else "")
                   or t.get("cover") or t.get("art") or "",
            "position": int((r.get("position_ms") or 0) / 1000),
            "duration": int((r.get("duration_ms") or 0) / 1000),
            "uri": "",
            "tidal_id": t.get("id"),
            "from_queue": bool(title),
            "queue_pos": 1 if title else 0,
            "next": [{"title": i["title"], "artist": i["artist"], "art": i.get("art", "")}
                     for i in q[:queue_preview]] if queue_preview else [],
            "queue_left": len(q),
            "volume": r.get("volume"),
            "speaker_ip": "",
            "android": {"access": bool(r.get("access")), "tidal": bool(r.get("app_installed")),
                        "app_name": self.room,
                        "app": r.get("package", ""), "method": self.method, "busy": self.busy,
                        "starting": self.starting, "error": self.error},
        }

    def queue_list(self, max_items: int = 300) -> dict:
        st = self.state(queue_preview=0)
        items = []
        if st["title"]:
            items.append({"n": 1, "title": st["title"], "artist": st["artist"], "art": st["art"],
                          "duration": st["duration"], "tidal_id": st["tidal_id"]})
        with self._lock:
            q = list(self.queue)
        for i, it in enumerate(q[:max_items]):
            items.append({"n": len(items) + 1, "title": it["title"], "artist": it["artist"],
                          "art": it.get("art", ""), "duration": it.get("duration") or 0,
                          "tidal_id": it["id"]})
        return {"from_queue": bool(items), "current": 1 if st["title"] else 0,
                "position": st["position"], "duration": st["duration"], "items": items}

    def upcoming_ids(self) -> list[str]:
        with self._lock:
            return [i["id"] for i in self.queue]

    def queue_ids(self, max_items: int = 1000) -> set[str]:
        with self._lock:
            return set(self.played[-max_items:]) | {i["id"] for i in self.queue}

    # ------------------------------------------------------- controls
    def local_art(self) -> bytes:
        """The cover the app shares as a picture (not a link), as JPEG."""
        try:
            data = self.mb.artBytes()
            return bytes(data) if data is not None else b""
        except Exception as e:  # noqa: BLE001
            log.debug("no local art: %s", e)
            return b""

    def control(self, action: str, value=None):
        """Returns what happened, so the deck can say it (pressing ⏭ shows feedback)."""
        if action in ("next", "previous") and self.busy:
            s = self.starting or {}
            return {"busy": True, "title": s.get("title", ""), "artist": s.get("artist", "")}
        if action == "next":
            with self._lock:
                item = self.queue[0] if self.queue else None
            if not item and self.picker:
                # the app's own queue only holds the song IsmaVibe started, so its ⏭ goes
                # nowhere: take the best suggestion instead (what the Auto-DJ would pick)
                try:
                    pick = self.picker(self.state(queue_preview=0))
                except Exception as e:  # noqa: BLE001
                    log.debug("no pick for next: %s", e)
                    pick = None
                if pick and pick.get("id"):
                    item = {"id": str(pick["id"]), "title": pick.get("title", ""), "artist": pick.get("artist", ""),
                            "album": pick.get("album", ""), "art": pick.get("cover") or pick.get("art") or ""}
                    with self._lock:
                        self.queue.insert(0, item)
            if item:
                self._advance_async(manual=True)
                return {"starting": True, "title": item["title"], "artist": item["artist"]}
            self.mb.command("next", 0.0)
            return {"player": True}
        if action == "previous":
            r = self.raw()
            prev = None
            with self._lock:
                if (r.get("position_ms") or 0) < 5000 and len(self.history) >= 2:
                    prev = self.history[-2]
            if prev:   # the app can't go back either: IsmaVibe replays the song before
                cur = self.history.pop()
                self.history.pop()
                with self._lock:
                    self.queue.insert(0, cur)
                    self.queue.insert(0, prev)
                self._advance_async(manual=False)
                return {"starting": True, "title": prev["title"], "artist": prev["artist"]}
            self.mb.command("seek", 0.0)     # first tap: back to the start of this song
            return {"player": True, "restart": True}
        if action not in ("play", "pause", "toggle", "seek", "volume"):
            raise ValueError(f"unknown action {action}")
        v = float(value) if value not in (None, "") else 0.0
        if not self.mb.command(action, v):
            raise RuntimeError(f"{self.room} no está abierto en este dispositivo. Ábrelo y pon una canción.")
        return {"player": True}

    # ------------------------------------------------------- queueing
    def enqueue_tidal(self, track_id: str, mode: str = "next", title: str = "",
                      artist: str = "", album: str = "", art: str = "") -> dict:
        tid = str(track_id)
        if not self.app["valid_id"](tid):
            raise ValueError("invalid track id")
        item = {"id": tid, "title": title, "artist": artist, "album": album, "art": art}
        with self._lock:
            self.queue = [i for i in self.queue if i["id"] != tid]
            if mode == "end":
                self.queue.append(item)
                at = len(self.queue)
            else:
                self.queue.insert(0, item)
                at = 1
        if mode == "now":
            self._advance_async()
        st = self.state(queue_preview=0)
        eta = None
        if mode != "now" and st["duration"]:
            eta = max(0, st["duration"] - st["position"])
            with self._lock:
                ahead = self.queue[:at - 1]
            durs = [i.get("duration") for i in ahead]
            eta = eta + sum(durs) if all(durs) else (eta if not ahead else None)
        return {"ok": True, "position": at + 1, "mode": mode, "note": "", "current": 1,
                "ahead": at - 1, "eta": eta}

    # --------------------------------------------------- starting songs
    def _advance_async(self, manual: bool = False):
        with self._lock:
            if self.busy or not self.queue:
                return
            self.busy = True
            item = self.queue.pop(0)
            self.starting = {"title": item.get("title", ""), "artist": item.get("artist", "")}
        threading.Thread(target=self._play_guarded, args=(item, manual), daemon=True).start()

    def _play_guarded(self, item: dict, manual: bool = False):
        try:
            ok = self.play(item)
            if not ok and manual:
                self.mb.command("next", 0.0)   # ⏭ always moves on, even if the app refused our pick
            if not ok:
                with self._lock:   # keep it for a later try (e.g. the app wasn't open)
                    if not any(i["id"] == item["id"] for i in self.queue):
                        self.queue.insert(0, item)
        finally:
            self.starting = None
            self.busy = False

    def _order(self) -> list[str]:
        return ([self.method] if self.method else []) + [m for m in self.app["methods"] if m != self.method]

    def _arrived(self, item: dict, before: str, must_change: bool) -> bool:
        r = self.raw()
        title = r.get("title", "")
        if not title or not same_title(item["title"], title):
            return False
        if item.get("artist") and r.get("artist") and not same_artist(item["artist"], r["artist"]):
            return False
        if must_change and title == before and (r.get("position_ms") or 0) > 8000:
            return False    # still the old copy of the same song
        return r.get("state") in ("PLAYING", "TRANSITIONING")

    def play(self, item: dict) -> bool:
        """Start one track in the app, trying each method until the song really changes."""
        before = self.raw().get("title", "")
        must_change = same_title(item["title"], before)
        for m in self._order():
            if m == "media_id" and not self.mid_tpl:
                continue
            ident = self.mid_tpl.replace("{id}", item["id"]) if m == "media_id" else item["id"]
            try:
                sent = bool(self.mb.playTrack(m, ident, item.get("title", ""),
                                              item.get("artist", ""), item.get("album", "")))
            except Exception as e:  # noqa: BLE001
                log.debug("method %s failed to send: %s", m, e)
                sent = False
            if not sent:
                self._note(m, "not offered")
                continue
            until = time.time() + WAIT[m]
            while time.time() < until and not self._stop.is_set():
                time.sleep(0.4)
                if self._arrived(item, before, must_change):
                    self._note(m, "worked", item)
                    self._started(item, m)
                    return True
            self._note(m, "sent, song didn't change: " + self.raw().get("title", ""), item)
            log.info("the app did not start %s with %s", item.get("title"), m)
        self.error = (f"{self.room} no aceptó la canción que eligió IsmaVibe. Abre {self.room}, pon cualquier "
                      "canción y vuelve a intentarlo.")
        return False

    def _note(self, method: str, result: str, item: dict | None = None):
        self.attempts.append({"method": method, "result": result,
                              "song": (item or {}).get("title", ""), "at": time.strftime("%H:%M:%S")})
        self.attempts = self.attempts[-20:]

    def diag(self, search: str = "") -> dict:
        try:
            d = json.loads(str(self.mb.diag()))
        except Exception as e:  # noqa: BLE001
            d = {"error": str(e)}
        r0 = self.raw()
        a0, t0 = ("", search) if search else (r0.get("artist", ""), r0.get("title", ""))
        if (a0 or t0) and self.resolver:
            # a live catalog search, to see what the phone gets back
            try:
                found = self.resolver(a0, t0)
                found = found if isinstance(found, list) else [found]
                d["catalog_test"] = {"query": f"{a0} {t0}".strip(),
                                     "results": [f"{f.get('artist')} - {f.get('title')} [{f.get('id')}]" for f in found if f][:5]}
            except Exception as e:  # noqa: BLE001
                d["catalog_test"] = {"query": f"{a0} {t0}".strip(), "error": f"{type(e).__name__}: {e}"}
        r = self.raw()
        d["now"] = {"title": r.get("title"), "artist": r.get("artist"), "media_id": r.get("media_id")}
        return dict(d, method=self.method, media_id_format=self.mid_tpl, last_lookup=self.last_lookup,
                    attempts=self.attempts,
                    queue=[f"{i['artist']} - {i['title']}" for i in self.queue])

    def _started(self, item: dict, method: str):
        with self._lock:
            self.current = item
            self.history = (self.history + [item])[-50:]
            self.played.append(item["id"])
            self.played = self.played[-1000:]
            self.error = ""
            self._last = None
        if method != self.method:
            self.method = method
            log.info("%s accepts '%s' to start a song", self.room, method)
            if self.on_method:
                try:
                    self.on_method(method)
                except Exception as e:  # noqa: BLE001
                    log.debug("could not save the method: %s", e)

    # --------------------------------------------------------- watcher
    def _watch(self):
        while not self._stop.wait(self.interval):
            try:
                self.tick(self.raw())
            except Exception as e:  # noqa: BLE001
                log.debug("watch failed: %s", e)

    def tick(self, r: dict):
        """Start our next song when the current one ends (or when the app
        jumps to a song of its own right at the end)."""
        if self.busy:
            return
        title = r.get("title", "")
        key = (title, r.get("artist", ""))
        dur, pos = r.get("duration_ms") or 0, r.get("position_ms") or 0
        remaining = dur - pos if dur else None
        state = r.get("state", "STOPPED")
        last, self._last = self._last, (key, remaining, state)
        with self._lock:
            pending = bool(self.queue)
        if not pending or not title:
            return
        if state == "PLAYING" and remaining is not None and remaining <= END_MS:
            self._advance_async()
            return
        if last is None:
            return
        lkey, lrem, lstate = last
        near_end = lrem is not None and lrem <= JUMP_WINDOW_MS
        if lkey != key and near_end and lstate == "PLAYING":
            self._advance_async()          # the app's autoplay/queue moved on: ours goes first
        elif lkey == key and near_end and lstate == "PLAYING" and state in ("STOPPED", "PAUSED_PLAYBACK"):
            self._advance_async()          # the song ended and the app stopped

    def close(self):
        self._stop.set()
