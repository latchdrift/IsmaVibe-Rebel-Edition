"""Song lyrics for the lyrics panel, from LRCLIB (https://lrclib.net).

LRCLIB is a free, open lyrics database. It needs no API key; it asks every
client to identify itself in the User-Agent. Synced lyrics come in LRC format
("[01:23.45] line"), so the panel can highlight the line that is playing.

IsmaVibe ships no lyrics: they are fetched at play time for display at home.
"""

from __future__ import annotations

import json
import logging
import re
import threading
import time
import unicodedata
from pathlib import Path

import requests

from . import __version__

log = logging.getLogger("vibedeck.lyrics")

API = "https://lrclib.net/api"
UA = f"IsmaVibe-Rebel/{__version__} (https://github.com/latchdrift/IsmaVibe-Rebel-Edition)"
_LRC = re.compile(r"\[(\d+):(\d+(?:\.\d+)?)\]")
NOT_FOUND_RETRY = 3 * 24 * 3600     # ask again for a missing song after 3 days


def parse_lrc(text: str) -> list[list]:
    """'[mm:ss.xx] line' -> [[seconds, line], ...] sorted by time."""
    out = []
    for raw in (text or "").splitlines():
        stamps = list(_LRC.finditer(raw))
        if not stamps:
            continue
        line = _LRC.sub("", raw).strip()
        for m in stamps:
            out.append([round(int(m.group(1)) * 60 + float(m.group(2)), 2), line])
    out.sort(key=lambda x: x[0])
    return out


def clean_title(title: str) -> str:
    """'Song (Remastered 2011)' / 'Song - 2011 Remaster' -> 'Song'."""
    t = re.sub(r"\s*[\(\[][^)\]]*[\)\]]", "", title or "")
    t = re.split(r"\s+-\s+", t)[0]
    return t.strip() or (title or "").strip()


def first_artist(artist: str) -> str:
    return re.split(r"\s*(?:,|&|\bfeat\.?|\bft\.?|\bx\b)\s*", artist or "", maxsplit=1)[0].strip()


def _norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


class Lyrics:
    def __init__(self, cache_file: Path | None = None, session: requests.Session | None = None):
        self.cache_file = Path(cache_file) if cache_file else None
        self.http = session or requests.Session()
        self.http.headers["User-Agent"] = UA
        self._lock = threading.Lock()
        self._cache: dict[str, dict] = {}
        self._pause_until = 0.0
        if self.cache_file and self.cache_file.exists():
            try:
                self._cache = json.loads(self.cache_file.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                self._cache = {}

    @staticmethod
    def key(title: str, artist: str, duration) -> str:
        return f"{_norm(first_artist(artist))}|{_norm(clean_title(title))}|{int(round(float(duration or 0)))}"

    def _save(self):
        if not self.cache_file:
            return
        try:
            self.cache_file.write_text(json.dumps(self._cache, ensure_ascii=False), encoding="utf-8")
        except OSError as e:
            log.debug("lyrics cache not saved: %s", e)

    def _req(self, path: str, params: dict):
        if time.time() < self._pause_until:
            raise RuntimeError("LRCLIB asked us to wait")
        r = self.http.get(API + path, params=params, timeout=8)
        if r.status_code == 429:
            self._pause_until = time.time() + float(r.headers.get("Retry-After") or 60)
            raise RuntimeError("LRCLIB rate limit")
        if r.status_code == 404:
            return None
        r.raise_for_status()
        return r.json()

    def _lookup(self, title: str, artist: str, album: str, duration: float) -> dict | None:
        dur = int(round(duration or 0))
        tries = []
        for t in dict.fromkeys([title, clean_title(title)]):
            for a in dict.fromkeys([artist, first_artist(artist)]):
                tries.append((t, a))
        # 1) exact match (LRCLIB wants the duration within ±2 s)
        for t, a in tries:
            p = {"track_name": t, "artist_name": a}
            if album:
                p["album_name"] = album
            if dur:
                p["duration"] = dur
            rec = self._req("/get", p)
            if rec and (rec.get("syncedLyrics") or rec.get("plainLyrics") or rec.get("instrumental")):
                return rec
            if album:  # the album name often differs between services
                p.pop("album_name")
                rec = self._req("/get", p)
                if rec and (rec.get("syncedLyrics") or rec.get("plainLyrics") or rec.get("instrumental")):
                    return rec
        # 2) search, closest duration first, synced preferred
        res = self._req("/search", {"track_name": clean_title(title), "artist_name": first_artist(artist)}) or []
        want_t, want_a = _norm(clean_title(title)), _norm(first_artist(artist))
        best, best_score = None, None
        for rec in res:
            if _norm(clean_title(rec.get("trackName", ""))) != want_t:
                continue
            if want_a and want_a not in _norm(rec.get("artistName", "")):
                continue
            gap = abs(float(rec.get("duration") or 0) - dur) if dur else 0
            if dur and gap > 8:
                continue
            score = gap - (5 if rec.get("syncedLyrics") else 0)
            if best_score is None or score < best_score:
                best, best_score = rec, score
        return best

    def get(self, title: str, artist: str, album: str = "", duration: float = 0) -> dict:
        """{"status": "synced"|"plain"|"instrumental"|"none", "lines": [[t, text]], "plain": str}"""
        if not title:
            return {"status": "none"}
        k = self.key(title, artist, duration)
        with self._lock:
            hit = self._cache.get(k)
        if hit and (hit.get("status") != "none" or time.time() - hit.get("at", 0) < NOT_FOUND_RETRY):
            return hit
        try:
            rec = self._lookup(title, artist, album, duration)
        except (requests.RequestException, RuntimeError, ValueError) as e:
            log.info("lyrics lookup failed for %s – %s: %s", artist, title, e)
            return {"status": "error"}          # not cached: try again next time
        if not rec:
            out = {"status": "none"}
        elif rec.get("instrumental"):
            out = {"status": "instrumental"}
        elif rec.get("syncedLyrics"):
            out = {"status": "synced", "lines": parse_lrc(rec["syncedLyrics"]),
                   "plain": rec.get("plainLyrics") or ""}
        else:
            out = {"status": "plain", "plain": rec.get("plainLyrics") or ""}
        out["at"] = int(time.time())
        with self._lock:
            self._cache[k] = out
            if len(self._cache) > 2000:
                for old in list(self._cache)[:200]:
                    self._cache.pop(old, None)
            self._save()
        return out


class DemoLyrics:
    """Made-up synced lyrics for the demo tracks."""

    WORDS = ["Neon lights on the avenue", "We keep moving through the night",
             "Every heartbeat on the radio", "Turn it up and hold on tight",
             "City sleeping, we are wide awake", "Dancing shadows on the wall",
             "One more song before the morning", "Feel the rhythm, feel it all",
             "", "Oh-oh, oh-oh", "Here we go again", "Never let the music end"]

    def get(self, title: str, artist: str, album: str = "", duration: float = 0) -> dict:
        dur = float(duration or 200)
        lines, t, i = [], 8.0, 0
        while t < dur - 6:
            lines.append([round(t, 2), self.WORDS[i % len(self.WORDS)]])
            t += 4.0 + (i % 3)
            i += 1
        return {"status": "synced", "lines": lines, "plain": "\n".join(x[1] for x in lines)}
