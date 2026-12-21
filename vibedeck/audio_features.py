"""BPM and musical key for tracks, so the vibe score can use tempo and the
Camelot wheel.

TIDAL's public API doesn't return BPM or key, so we look them up:
  - Deezer (no key needed): BPM, matched exactly by ISRC.
  - GetSongBPM (free API key, https://getsongbpm.com): key and BPM, matched
    by artist + title. Data from GetSongBPM.com.

Results are cached on disk, so each track is looked up once. Lookups run in
the background with a time budget, so the deck never waits long for them.
"""

from __future__ import annotations

import json
import logging
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor, wait
from pathlib import Path

import requests

from . import deezer_rate
from .audio_analysis import Analyzer
from .vibe import camelot

log = logging.getLogger("vibedeck.features")

DEEZER_ISRC = "https://api.deezer.com/track/isrc:{}"
GSB_SEARCH = "https://api.getsong.co/search/"
RETRY_MISS_DAYS = 7


def _bpm(value) -> float | None:
    try:
        v = float(value)
    except (TypeError, ValueError):
        return None
    return round(v, 1) if 40 <= v <= 250 else None


def openkey_to_camelot(ok: str | None) -> str | None:
    """Open Key ('2m', '9d') -> Camelot ('9A', '4B'). 1m (A minor) = 8A."""
    m = re.fullmatch(r"\s*(\d{1,2})\s*([mdMD])\s*", ok or "")
    if not m:
        return None
    n = int(m.group(1))
    if not 1 <= n <= 12:
        return None
    num = (n - 1 + 7) % 12 + 1
    return f"{num}{'A' if m.group(2).lower() == 'm' else 'B'}"


def keyof_to_camelot(key: str | None) -> str | None:
    """'Em', 'C♯m', 'B♭', 'F#' -> Camelot code."""
    if not key:
        return None
    k = key.strip().replace("♯", "#").replace("♭", "b").replace("min", "m").replace("maj", "")
    m = re.fullmatch(r"([A-Ga-g])([#b]?)\s*(m?)", k)
    if not m:
        return None
    note = m.group(1).upper() + m.group(2)
    return camelot(note, "MINOR" if m.group(3) else "MAJOR")


def _clean_title(title: str) -> str:
    """'Paranoid (Remastered 2009)' -> 'Paranoid'."""
    t = re.sub(r"\s*[\(\[].*?[\)\]]", "", title or "")
    t = re.split(r"\s+-\s+", t)[0]
    return t.strip()


def _first_artist(artist: str) -> str:
    return re.split(r",|&| feat\.? | ft\.? ", artist or "", maxsplit=1)[0].strip()


def _norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", (s or "").lower())


class AudioFeatures:
    def __init__(self, getsongbpm_key: str = "", cache_path: str | Path | None = None,
                 timeout: float = 5.0, budget: float = 4.0):
        self.gsb_key = (getsongbpm_key or "").strip()
        self.timeout = timeout
        self.budget = budget
        self.cache_path = Path(cache_path) if cache_path else None
        self._cache: dict[str, dict] = {}
        self._lock = threading.Lock()
        self._dirty = False
        self._pending: set[str] = set()
        self._pool = ThreadPoolExecutor(max_workers=4)
        self._s = requests.Session()
        self.analyzer = Analyzer(self._s)
        self._load()

    # ------------------------------------------------------------ cache
    def _load(self):
        if self.cache_path and self.cache_path.is_file():
            try:
                self._cache = json.loads(self.cache_path.read_text(encoding="utf-8"))
            except Exception as e:  # noqa: BLE001
                log.warning("feature cache unreadable, starting fresh: %s", e)

    def _save(self):
        if not (self.cache_path and self._dirty):
            return
        with self._lock:
            data = json.dumps(self._cache)
            self._dirty = False
        try:
            tmp = self.cache_path.with_suffix(".tmp")
            tmp.write_text(data, encoding="utf-8")
            tmp.replace(self.cache_path)
        except Exception as e:  # noqa: BLE001
            log.warning("could not save feature cache: %s", e)

    @staticmethod
    def _key(t: dict) -> str | None:
        if t.get("isrc"):
            return "isrc:" + str(t["isrc"]).upper()
        if t.get("artist") and t.get("title"):
            return "at:" + _norm(_first_artist(t["artist"])) + "|" + _norm(_clean_title(t["title"]))
        return None

    def _cached(self, key: str) -> dict | None:
        hit = self._cache.get(key)
        if not hit:
            return None
        if not hit.get("v") and (hit.get("bpm") or 0) >= 160:
            return None   # from before 0.8.2: may be Deezer's doubled tempo, ask again
        if hit.get("bpm") is None and hit.get("camelot") is None:
            # a miss: retry after a while (sources keep growing); misses from
            # before the Deezer pacer may have been Deezer's quota, retry now
            if hit.get("v", 0) < 4 or time.time() - hit.get("t", 0) > RETRY_MISS_DAYS * 86400:
                return None
        return hit

    # ---------------------------------------------------------- sources
    def deezer_bpm(self, isrc: str) -> float | None:
        body = deezer_rate.get(self._s, DEEZER_ISRC.format(isrc), timeout=self.timeout)
        if body.get("error"):
            return None
        return _bpm(body.get("bpm"))

    def deezer_find(self, artist: str, title: str) -> dict | None:
        """Find a song on Deezer by name. Deezer's strict search
        (artist:"…" track:"…") misses some artists (The Stanley Brothers
        gives 0 results), so a plain search follows, checked by name."""
        art, ttl = _first_artist(artist), _clean_title(title)
        if not art or not ttl:
            return None
        want_a, want_t = _norm(art), _norm(ttl)
        for q, n in ((f'artist:"{art}" track:"{ttl}"', 3), (f"{art} {ttl}", 8)):
            res = deezer_rate.get(self._s, "https://api.deezer.com/search", {"q": q, "limit": n},
                                  timeout=self.timeout)
            for d in res.get("data") or []:
                got_a = _norm((d.get("artist") or {}).get("name", ""))
                got_t = _norm(_clean_title(d.get("title", "")))
                if (got_a and (want_a in got_a or got_a in want_a)
                        and got_t and (want_t == got_t or want_t in got_t or got_t in want_t)):
                    return d
        return None

    def deezer_match(self, artist: str, title: str) -> float | None:
        """No ISRC (YouTube Music): find the song on Deezer by name, then its BPM."""
        d = self.deezer_find(artist, title)
        if not d:
            return None
        t = deezer_rate.get(self._s, f"https://api.deezer.com/track/{d['id']}", timeout=self.timeout)
        return _bpm(t.get("bpm"))

    def getsongbpm(self, artist: str, title: str) -> dict | None:
        if not self.gsb_key:
            return None
        art, ttl = _first_artist(artist), _clean_title(title)
        if not art or not ttl:
            return None
        r = self._s.get(GSB_SEARCH, params={
            "api_key": self.gsb_key, "type": "both",
            "lookup": f"song:{ttl} artist:{art}", "limit": 5}, timeout=self.timeout)
        r.raise_for_status()
        results = r.json().get("search")
        if not isinstance(results, list):
            return None  # {"error": "no result"}
        want_a, want_t = _norm(art), _norm(ttl)
        for s in results:
            got_a = _norm((s.get("artist") or {}).get("name", ""))
            got_t = _norm(s.get("title", ""))
            if want_a and (want_a in got_a or got_a in want_a) and want_t and (
                    want_t == got_t or want_t in got_t or got_t in want_t):
                return {"bpm": _bpm(s.get("tempo")),
                        "camelot": openkey_to_camelot(s.get("open_key")) or keyof_to_camelot(s.get("key_of"))}
        return None

    def lookup(self, t: dict) -> dict:
        """Ask the sources for one track. Never raises."""
        out = {"bpm": None, "camelot": None, "t": time.time(), "v": 4}
        if t.get("isrc"):
            try:
                out["bpm"] = self.deezer_bpm(str(t["isrc"]))
            except Exception as e:  # noqa: BLE001
                out["err"] = True
                log.debug("deezer failed for %s: %s", t.get("isrc"), e)
        elif t.get("artist") and t.get("title"):
            try:
                out["bpm"] = self.deezer_match(t["artist"], t["title"])
            except Exception as e:  # noqa: BLE001
                out["err"] = True
                log.debug("deezer search failed for %s - %s: %s", t.get("artist"), t.get("title"), e)
        try:
            g = self.getsongbpm(t.get("artist", ""), t.get("title", ""))
            if g:
                out["camelot"] = g.get("camelot")
                # Both sources sometimes read the tempo double (Deezer: Creep
                # as 175 instead of 92; GetSongBPM: Master of Puppets as 220).
                # When one is about twice the other, the lower one is the beat.
                d, s = out["bpm"], g.get("bpm")
                if d and s and 1.85 <= max(d, s) / min(d, s) <= 2.15:
                    out["bpm"] = min(d, s)
                else:
                    out["bpm"] = d or s
        except Exception as e:  # noqa: BLE001
            log.debug("getsongbpm failed for %s - %s: %s", t.get("artist"), t.get("title"), e)
        return out

    def _fetch(self, key: str, t: dict):
        try:
            res = self.lookup(t)
            failed = res.pop("err", False)
            if failed and not res.get("bpm") and not res.get("camelot"):
                return        # Deezer busy or offline: ask again next time, don't remember a miss
            with self._lock:
                self._cache[key] = res
                self._dirty = True
        finally:
            with self._lock:
                self._pending.discard(key)

    # ------------------------------------------------- manual matching
    @property
    def can_estimate(self) -> bool:
        return self.analyzer.available

    def deezer_preview(self, t: dict) -> str | None:
        if t.get("isrc"):
            body = deezer_rate.get(self._s, DEEZER_ISRC.format(t["isrc"]), timeout=self.timeout)
            if not body.get("error") and body.get("preview"):
                return body["preview"]
        d = self.deezer_find(t.get("artist", ""), t.get("title", ""))
        return (d or {}).get("preview") or None

    def _est_stale(self, hit: dict) -> bool:
        """A miss from before the Deezer fixes, or an old miss: listen again."""
        return (not hit.get("bpm") and not hit.get("camelot")
                and (hit.get("v", 0) < 4 or time.time() - hit.get("t", 0) > RETRY_MISS_DAYS * 86400))

    def has_estimate(self, t: dict) -> bool:
        key = self._key(t)
        hit = self._cache.get("est:" + key) if key else None
        return hit is not None and not self._est_stale(hit)

    def estimate(self, t: dict) -> dict | None:
        """Listen to the 30 s preview and cache an estimated BPM + key."""
        key = self._key(t)
        if not key or not self.can_estimate:
            return None
        hit = self._cache.get("est:" + key)
        if hit is not None and (hit.get("v") or not hit.get("bpm") or 78 <= hit["bpm"] < 156):
            if not self._est_stale(hit):
                return hit
        res = {"bpm": None, "camelot": None, "t": time.time(), "v": 4}
        try:
            url = self.deezer_preview(t)
            if url:
                a = self.analyzer.analyze_url(url)
                if a:
                    res["bpm"] = _bpm(a.get("bpm"))
                    res["camelot"] = camelot(a.get("note"), a.get("scale"))
        except Exception as e:  # noqa: BLE001
            # a network hiccup or Deezer's quota: don't remember it, try again later
            log.info("could not analyze %s - %s: %s", t.get("artist"), t.get("title"), e)
            return res
        with self._lock:
            self._cache["est:" + key] = res
            self._dirty = True
        self._save()
        return res

    # -------------------------------------------------------------- api
    def enrich(self, tracks: list[dict]) -> int:
        """Fill in 'bpm' and 'camelot' on tracks that lack them, in place.
        Waits at most `budget` seconds; slower lookups finish in the
        background and are ready on the next request. Returns how many
        tracks got data."""
        todo, futures = [], []
        for t in tracks:
            if t.get("bpm") and t.get("camelot"):
                continue
            key = self._key(t)
            if not key:
                continue
            todo.append((t, key))
            with self._lock:
                if self._cached(key) is not None or key in self._pending:
                    continue
                self._pending.add(key)
            futures.append(self._pool.submit(self._fetch, key, dict(t)))
        if futures:
            wait(futures, timeout=self.budget)
        self._save()
        filled = 0
        for t, key in todo:
            hit = self._cache.get(key) or {}
            if not t.get("bpm") and hit.get("bpm"):
                t["bpm"] = hit["bpm"]
            if not t.get("camelot") and hit.get("camelot"):
                t["camelot"] = hit["camelot"]
            if t.get("bpm") or t.get("camelot"):
                filled += 1
                continue
            est = self._cache.get("est:" + key) or {}
            if est.get("bpm") or est.get("camelot"):  # estimated by listening
                t["bpm"], t["camelot"], t["est"] = est.get("bpm"), est.get("camelot"), True
        return filled
