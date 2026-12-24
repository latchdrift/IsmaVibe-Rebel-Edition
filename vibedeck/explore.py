"""Explore a country: music from one country, ranked by how well it fits what's playing.

When someone picks a country on the deck:
  1. Wikidata gives the best-known bands and singers from that country
     (ordered by how many Wikipedias write about them).
  2. The music service (TIDAL or YouTube Music) is searched for each one's songs.
  3. Every song gets its BPM and key, like the regular suggestions.
  4. The deck ranks them against the song that's playing (close BPM, compatible
     key) and fills the screen; Auto-DJ picks from them too.

It runs in the background, step by step, and reports its progress so the deck
can show what it's doing. Results are kept for two weeks in vibedeck-explore.json,
so a country found once comes back right away.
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

log = logging.getLogger("vibedeck.explore")

SPARQL = "https://query.wikidata.org/sparql"
UA = "IsmaVibe (https://github.com/latchdrift; country explorer)"
KEEP_DAYS = 14
MAX_ARTISTS = 24          # artists asked for on the music service
PER_ARTIST = 3            # songs kept per artist
QUERY = """SELECT ?a ?aLabel ?links WHERE {
  ?c wdt:P297 "%s" .
  { VALUES ?kind { wd:Q215380 wd:Q2088357 wd:Q5741069 } ?a wdt:P31 ?kind ; wdt:P495 ?c . }
  UNION
  { VALUES ?job { wd:Q177220 wd:Q639669 wd:Q488205 wd:Q2252262 wd:Q753110 wd:Q36834 } ?a wdt:P106 ?job ; wdt:P27 ?c . }
  ?a wikibase:sitelinks ?links .
  FILTER(?links >= 3)
  SERVICE wikibase:label { bd:serviceParam wikibase:language "en,es,mul". }
} ORDER BY DESC(?links) LIMIT 120"""


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def same_artist(wanted: str, found: str) -> bool:
    """Is the song really by the artist we looked for? (search results bring other people too)"""
    a, b = norm(wanted), norm(found)
    if not a or not b:
        return (wanted or "").strip().lower() in (found or "").lower()   # names in other scripts
    return a == b or f" {a} " in f" {b} "     # "Mohammed Abdu" in "Mohammed Abdu, Rabeh Saqer"


class CountryExplorer:
    def __init__(self, catalog, enrich, cache_path: Path | None = None, session=None,
                 on_progress=None, artist_source=None):
        self.catalog = catalog            # TidalClient / YTMusicClient: search_tracks(query, limit)
        self.enrich = enrich              # adds bpm / key to a list of tracks, in place
        self.cache_path = Path(cache_path) if cache_path else None
        self.http = session or requests.Session()
        self.on_progress = on_progress or (lambda: None)
        self.artist_source = artist_source or self._wikidata
        self._lock = threading.Lock()
        self._jobs: dict[str, dict] = {}
        self._done: dict[str, dict] = self._load()

    # ------------------------------------------------------------ cache
    def _load(self) -> dict:
        if not self.cache_path:
            return {}
        try:
            d = json.loads(self.cache_path.read_text(encoding="utf-8"))
            fresh = time.time() - KEEP_DAYS * 86400
            return {k: v for k, v in d.items() if isinstance(v, dict) and v.get("at", 0) > fresh}
        except Exception:  # noqa: BLE001
            return {}

    def _save(self):
        if not self.cache_path:
            return
        try:
            tmp = self.cache_path.with_suffix(".tmp")
            tmp.write_text(json.dumps(self._done, ensure_ascii=False), encoding="utf-8")
            tmp.replace(self.cache_path)
        except Exception as e:  # noqa: BLE001
            log.info("explore cache not saved: %s", e)

    # ------------------------------------------------------------ public
    def tracks(self, cc: str) -> list[dict]:
        with self._lock:
            d = self._done.get(cc)
            return [dict(t) for t in d["tracks"]] if d else []

    def status(self, cc: str) -> dict:
        """What the deck shows: idle / artists / songs / bpm / done / empty / error, with counts."""
        if not cc:
            return {"cc": "", "phase": "idle"}
        with self._lock:
            job = self._jobs.get(cc)
            if job:
                return dict(job)
            d = self._done.get(cc)
            if d:
                return {"cc": cc, "phase": "done" if d["tracks"] else "empty", "songs": len(d["tracks"]),
                        "artists": d.get("artists", 0)}
        return {"cc": cc, "phase": "idle"}

    def start(self, cc: str, refresh: bool = False) -> dict:
        """Look the country up in the background (nothing to do if it's already known or running)."""
        cc = (cc or "").upper()
        if len(cc) != 2 or not cc.isalpha():
            return self.status("")
        with self._lock:
            if cc in self._jobs or (cc in self._done and not refresh):
                pass
            else:
                self._jobs[cc] = {"cc": cc, "phase": "artists", "songs": 0, "artists": 0, "done": 0,
                                  "started": time.time()}
                threading.Thread(target=self._run, args=(cc,), daemon=True).start()
        return self.status(cc)

    # ------------------------------------------------------------ the job
    def _step(self, cc, **kw):
        with self._lock:
            if cc in self._jobs:
                self._jobs[cc].update(kw)        # the decks read this through /api/state

    def _run(self, cc: str):
        try:
            artists = self.artist_source(cc)[:MAX_ARTISTS]
            self._step(cc, phase="songs", artists=len(artists), done=0)
            found, seen = [], set()
            for n, name in enumerate(artists, 1):
                try:
                    res = self.catalog.search_tracks(name, limit=10) or []
                except Exception as e:  # noqa: BLE001
                    log.info("search failed for %s: %s", name, e)
                    res = []
                mine = 0
                for t in res:
                    if mine >= PER_ARTIST or not t or not t.get("id") or t["id"] in seen:
                        continue
                    if not same_artist(name, t.get("artist", "")):
                        continue
                    seen.add(t["id"])
                    t["country"] = cc
                    found.append(t)
                    mine += 1
                self._step(cc, done=n, songs=len(found))
            self._step(cc, phase="bpm", done=0, total=len(found))
            for i in range(0, len(found), 6):               # BPM and key, a few at a time
                try:
                    self.enrich(found[i:i + 6])
                except Exception as e:  # noqa: BLE001
                    log.info("bpm lookup failed: %s", e)
                self._step(cc, done=min(i + 6, len(found)))
            keep = [{k: v for k, v in t.items() if not k.startswith("_")} for t in found]
            with self._lock:
                self._done[cc] = {"at": time.time(), "artists": len(artists), "tracks": keep}
                self._jobs.pop(cc, None)
                self._save()
        except Exception as e:  # noqa: BLE001
            log.warning("country explore failed for %s: %s", cc, e)
            with self._lock:
                self._jobs[cc] = {"cc": cc, "phase": "error", "message": str(e)[:200]}
            threading.Timer(60, lambda: self._forget_error(cc)).start()   # let it be tried again
        self.on_progress()

    def _forget_error(self, cc):
        with self._lock:
            if (self._jobs.get(cc) or {}).get("phase") == "error":
                self._jobs.pop(cc, None)

    def _wikidata(self, cc: str) -> list[str]:
        r = self.http.get(SPARQL, params={"query": QUERY % cc, "format": "json"},
                          headers={"User-Agent": UA, "Accept": "application/sparql-results+json"}, timeout=40)
        r.raise_for_status()
        names, seen = [], set()
        for b in r.json().get("results", {}).get("bindings", []):
            uri, label = b.get("a", {}).get("value"), b.get("aLabel", {}).get("value", "")
            if not label or uri in seen or re.fullmatch(r"Q\d+", label):
                continue
            seen.add(uri)
            names.append(label)
        return names
