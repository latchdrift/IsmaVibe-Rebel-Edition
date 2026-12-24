"""IsmaVibe HTTP server: serves the tablet UI and a small JSON API."""

from __future__ import annotations

import ipaddress
import json
import re
import logging
import mimetypes
import os
import queue
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, urlparse

import requests

from . import __version__
from .audio_features import AudioFeatures
from .lyrics import DemoLyrics, Lyrics
from .genres import DemoGenres, Genres
from .autodj import AutoDJ
from .heartbeat import Heartbeat
from .explore import CountryExplorer
from .favorites import Favorites
from .vibe import annotate, camelot
from .genres import family_label, genre_fit
from . import tv_audio
from .artist_info import ArtistInfo, DemoArtistInfo

log = logging.getLogger("vibedeck")
CATALOGS = ("tidal", "ytmusic", "lastfm")
STATIC = Path(__file__).parent / "static"


class LastFm:
    URL = "https://ws.audioscrobbler.com/2.0/"

    def __init__(self, api_key: str):
        self.api_key = api_key or ""

    @property
    def enabled(self):
        return bool(self.api_key)

    def similar(self, artist: str, title: str, limit: int = 20) -> list[dict]:
        r = requests.get(self.URL, params={
            "method": "track.getsimilar", "artist": artist, "track": title,
            "autocorrect": 1, "limit": limit, "api_key": self.api_key,
            "format": "json"}, timeout=8)
        r.raise_for_status()
        out = []
        for t in ((r.json().get("similartracks") or {}).get("track") or []):
            imgs = [i.get("#text") for i in t.get("image", []) if i.get("#text")]
            out.append({"title": t.get("name", ""),
                        "artist": (t.get("artist") or {}).get("name", ""),
                        "cover": imgs[-1] if imgs else None,
                        "match_lfm": float(t.get("match") or 0)})
        return out


def _sig(title: str, artist: str) -> tuple[str, str]:
    """Same song even across releases and artist spellings:
    'Bebete Vãobora (Remastered)' / 'Jorge Ben Jor' == 'Bebete Vãobora' / 'Jorge Ben'."""
    import unicodedata
    def norm(s):
        s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
        return re.sub(r"[^a-z0-9]", "", s)
    t = re.split(r"\s+-\s+", re.sub(r"\s*[\(\[].*?[\)\]]", "", title or ""))[0]
    a = re.split(r",|&| feat\.? | ft\.? ", artist or "", maxsplit=1)[0].split()
    return norm(t), norm(" ".join(a[:2]))


class Engine:
    """Glue between the player (Pear Desktop), the catalog (YouTube Music)
    and the vibe scoring. Attribute names (bridge, tidal) are kept from
    IsmaVibe for Sonos so both editions share the same engine."""

    def __init__(self, bridge, tidal, lastfm, n_suggestions=8):
        self.bridge = bridge
        self.tidal = tidal
        self.lastfm = lastfm
        self.n = n_suggestions
        self._cache: dict[str, dict] = {}
        self._lock = threading.Lock()
        self.history: list[str] = []  # TIDAL ids played this session
        self._pool = ThreadPoolExecutor(max_workers=6)
        self.autodj = None
        # manual matching: listen to previews when the databases have no BPM/key
        self.match_on = False
        self.auto_match = False     # apply_config turns it on: estimate unmatched songs without a tap
        self.match_rev = 0          # bumps when new estimates are ready
        self._fam_tried: set = set()  # songs whose families were already looked up
        self._fam_busy = False
        self.filter = "all"         # Todo / Mantener / Subir / Bajar, shared by every deck
        self.country_filter = ""    # "" = every country; "CO", "PR"… = only artists from there
        self._match_busy = 0
        self._match_pool = ThreadPoolExecutor(max_workers=2)
        self._last_built = {}

    def _best_pick(self, st: dict):
        """What the Auto-DJ would choose now (⏭ on the phone with an empty queue)."""
        if self.autodj:
            return self.autodj._pick(st)
        items = (self.suggestions(st) or {}).get("items") or []
        return items[0] if items else None

    def apply_config(self, cfg: dict, force_demo: bool = False):
        """(Re)build the Pear bridge and YouTube Music catalog from a config dict.
        Used at start-up and whenever the setup page saves new values."""
        self.cfg = cfg
        self.filter = cfg.get("filter") if cfg.get("filter") in FILTERS else "all"
        cc = str(cfg.get("country_filter") or "").upper()   # not "country": that one is TIDAL's market
        self.country_filter = cc if len(cc) == 2 and cc.isalpha() else ""
        if force_demo or str(cfg.get("demo", "")).lower() in ("1", "true", "yes"):
            from .demo import DemoBridge, DemoTidal
            self.bridge, self.tidal = DemoBridge(), DemoTidal()
            self.demo = True
        else:
            from .ytmusic_client import YTMusicClient
            old = self.bridge
            if old is not None and hasattr(old, "close"):
                old.close()
            self.tidal = YTMusicClient(cfg.get("language", "es"))   # the catalog (name kept from IsmaVibe)
            if on_android() and cfg.get("player", "android") == "android":
                # inside the Android app: drive the YouTube Music app on this phone/tablet
                from .android_bridge import AndroidBridge, YTMUSIC
                self.bridge = AndroidBridge(
                    resolver=lambda artist, title: self.tidal.search_tracks(f"{artist} {title}".strip(), 5),
                    method=cfg.get("android_method", ""),
                    on_method=lambda m: remember(self, "android_method", m),
                    picker=self._best_pick, app=YTMUSIC)
            else:
                from .pear_bridge import PearBridge
                base0 = Path(self.cfg_path).parent if getattr(self, "cfg_path", None) else Path.home()
                self.bridge = PearBridge(cfg.get("pear_host", "127.0.0.1"), int(cfg.get("pear_port", 26538) or 26538),
                                         token_file=base0 / "vibedeck-pear.json")
            self.demo = False
        self.lastfm = LastFm(cfg.get("lastfm_api_key", ""))
        base = Path(self.cfg_path).parent if getattr(self, "cfg_path", None) else Path.home()
        self.features = None if self.demo else AudioFeatures(
            cfg.get("getsongbpm_api_key", ""), base / "vibedeck-features.json")
        self.lyrics = DemoLyrics() if self.demo else Lyrics(base / "vibedeck-lyrics.json")
        if self.demo:
            from .demo import TRACKS
            self.genres = DemoGenres(lambda title: next((t.get("tags") for t in TRACKS.values()
                                                         if t["title"] == title), []))
        else:
            self.genres = Genres(base / "vibedeck-genres.json", gsb_key=cfg.get("getsongbpm_api_key", ""))
        # the ⓘ card: members (MusicBrainz) and a short review (Wikipedia)
        self.artists = DemoArtistInfo() if self.demo else ArtistInfo(self.genres, base / "vibedeck-artists.json")
        self.heartbeat = None if self.demo else Heartbeat(base / "vibedeck-id.json", "rebel", __version__)
        # favorite songs, kept on the PC and shared by every screen
        self.favorites = Favorites(None if self.demo else base / "vibedeck-favorites.json")
        # "explore a country": its music, ranked against what's playing (see explore.py)
        if self.demo:
            from .demo import demo_artists
        self.explorer = CountryExplorer(self.tidal, self._enrich,
                                        None if self.demo else base / "vibedeck-explore.json",
                                        on_progress=self._explored,
                                        artist_source=demo_artists if self.demo else None)
        if self.country_filter:
            self.explorer.start(self.country_filter)
        self.n = int(cfg.get("suggestions", 8))
        self.auto_match = bool(cfg.get("auto_match", True))
        with self._lock:
            self._cache.clear()

    def note_played(self, tidal_id):
        if tidal_id and (not self.history or self.history[-1] != tidal_id):
            self.history.append(tidal_id)
            self.history = self.history[-200:]

    def forget(self, track_id):
        """Drop a queued track from every cached suggestion list."""
        with self._lock:
            for res in self._cache.values():
                res["items"] = [i for i in res.get("items", []) if i.get("id") != track_id]
                if res.get("_pool"):
                    res["_pool"] = [i for i in res["_pool"] if i.get("id") != track_id]

    def _enrich(self, tracks):
        """Add BPM / key from Deezer + GetSongBPM (never fails the request)."""
        if not getattr(self, "features", None):
            return
        try:
            self.features.enrich(tracks)
        except Exception as e:  # noqa: BLE001
            log.warning("BPM/key lookup failed: %s", e)

    # ---------------------------------------------------- manual matching
    def match_status(self) -> dict:
        f = getattr(self, "features", None)
        avail = bool(f and f.can_estimate)
        return {"on": self.match_on or (self.auto_match and avail), "auto": self.auto_match,
                "busy": self._match_busy > 0, "rev": self.match_rev, "available": avail}

    def set_match(self, on: bool) -> dict:
        f = getattr(self, "features", None)
        self.match_on = bool(on) and bool(f and f.can_estimate)
        if self.match_on and self._last_built:
            self._schedule_estimates(dict(self._last_built))
        return self.match_status()

    @staticmethod
    def _unmatched(t: dict) -> bool:
        return not t.get("bpm") and not t.get("camelot")

    def _schedule_estimates(self, built: dict):
        """Listen to previews of the current song first, then unmatched picks."""
        f = getattr(self, "features", None)
        if not f or not getattr(f, "can_estimate", True):
            return          # nothing here can listen to previews (e.g. the phone app without an analyzer)
        now = time.time()
        tried = self.__dict__.setdefault("_est_tried", {})

        def fresh(t):
            # each song is listened to at most once every 10 minutes, even when it
            # gives nothing (no preview, a network hiccup): otherwise the rebuild that
            # follows would schedule it again and the suggestions would refresh forever
            k = f"{t.get('artist', '')}|{t.get('title', '')}".lower()
            if now - tried.get(k, 0) < 600:
                return False
            tried[k] = now
            return True
        cur = built.get("current") or {}
        todo = [cur] if (self._unmatched(cur) and not f.has_estimate(cur) and fresh(cur)) else []
        todo += [i for i in built.get("items") or [] if self._unmatched(i) and not f.has_estimate(i) and fresh(i)]
        if len(tried) > 2000:
            for k in sorted(tried, key=tried.get)[:1000]:
                tried.pop(k, None)
        if not todo:
            return
        key = built.get("_key")

        def run(tracks):
            got = False
            try:
                for t in tracks:
                    f.estimate(t)
                    got = got or f.has_estimate(t)   # stored (even "nothing found"): worth one rebuild
            finally:
                with self._lock:
                    self._match_busy -= 1
                    if got:
                        self._cache.pop(key, None)   # rebuild with the estimates
                if got:
                    self.match_rev += 1               # only redraw when something new was learned

        with self._lock:
            self._match_busy += 1
        self._match_pool.submit(run, todo)

    def _after_build(self, key, res):
        """Automatic: every unmatched song gets estimated. Manual (auto_match
        off): turns itself off when the databases know the new song, and keeps
        listening when they don't."""
        cur = res.get("current") or {}
        res["_key"] = key
        if self.auto_match and res.get("source") in CATALOGS:
            self._last_built = res
            self._schedule_estimates(res)
            return
        if not self.match_on or res.get("source") not in CATALOGS:
            self._last_built = res
            return
        new_track = self._last_built.get("_key") != key
        self._last_built = res
        if new_track and not self._unmatched(cur) and not cur.get("est"):
            self.match_on = False
            self.match_rev += 1
            return
        self._schedule_estimates(res)

    def _key(self, st):
        return st.get("tidal_id") or f"{st.get('artist','')}|{st.get('title','')}"

    def suggestions(self, st: dict, refresh=False) -> dict:
        key = self._key(st)
        with self._lock:
            if not refresh and key in self._cache:
                return self._cache[key]
        res = self._build(st)
        if res.get("source") == "error":
            return res  # don't cache failures, the next request retries
        with self._lock:
            self._cache[key] = res
            if len(self._cache) > 100:
                self._cache.pop(next(iter(self._cache)))
        # after caching: a quick estimate job must be able to drop this entry
        self._after_build(key, res)
        self._schedule_families(res)
        return res

    def _exclude(self, st, items):
        played = set(self.history)
        try:  # never suggest something that is already in the queue
            played |= set(self.bridge.queue_ids())
        except Exception as e:  # noqa: BLE001
            log.debug("queue ids unavailable: %s", e)
        upcoming = {_sig(n.get("title", ""), n.get("artist", "")) for n in st.get("next") or []}
        cur = _sig(st.get("title", ""), st.get("artist", ""))
        out = []
        for it in items:
            sig = _sig(it.get("title", ""), it.get("artist", ""))
            if (it.get("id") in played or it.get("id") == st.get("tidal_id")
                    or sig in upcoming or sig == cur):
                continue
            out.append(it)
        return out

    def _build(self, st: dict) -> dict:
        tid = st.get("tidal_id")
        if not tid and st.get("title") and hasattr(self.bridge, "open_access") and self.tidal.enabled:
            # on the phone the app may not share the song's id: find it in the catalog
            try:
                from .android_bridge import pick
                hit = pick(self.tidal.search_tracks(f"{st.get('artist', '')} {st.get('title', '')}".strip(), 5),
                           st.get("artist", ""), st.get("title", ""))
                if hit and hit.get("id"):
                    tid = hit["id"]
                    st = dict(st, tidal_id=tid)
            except Exception as e:  # noqa: BLE001
                log.info("catalog lookup for the playing song failed: %s", e)
        current = {"title": st.get("title"), "artist": st.get("artist")}
        try:
            if tid and self.tidal.enabled:
                info = self.tidal.get_track(tid) or {}
                current.update({k: info.get(k) for k in ("bpm", "key", "key_scale", "tags", "cover", "isrc")})
                items = self._exclude(st, self.tidal.similar(tid, limit=self.n * 3))
                self._enrich([current] + items)
                pool = annotate(current, items)
                items = pool[: self.n]
                src = getattr(self.tidal, "source", "tidal")
            elif self.lastfm.enabled and st.get("title"):
                lf = self.lastfm.similar(st.get("artist", ""), st.get("title", ""), self.n * 2)
                if self.tidal.enabled:
                    found = list(self._pool.map(
                        lambda t: self.tidal.search_track(t["artist"], t["title"]), lf[: self.n * 2]))
                    items = [f for f in found if f]
                    cur_t = self.tidal.search_track(st.get("artist", ""), st.get("title", ""))
                    if cur_t:
                        current.update({k: cur_t.get(k) for k in ("bpm", "key", "key_scale", "tags", "isrc")})
                    items = self._exclude(st, items)
                    self._enrich([current] + items)
                    pool = annotate(current, items)
                    items = pool[: self.n]
                else:
                    items = [dict(t, id=None, match=int(t["match_lfm"] * 100), energy="same")
                             for t in lf][: self.n]
                src = "lastfm"
            else:
                msg = ("Play something in YouTube Music to get suggestions." if hasattr(self.bridge, "open_access")
                       else "Play something in Pear Desktop to get suggestions.")
                return {"source": "none", "items": [], "current": current, "message": msg}
        except Exception as e:  # noqa: BLE001
            log.exception("suggestions failed")
            return {"source": "error", "items": [], "current": current, "message": str(e)}
        current["camelot"] = current.get("camelot") or camelot(current.get("key"), current.get("key_scale"))
        pool = locals().get("pool") or items
        self._mark_families(current, pool)
        return {"source": src, "items": items, "current": current, "message": "", "_pool": pool}

    # ------------------------------------------------------ genre families
    def _mark_families(self, current: dict, pool: list):
        """Family of the playing song and of every pick, from what's already
        known (no network here); unknown ones are looked up in the background."""
        g = getattr(self, "genres", None)
        if not g or not hasattr(g, "artist_family"):
            return
        hit = g.cached(current.get("isrc") or "", current.get("title", ""), current.get("artist", ""))
        current["family"] = family_label(hit.get("main")) if hit else None
        current["country"] = g.country_cached(current.get("artist", ""))
        for it in pool:
            it["family"] = g.family_cached(it.get("artist", ""))
            it["country"] = g.country_cached(it.get("artist", ""))
            it["gfit"] = genre_fit(current.get("family"), it.get("family"))

    def _schedule_families(self, res: dict):
        g = getattr(self, "genres", None)
        key = res.get("_key")
        if not g or not hasattr(g, "artist_family") or res.get("source") in ("none", "error"):
            return
        cur = res.get("current") or {}
        pool = res.get("_pool") or res.get("items") or []
        todo = [i for i in pool if i.get("family") is None]
        if cur.get("title") and cur.get("country") is None:
            todo = [cur] + todo        # the playing artist's country, for the deck
        if (cur.get("family") is not None or not cur.get("title")) and not todo:
            return
        with self._lock:
            if key in self._fam_tried or self._fam_busy:
                return
            self._fam_tried.add(key)
            if len(self._fam_tried) > 300:
                self._fam_tried = set(list(self._fam_tried)[-100:])
            self._fam_busy = True
        shown = {id(i) for i in res.get("items") or []}

        def refresh():
            with self._lock:
                self._cache.pop(key, None)
            self.match_rev += 1

        def run():
            try:
                if cur.get("family") is None and cur.get("title"):
                    g.get(cur.get("isrc") or "", cur.get("title", ""), cur.get("artist", ""))
                seen = set()
                # the records on screen first, then the reserve Auto-DJ can use
                for batch in ([i for i in todo if id(i) in shown or i is cur], [i for i in todo if id(i) not in shown and i is not cur]):
                    for i in batch:
                        a = (i.get("artist") or "").lower()
                        if a in seen:
                            continue
                        seen.add(a)
                        g.artist_family(i.get("artist", ""), i.get("isrc") or "", i.get("title", ""))
                    refresh()
            except Exception as e:  # noqa: BLE001
                log.info("genre family lookup failed: %s", e)
            finally:
                with self._lock:
                    self._fam_busy = False

        self._match_pool.submit(run)

    def set_country(self, value: str) -> str:
        value = (value or "").strip().upper()
        if value and (len(value) != 2 or not value.isalpha()):
            raise ValueError("country must be a 2-letter code or empty")
        self.country_filter = value
        remember(self, "country_filter", value)
        if value and getattr(self, "explorer", None):
            self.explorer.start(value)          # go and find that country's music
        return value

    def _explored(self):
        """A country's music is ready (or a step finished): decks reload their suggestions."""
        with self._lock:
            self._cache.clear()
        self.match_rev += 1

    def explore_items(self, res: dict) -> list[dict]:
        """The chosen country's music, best fit first for the song that's playing
        (close BPM, compatible key); what's already played or queued is left out."""
        ex = getattr(self, "explorer", None)
        if not ex or not self.country_filter:
            return []
        tracks = ex.tracks(self.country_filter)
        if not tracks:
            return []
        cur = res.get("current") or {}
        cur_sig = _sig(cur.get("title", ""), cur.get("artist", ""))
        played = set(self.history)
        try:
            played |= set(self.bridge.queue_ids())
        except Exception:  # noqa: BLE001
            pass
        tracks = [t for t in tracks if t.get("id") not in played
                  and _sig(t.get("title", ""), t.get("artist", "")) != cur_sig]
        ranked = annotate(cur, tracks) if cur.get("title") else tracks
        for t in ranked:
            t["country"] = self.country_filter
            t["explored"] = True
            t["gfit"] = None
        return ranked

    def view(self, res: dict) -> dict:
        """What the deck gets: the country filter applied over the whole radio
        pool (only 6-8 records fit on screen), the countries in it, no pool."""
        out = {k: v for k, v in res.items() if k != "_pool"}
        pool = res.get("_pool") or res.get("items") or []
        counts: dict[str, int] = {}
        for i in pool:
            if i.get("country"):
                counts[i["country"]] = counts.get(i["country"], 0) + 1
        out["countries"] = sorted(([c, n] for c, n in counts.items()), key=lambda x: (-x[1], x[0]))
        out["country"] = self.country_filter
        if self.country_filter and res.get("source") not in ("none", "error"):
            explored = self.explore_items(res)
            if explored:
                out["items"] = explored[: self.n]
            else:
                out["items"] = [i for i in pool if i.get("country") == self.country_filter][: self.n]
                busy = (self.explorer.status(self.country_filter).get("phase") in ("artists", "songs", "bpm")
                        if getattr(self, "explorer", None) else False)
                if not out["items"]:
                    out["message"] = "" if busy else "Nada de ese país en la radio de esta canción (todavía)."
        return out

    def set_filter(self, value: str) -> str:
        if value not in FILTERS:
            raise ValueError(f"filter must be one of {FILTERS}")
        self.filter = value
        remember(self, "filter", value)
        return value


def proxy_art(url: str) -> str:
    """Route Sonos speaker artwork (http://<lan-ip>:1400/...) through IsmaVibe
    so any browser can show it; leave other URLs untouched."""
    if url and _sonos_art_ok(url):
        return "/art?u=" + quote(url, safe="")
    return url


def _sonos_art_ok(url: str) -> bool:
    u = urlparse(url)
    if u.scheme != "http" or u.port != 1400 or not u.hostname:
        return False
    try:
        return ipaddress.ip_address(u.hostname).is_private
    except ValueError:
        return False


def make_handler(engine: Engine):
    class Handler(BaseHTTPRequestHandler):
        server_version = f"IsmaVibe/{__version__}"

        def log_message(self, fmt, *args):  # quieter console
            log.debug("%s - %s", self.address_string(), fmt % args)

        # ---------------------------------------------------------- helpers
        def _json(self, obj, code=200):
            body = json.dumps(obj).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _body(self):
            n = int(self.headers.get("Content-Length") or 0)
            if not n:
                return {}
            return json.loads(self.rfile.read(n) or b"{}")

        def _static(self, rel):
            p = (STATIC / rel).resolve()
            if STATIC.resolve() not in p.parents and p != STATIC.resolve():
                return self._json({"error": "not found"}, 404)
            if not p.is_file():
                return self._json({"error": "not found"}, 404)
            data = p.read_bytes()
            self.send_response(200)
            ctype = mimetypes.guess_type(str(p))[0] or "application/octet-stream"
            if p.suffix == ".webmanifest":
                ctype = "application/manifest+json"
            elif p.suffix in (".css", ".js"):    # Windows may report other types from its registry
                ctype = "text/css; charset=utf-8" if p.suffix == ".css" else "text/javascript; charset=utf-8"
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def _audio_stream(self):
            """Pear's sound as raw 16-bit stereo 48 kHz PCM, for as long as the
            deck keeps listening."""
            hub = getattr(engine, "tv_audio", None)
            if not hub:
                return self._json({"error": "TV audio needs IsmaVibe and Pear on the same Windows PC"}, 404)
            q = hub.subscribe()
            try:
                self.send_response(200)
                self.send_header("Content-Type", "application/octet-stream")
                self.send_header("X-Audio-Format", f"s16le;{tv_audio.RATE};{tv_audio.CHANNELS}")
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                while True:
                    try:
                        piece = q.get(timeout=1)
                    except queue.Empty:
                        piece = bytes(tv_audio.CHUNK)      # nothing yet: silence keeps the line open
                    self.wfile.write(piece)
                    self.wfile.flush()
            except OSError:
                pass   # the deck stopped listening
            finally:
                hub.unsubscribe(q)

        # ----------------------------------------------------------- routes
        def do_GET(self):
            u = urlparse(self.path)
            q = parse_qs(u.query)
            try:
                if u.path in ("/", "/index.html"):
                    return self._static("index.html")
                if u.path == "/setup":
                    return self._static("setup.html")
                if u.path == "/api/config":
                    return self._json(public_config(engine))
                if u.path.startswith("/static/"):
                    return self._static(u.path[len("/static/"):])
                if u.path == "/api/state":
                    st = engine.bridge.state()
                    engine.note_played(st.get("tidal_id"))
                    st = dict(st, art=proxy_art(st.get("art", "")),
                              next=[dict(n, art=proxy_art(n.get("art", ""))) for n in st.get("next", [])],
                              autodj=engine.autodj.status() if engine.autodj else None,
                              match=engine.match_status(), filter=engine.filter, country=engine.country_filter,
                              explore=engine.explorer.status(engine.country_filter) if getattr(engine, "explorer", None) else {},
                              fav_rev=engine.favorites.rev if getattr(engine, "favorites", None) else 0,
                              tv_audio=({"listeners": engine.tv_audio.listeners(), "error": engine.tv_audio.error}
                                        if getattr(engine, "tv_audio", None) else None))
                    return self._json(st)
                if u.path == "/api/suggest":
                    st = engine.bridge.state()
                    res = engine.suggestions(st, refresh="refresh" in q)
                    return self._json(engine.view(res))
                if u.path == "/api/audio/stream":
                    return self._audio_stream()
                if u.path == "/api/lyrics":
                    st = engine.bridge.state()
                    res = engine.lyrics.get(st.get("title", ""), st.get("artist", ""),
                                            st.get("album", ""), st.get("duration", 0))
                    return self._json(dict(res, title=st.get("title", ""), artist=st.get("artist", ""),
                                           key=st.get("tidal_id") or f"{st.get('artist','')}|{st.get('title','')}"))
                if u.path == "/api/artist":
                    name = (q.get("name") or [""])[0] or engine.bridge.state().get("artist", "")
                    lang = "en" if (q.get("lang") or ["es"])[0] == "en" else "es"
                    return self._json(engine.artists.get(name, lang))
                if u.path == "/api/genre":
                    st = engine.bridge.state()
                    isrc = ""
                    try:   # just this track's ISRC (cached), no need to wait for the suggestions
                        if st.get("tidal_id") and engine.tidal.enabled:
                            isrc = (engine.tidal.get_track(st["tidal_id"]) or {}).get("isrc") or ""
                    except Exception as e:  # noqa: BLE001
                        log.debug("isrc lookup failed: %s", e)
                    res = engine.genres.get(isrc, st.get("title", ""), st.get("artist", ""))
                    return self._json(dict(res, key=st.get("tidal_id") or f"{st.get('artist','')}|{st.get('title','')}"))
                if u.path == "/api/queue":
                    q = engine.bridge.queue_list()
                    q["items"] = [dict(i, art=proxy_art(i.get("art", ""))) for i in q["items"]]
                    return self._json(q)
                if u.path == "/api/diag":
                    if not hasattr(engine.bridge, "diag"):
                        return self._json({"error": "only for TIDAL on this device"}, 404)
                    return self._json(engine.bridge.diag(search=(q.get("search") or [""])[0]))
                if u.path == "/api/localart":
                    data = engine.bridge.local_art() if hasattr(engine.bridge, "local_art") else b""
                    if not data:
                        return self._json({"error": "no art"}, 404)
                    self.send_response(200)
                    self.send_header("Content-Type", "image/jpeg")
                    self.send_header("Cache-Control", "max-age=3600")
                    self.send_header("Content-Length", str(len(data)))
                    self.end_headers()
                    self.wfile.write(data)
                    return
                if u.path == "/api/rooms":
                    return self._json({"rooms": engine.bridge.rooms(),
                                       "current": engine.bridge.room})
                if u.path == "/art":
                    url = (q.get("u") or [""])[0]
                    if not _sonos_art_ok(url):
                        return self._json({"error": "not allowed"}, 400)
                    r = requests.get(url, timeout=6)
                    self.send_response(r.status_code)
                    self.send_header("Content-Type", r.headers.get("Content-Type", "image/jpeg"))
                    self.send_header("Cache-Control", "max-age=3600")
                    self.send_header("Content-Length", str(len(r.content)))
                    self.end_headers()
                    self.wfile.write(r.content)
                    return
                if u.path == "/api/autodj":
                    return self._json(engine.autodj.status())
                if u.path == "/api/favorites":
                    return self._json({"items": engine.favorites.list(), "rev": engine.favorites.rev})
                if u.path == "/api/beat":       # active-user count, once a day (see heartbeat.py)
                    hb = getattr(engine, "heartbeat", None)
                    return self._json(hb.due() if hb else {"due": False})
                if u.path == "/api/health":
                    return self._json({"ok": True, "version": __version__})
                return self._json({"error": "not found"}, 404)
            except Exception as e:  # noqa: BLE001
                log.warning("GET %s failed: %s", u.path, e)
                return self._json({"error": str(e)}, 503)

        def do_POST(self):
            u = urlparse(self.path)
            try:
                b = self._body()
                if u.path == "/api/control":
                    res = engine.bridge.control(b.get("action", ""), b.get("value"))
                    return self._json(dict(res or {}, ok=True))
                if u.path == "/api/favorites":
                    act = b.get("action")
                    if act == "add":
                        engine.favorites.add(b.get("track") or {})
                    elif act == "remove":
                        engine.favorites.remove(b.get("id", ""))
                    else:
                        raise ValueError("action must be add or remove")
                    return self._json({"ids": engine.favorites.ids(), "rev": engine.favorites.rev})
                if u.path == "/api/enqueue":
                    res = engine.bridge.enqueue_tidal(
                        str(b.get("id", "")), b.get("mode", "next"),
                        title=b.get("title", ""), artist=b.get("artist", ""),
                        album=b.get("album", ""), art=b.get("cover") or "")
                    engine.forget(str(b.get("id", "")))
                    return self._json(res)
                if u.path == "/api/autodj":
                    engine.autodj.set_mode(str(b.get("mode", "")))
                    return self._json(engine.autodj.status())
                if u.path == "/api/match":
                    return self._json(engine.set_match(bool(b.get("on"))))
                if u.path == "/api/country":
                    return self._json({"country": engine.set_country(str(b.get("country") or ""))})
                if u.path == "/api/filter":
                    return self._json({"filter": engine.set_filter(str(b.get("filter", "")))})
                if u.path == "/api/android":
                    act = b.get("action")
                    if not hasattr(engine.bridge, "open_access"):
                        raise ValueError("IsmaVibe is not playing through an app on this device")
                    if act == "access":
                        engine.bridge.open_access()
                    elif act in ("tidal", "app"):
                        engine.bridge.open_app()
                    else:
                        raise ValueError("action must be access or tidal")
                    return self._json({"ok": True})
                if u.path == "/api/room":
                    engine.bridge.set_room(b.get("name", ""))
                    remember_room(engine, b.get("name", ""))
                    return self._json({"ok": True})
                if u.path == "/api/config":
                    return self._json(save_config(engine, b))
                return self._json({"error": "not found"}, 404)
            except Exception as e:  # noqa: BLE001
                log.warning("POST %s failed: %s", u.path, e)
                return self._json({"ok": False, "error": str(e)}, 400)

    return Handler


EDITABLE = ("player", "pear_host", "pear_port", "language", "lastfm_api_key", "getsongbpm_api_key", "demo", "auto_match", "bpm_range")
SECRETS = ("lastfm_api_key", "getsongbpm_api_key")


BPM_RANGES = ("off", "78-156", "90-180")
BPM_RANGE_DEFAULT = "78-156"   # how the deck *shows* BPM; the vibe math always allows half/double time


def on_android() -> bool:
    """True inside the Android app (Chaquopy), where the YouTube Music app can be driven."""
    try:
        import java  # noqa: F401
        return True
    except ImportError:
        return False


def public_config(engine) -> dict:
    """Config for the setup page. Secrets are never sent back, only
    whether they are set."""
    cfg = getattr(engine, "cfg", {}) or {}
    out = {k: cfg.get(k, "") for k in EDITABLE if k not in SECRETS}
    for k in SECRETS:
        out[k + "_set"] = bool(cfg.get(k))
    out["demo"] = bool(getattr(engine, "demo", False))
    out["auto_match"] = bool(getattr(engine, "auto_match", True))
    out["bpm_range"] = cfg.get("bpm_range") or BPM_RANGE_DEFAULT
    out["configured"] = True   # nothing to set up but Pear itself
    out["edition"] = "rebel"
    out["tv_audio"] = bool(getattr(engine, "tv_audio", None))
    out["version"] = __version__
    out["android"] = on_android()   # this server runs inside the Android app
    out["player"] = "android" if (out["android"] and cfg.get("player", "android") == "android") else "pear"
    return out


def save_config(engine, body: dict) -> dict:
    cfg = dict(getattr(engine, "cfg", {}) or {})
    for k in EDITABLE:
        if k not in body:
            continue
        v = body[k]
        if k in SECRETS and (v is None or v == ""):
            continue  # empty secret field = keep the current one
        if k == "bpm_range" and v not in BPM_RANGES:
            continue
        cfg[k] = v.strip() if isinstance(v, str) else v
    path = getattr(engine, "cfg_path", None)
    if path:
        Path(path).write_text(json.dumps(cfg, indent=2), encoding="utf-8")
    engine.apply_config(cfg)
    return dict(public_config(engine), ok=True)


FILTERS = ("all", "keep", "up", "down")


def remember(engine, key: str, value):
    """Keep a choice made in the deck for the next start (no rebuild)."""
    cfg = getattr(engine, "cfg", None)
    if cfg is None or cfg.get(key) == value:
        return
    cfg[key] = value
    path = getattr(engine, "cfg_path", None)
    if path:
        try:
            Path(path).write_text(json.dumps(cfg, indent=2), encoding="utf-8")
        except OSError as e:
            log.warning("could not save %s: %s", key, e)


def remember_room(engine, name: str):
    """Keep the zone picked in the deck for the next start (no rebuild)."""
    cfg = getattr(engine, "cfg", None)
    if cfg is None or cfg.get("room") == name:
        return
    cfg["room"] = name
    path = getattr(engine, "cfg_path", None)
    if path:
        try:
            Path(path).write_text(json.dumps(cfg, indent=2), encoding="utf-8")
        except OSError as e:
            log.warning("could not save the zone: %s", e)


def load_config(path: Path) -> dict:
    cfg = {"host": "0.0.0.0", "port": 5000, "pear_host": "127.0.0.1", "pear_port": 26538,
           "language": "es", "lastfm_api_key": "", "getsongbpm_api_key": "", "suggestions": 8,
           "autodj": "always", "autodj_lead_seconds": 25, "demo": False}
    if path.is_file():
        cfg.update(json.loads(path.read_text(encoding="utf-8")))
    for k in list(cfg):
        env = os.environ.get("VIBEDECK_" + k.upper())
        if env:
            cfg[k] = env
    return cfg


def build(cfg: dict, demo: bool = False, cfg_path: Path | None = None):
    """Create the engine, Auto-DJ and HTTP server (not started)."""
    engine = Engine(None, None, LastFm(""), int(cfg.get("suggestions", 8)))
    engine.cfg_path = str(cfg_path) if cfg_path else None
    engine.apply_config(cfg, force_demo=demo)
    engine.autodj = AutoDJ(engine, str(cfg.get("autodj", "end")), int(cfg.get("autodj_lead_seconds", 25)))
    engine.autodj.start()
    # Pear's sound for the TV: only where IsmaVibe runs next to Pear on Windows
    local = str(cfg.get("pear_host", "127.0.0.1")) in ("127.0.0.1", "localhost", "::1")
    engine.tv_audio = tv_audio.AudioHub() if (local and not engine.demo and tv_audio.available()) else None
    srv = ThreadingHTTPServer((cfg["host"], int(cfg["port"])), make_handler(engine))
    srv.daemon_threads = True
    return engine, srv


def run(cfg: dict, demo: bool = False, cfg_path: Path | None = None):
    engine, srv = build(cfg, demo, cfg_path)
    url = f"http://localhost:{cfg['port']}"
    print(f"\n  IsmaVibe {__version__}{' (DEMO)' if engine.demo else ''} running")
    print(f"  On this device: {url}")
    try:
        import socket
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        print(f"  From the tablet: http://{s.getsockname()[0]}:{cfg['port']}")
        s.close()
    except OSError:
        pass
    print(f"  Auto-DJ: {engine.autodj.mode}")
    from . import discovery
    if discovery.start(int(cfg["port"])):
        print("  TV app: finds this PC by itself on your Wi-Fi")
    print("  Ctrl+C to stop\n")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()
