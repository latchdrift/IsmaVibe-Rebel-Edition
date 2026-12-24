"""Genre and sub-genres of the song that's playing.

- Main genre: Deezer (the album's genre list), matched by ISRC, no key.
- Sub-genres: MusicBrainz community genres for the recording (by ISRC); when
  the recording has none, the artist's genres. MusicBrainz asks for at most one
  request per second and a meaningful User-Agent, so calls are serialized and
  spaced, and every answer is cached on disk.
- Backup community source: the artist's genres on GetSongBPM (same key as for
  BPM/key). Used when MusicBrainz is busy or declines (it answers 503 when an
  IP goes over ~1 request/second, e.g. several IsmaVibes on the same network).
"""

from __future__ import annotations

import json
import logging
import threading
import time
from pathlib import Path

import requests

from . import __version__, deezer_rate

log = logging.getLogger("vibedeck.genres")

DEEZER = "https://api.deezer.com"
MB = "https://musicbrainz.org/ws/2"
GSB_SEARCH = "https://api.getsong.co/search/"
UA = f"IsmaVibe-Rebel/{__version__} ( https://github.com/latchdrift/IsmaVibe-Rebel-Edition )"
MISS_RETRY = 3 * 24 * 3600
MAX_SUBS = 2


# Deezer's broad genres, some of which come shortened ("Alternativo" means
# alternative rock). Keys are lower-case, in Spanish and English.
FULL_NAME = {"alternativo": "Rock alternativo", "alternative": "Alternative rock",
             "electro": "Electrónica"}


# same genre written another way (MusicBrainz is in English): not repeated as a sub-genre
SAME_AS = {"rock alternativo": {"alternative rock", "alternative"}, "alternative rock": {"alternative"},
           "electrónica": {"electronic", "electronica"}, "música latina": {"latin"}, "latin music": {"latin"},
           "clásica": {"classical"}, "rap/hip hop": {"hip hop", "rap"}, "soul & funk": {"soul", "funk"}}


# Broad families, to check Deezer's album genre against what the community says
# about the song/artist. (keyword in a MusicBrainz genre -> family, label shown)
FAMILIES = [("metal", "Metal"), ("punk", "Punk"), ("rock", "Rock"), ("grunge", "Rock"),
            ("hip hop", "Hip hop"), ("rap", "Hip hop"), ("trap", "Hip hop"),
            ("reggaeton", "Reggaetón"), ("salsa", "Salsa"), ("merengue", "Merengue"), ("bachata", "Bachata"),
            ("cumbia", "Cumbia"), ("vallenato", "Vallenato"), ("latin", "Música latina"), ("bolero", "Bolero"),
            ("house", "Electrónica"), ("techno", "Electrónica"), ("trance", "Electrónica"), ("electro", "Electrónica"),
            ("edm", "Electrónica"), ("drum and bass", "Electrónica"), ("synth", "Electrónica"),
            ("jazz", "Jazz"), ("blues", "Blues"), ("reggae", "Reggae"), ("ska", "Ska"), ("country", "Country"),
            ("folk", "Folk"), ("classical", "Clásica"), ("r&b", "R&B"), ("soul", "Soul & Funk"), ("funk", "Soul & Funk"),
            ("disco", "Disco"), ("pop", "Pop")]
DEEZER_FAMILY = {"rock alternativo": "Rock", "alternative rock": "Rock", "rock": "Rock", "metal": "Metal",
                 "pop": "Pop", "electrónica": "Electrónica", "electronic": "Electrónica", "dance": "Electrónica",
                 "rap/hip hop": "Hip hop", "reggaetón": "Reggaetón", "reggaeton": "Reggaetón", "salsa": "Salsa",
                 "jazz": "Jazz", "blues": "Blues", "reggae": "Reggae", "country": "Country", "folk": "Folk",
                 "clásica": "Clásica", "classical": "Clásica", "r&b": "R&B", "soul & funk": "Soul & Funk"}


LATIN = {"Salsa", "Merengue", "Bachata", "Cumbia", "Vallenato", "Reggaetón", "Bolero", "Música latina"}
UMBRELLA = {"latin music": LATIN, "música latina": LATIN, "latina": LATIN, "latinoamericana": LATIN, "latin": LATIN,
            "rock": {"Rock", "Metal", "Punk"}, "rock alternativo": {"Rock", "Metal", "Punk"},
            "alternative rock": {"Rock", "Metal", "Punk"}, "metal": {"Metal"},
            "rap/hip hop": {"Hip hop", "Reggaetón"}, "dance": {"Electrónica", "Disco", "Pop"}}


def fits(deezer_main: str, fam: str) -> bool:
    low = (deezer_main or "").lower()
    return fam in UMBRELLA.get(low, set()) or DEEZER_FAMILY.get(low) == fam


def family_of(names_counts: list[tuple[str, int]]) -> str:
    """Most voted broad family among MusicBrainz genres ('' if none matches)."""
    score: dict[str, float] = {}
    for name, count in names_counts:
        n = name.lower()
        for kw, fam in FAMILIES:
            if kw in n:
                score[fam] = score.get(fam, 0) + max(1, count)
                break
    if not score:
        return ""
    # ties: the more specific family wins, "Pop" (the catch-all) last
    order = [fam for _, fam in FAMILIES]
    return max(score, key=lambda f: (score[f], -order.index(f)))


# Families that sit next to each other on a dance floor. "Mantener" (keep)
# only lets the next song move to the same family or a neighbour, so rock
# never jumps to salsa or country.
NEIGHBORS = {
    "Rock": {"Metal", "Punk", "Blues", "Pop"}, "Metal": {"Rock", "Punk"}, "Punk": {"Rock", "Metal", "Ska"},
    "Hip hop": {"R&B", "Reggaetón"}, "Reggaetón": {"Hip hop", "Música latina"},
    "Salsa": {"Merengue", "Bachata", "Cumbia", "Bolero", "Música latina"},
    "Merengue": {"Salsa", "Bachata", "Cumbia", "Música latina"},
    "Bachata": {"Salsa", "Merengue", "Bolero", "Música latina"},
    "Cumbia": {"Salsa", "Merengue", "Vallenato", "Música latina"}, "Vallenato": {"Cumbia", "Música latina"},
    "Bolero": {"Salsa", "Bachata", "Música latina"},
    "Música latina": {"Salsa", "Merengue", "Bachata", "Cumbia", "Vallenato", "Bolero", "Reggaetón"},
    "Electrónica": {"Disco", "Pop"}, "Disco": {"Electrónica", "Soul & Funk", "Pop"},
    "Jazz": {"Blues", "Soul & Funk"}, "Blues": {"Rock", "Jazz", "Soul & Funk", "Country"},
    "Reggae": {"Ska"}, "Ska": {"Reggae", "Punk"}, "Country": {"Folk", "Blues"}, "Folk": {"Country"},
    "Clásica": set(), "R&B": {"Hip hop", "Soul & Funk", "Pop"},
    "Soul & Funk": {"R&B", "Disco", "Jazz", "Blues"}, "Pop": {"Rock", "Electrónica", "R&B", "Disco"},
}
_LATIN_NAMES = {"latin music", "música latina", "latina", "latin", "latinoamericana"}


def family_label(name: str) -> str:
    """Broad family ("Rock", "Salsa"…) of a genre name from any source; '' if unknown."""
    low = (name or "").strip().lower()
    if not low:
        return ""
    if low in DEEZER_FAMILY:
        return DEEZER_FAMILY[low]
    if low in _LATIN_NAMES:
        return "Música latina"
    return family_of([(low, 1)])


def _country(artist: dict) -> str:
    """2-letter country of a MusicBrainz artist: its own 'country', else the
    country of its area (a band from Medellín is from CO)."""
    cc = (artist.get("country") or "").upper()
    if len(cc) == 2 and cc not in ("XW", "XE", "XU"):   # XW = worldwide, XE = Europe: not a country
        return cc
    for key in ("area", "begin-area"):
        codes = ((artist.get(key) or {}).get("iso-3166-1-codes") or [])
        if codes and len(codes[0]) == 2:
            return codes[0].upper()
    return ""


def genre_fit(a: str | None, b: str | None) -> float | None:
    """1 same family, 0.7 neighbour, 0 a jump; None if either is unknown."""
    if not a or not b:
        return None
    if a == b:
        return 1.0
    if b in NEIGHBORS.get(a, ()) or a in NEIGHBORS.get(b, ()):
        return 0.7
    return 0.0


def full_genre(name: str) -> str:
    return FULL_NAME.get((name or "").strip().lower(), (name or "").strip())


def _nice(name: str) -> str:
    name = (name or "").strip()
    return name[:1].upper() + name[1:] if name else name


class Genres:
    def __init__(self, cache_file: Path | None = None, session: requests.Session | None = None,
                 gsb_key: str = ""):
        self.gsb_key = (gsb_key or "").strip()
        self._mb_off_until = 0.0   # back off after a 503 instead of insisting
        self._mb_backoff = 60.0
        self.cache_file = Path(cache_file) if cache_file else None
        self.http = session or requests.Session()
        self.http.headers["User-Agent"] = UA
        self._lock = threading.Lock()
        self._mb_lock = threading.Lock()
        self._mb_last = 0.0
        self._cache: dict[str, dict] = {}
        if self.cache_file and self.cache_file.exists():
            try:
                self._cache = json.loads(self.cache_file.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                self._cache = {}

    # ------------------------------------------------------------- helpers
    def _save(self):
        if not self.cache_file:
            return
        try:
            self.cache_file.write_text(json.dumps(self._cache, ensure_ascii=False), encoding="utf-8")
        except OSError as e:
            log.debug("genre cache not saved: %s", e)

    def _get(self, url: str, params: dict | None = None):
        if url.startswith(DEEZER):
            deezer_rate.wait()
        r = self.http.get(url, params=params or {}, timeout=8)
        if r.status_code == 404:
            return None
        if r.status_code in (429, 503):
            raise RuntimeError(f"busy ({r.status_code})")
        r.raise_for_status()
        body = r.json()
        return deezer_rate.check(body) if url.startswith(DEEZER) else body

    def _mb(self, path: str, params: dict):
        """MusicBrainz: one request at a time, at least 1.1 s apart; after a 503
        it rests 1 min, then 2, 4… up to 30 min."""
        if time.time() < self._mb_off_until:
            raise RuntimeError("musicbrainz resting after 503")
        with self._mb_lock:
            wait = self._mb_last + 1.1 - time.time()
            if wait > 0:
                time.sleep(wait)
            try:
                out = self._get(MB + path, dict(params, fmt="json"))
                self._mb_backoff = 60.0
                return out
            except RuntimeError:
                self._mb_off_until = time.time() + self._mb_backoff
                log.warning("musicbrainz busy (503), resting %d s", self._mb_backoff)
                self._mb_backoff = min(self._mb_backoff * 2, 1800.0)
                raise
            finally:
                self._mb_last = time.time()

    # ------------------------------------------------------------- sources
    def deezer_genre(self, isrc: str, title: str, artist: str) -> str:
        tr = None
        if isrc:
            tr = self._get(f"{DEEZER}/track/isrc:{isrc}")
            if tr and tr.get("error"):
                tr = None
        if not tr and title:
            from .audio_features import _clean_title, _first_artist, _norm
            art, ttl = _first_artist(artist), _clean_title(title)
            want_a, want_t = _norm(art), _norm(ttl)
            for q in (f'artist:"{art}" track:"{ttl}"', f"{art} {ttl}"):   # strict search misses some artists
                res = self._get(f"{DEEZER}/search", {"q": q, "limit": 8}) or {}
                for d in res.get("data") or []:
                    got_a = _norm((d.get("artist") or {}).get("name", ""))
                    got_t = _norm(_clean_title(d.get("title", "")))
                    if got_a and (want_a in got_a or got_a in want_a) and got_t and (
                            want_t == got_t or want_t in got_t or got_t in want_t):
                        tr = d
                        break
                if tr:
                    break
        alb = ((tr or {}).get("album") or {}).get("id")
        if not alb:
            return ""
        a = self._get(f"{DEEZER}/album/{alb}") or {}
        names = [g.get("name", "") for g in (a.get("genres") or {}).get("data") or []]
        return full_genre(next((n for n in names if n), ""))

    def gsb_genres(self, title: str, artist: str) -> list[tuple[str, int]]:
        """Artist genres from GetSongBPM. They come in alphabetical order
        (country, pop, rock), not by importance, so all weigh the same."""
        if not self.gsb_key or not (title and artist):
            return []
        from .audio_features import _clean_title, _first_artist, _norm
        art, ttl = _first_artist(artist), _clean_title(title)
        res = self._get(GSB_SEARCH, {"api_key": self.gsb_key, "type": "both",
                                     "lookup": f"song:{ttl} artist:{art}", "limit": 5}) or {}
        hits = res.get("search")
        if not isinstance(hits, list):
            res = self._get(GSB_SEARCH, {"api_key": self.gsb_key, "type": "artist", "lookup": art, "limit": 3}) or {}
            hits = [{"artist": a} for a in res.get("search") or []] if isinstance(res.get("search"), list) else []
        want = _norm(art)
        for h in hits:
            a = h.get("artist") or {}
            got = _norm(a.get("name", ""))
            if want and got and (want in got or got in want) and a.get("genres"):
                g = [x for x in a["genres"] if x]
                return [(x, 1) for x in g]
        return []

    @staticmethod
    def _top(genres: list) -> list[str]:
        g = sorted((x for x in genres or [] if x.get("name")), key=lambda x: -int(x.get("count") or 0))
        return [x["name"] for x in g]

    def mb_genres(self, isrc: str, artist: str) -> tuple[list[str], str]:
        """(genres, 'recording'|'artist')"""
        artist_id = None
        if isrc:
            try:
                res = self._mb(f"/isrc/{isrc}", {"inc": "artists genres"}) or {}
            except requests.HTTPError as e:   # an odd ISRC shouldn't hide the artist's genres
                log.info("musicbrainz isrc %s: %s", isrc, e)
                res = {}
            counts: dict[str, int] = {}
            for rec in res.get("recordings") or []:
                for g in rec.get("genres") or []:
                    counts[g["name"]] = counts.get(g["name"], 0) + int(g.get("count") or 1)
                if not artist_id:
                    credit = (rec.get("artist-credit") or [{}])[0]
                    artist_id = (credit.get("artist") or {}).get("id")
            if counts:
                return sorted(counts.items(), key=lambda x: -x[1]), "recording"
        if not artist_id and artist:
            res = self._mb("/artist", {"query": f'artist:"{artist}"', "limit": 1}) or {}
            hit = (res.get("artists") or [None])[0]
            if hit and int(hit.get("score") or 0) >= 90:
                artist_id = hit.get("id")
        if artist_id:
            a = self._mb(f"/artist/{artist_id}", {"inc": "genres"}) or {}
            g = sorted((x for x in a.get("genres") or [] if x.get("name")), key=lambda x: -int(x.get("count") or 0))
            return [(x["name"], int(x.get("count") or 0)) for x in g], "artist"
        return [], ""

    # ------------------------------------------------------ artist family
    @staticmethod
    def _fam_key(artist: str) -> str:
        from .audio_features import _first_artist
        return "fam:" + _first_artist(artist or "").strip().lower()

    def family_cached(self, artist: str) -> str | None:
        """Family already known for this artist ('' = looked up, unknown); None = not yet."""
        with self._lock:
            hit = self._cache.get(self._fam_key(artist))
        if not hit or hit.get("v") != 2 or (not hit.get("fam") and time.time() - hit.get("at", 0) >= MISS_RETRY):
            return None   # v2 also keeps the artist's country: older entries are looked up once more
        return hit.get("fam", "")

    def country_cached(self, artist: str) -> str | None:
        """Artist's country as a 2-letter code ('CO', 'PR'…), '' if MusicBrainz
        doesn't say, None if not looked up yet."""
        if self.family_cached(artist) is None:
            return None
        with self._lock:
            return (self._cache.get(self._fam_key(artist)) or {}).get("cc", "")

    def artist_family(self, artist: str, isrc: str = "", title: str = "") -> str:
        """Broad family of an artist: MusicBrainz tags (what people file them
        under), else the Deezer genre of this song. Cached per artist."""
        known = self.family_cached(artist)
        if known is not None:
            return known
        from .audio_features import _first_artist, _norm
        name = _first_artist(artist or "").strip()
        if not name:
            return ""
        fam, cc = "", ""
        try:
            q = name.replace('"', " ").replace("\\", " ")
            res = self._mb("/artist", {"query": f'artist:"{q}"', "limit": 3}) or {}
            want = _norm(name)
            for a in res.get("artists") or []:
                got = _norm(a.get("name", ""))
                if int(a.get("score") or 0) < 90 or not got or not (want == got or want in got or got in want):
                    continue
                fam = family_of([(t.get("name", ""), int(t.get("count") or 1)) for t in a.get("tags") or []])
                cc = _country(a)
                break
        except (requests.RequestException, RuntimeError, ValueError) as e:
            log.info("musicbrainz artist %s: %s", name, e)
        if not fam:
            try:
                fam = family_label(self.deezer_genre(isrc, title, artist))
            except (requests.RequestException, RuntimeError, ValueError) as e:
                log.info("deezer genre for family failed for %s: %s", name, e)
                return ""   # not cached: try again later
        with self._lock:
            self._cache[self._fam_key(artist)] = {"fam": fam, "cc": cc, "at": int(time.time()), "v": 2}
            self._save()
        return fam

    def cached(self, isrc: str = "", title: str = "", artist: str = "") -> dict | None:
        """This song's genre if it was already looked up (no network)."""
        k = isrc or f"{(artist or '').lower()}|{(title or '').lower()}"
        with self._lock:
            hit = self._cache.get(k)
        return hit if hit and hit.get("main") else None

    # ------------------------------------------------------------- public
    def get(self, isrc: str = "", title: str = "", artist: str = "") -> dict:
        """{"main": "Rock", "subs": ["Hard rock", "Glam metal"], "from": "recording"|"artist"|""}"""
        if not (isrc or title):
            return {"main": "", "subs": []}
        k = isrc or f"{artist.lower()}|{title.lower()}"
        with self._lock:
            hit = self._cache.get(k)
        if hit and hit.get("from") == "gsb" and not hit.get("v"):
            hit = None   # first GetSongBPM answers weighed alphabetical order: redo
        if hit and (hit.get("main") or hit.get("subs") or time.time() - hit.get("at", 0) < MISS_RETRY):
            return hit
        deezer_failed = False
        try:
            main = self.deezer_genre(isrc, title, artist)
        except (requests.RequestException, RuntimeError, ValueError) as e:
            log.info("deezer genre failed for %s – %s: %s", artist, title, e)
            main, deezer_failed = "", True
        try:
            names, src = self.mb_genres(isrc, artist)
        except (requests.RequestException, RuntimeError, ValueError) as e:
            log.warning("musicbrainz genres failed for %s – %s: %s", artist, title, e)
            names, src = [], ""
            try:
                names = self.gsb_genres(title, artist)
                src = "gsb" if names else ""
            except (requests.RequestException, RuntimeError, ValueError) as e2:
                log.info("getsongbpm genres failed for %s – %s: %s", artist, title, e2)
            if not names:
                return {"main": main, "subs": [], "from": "", "partial": True,
                        "error": str(e)[:200]}   # not cached: retry later
        # Deezer files whole albums under one genre and sometimes misses (a rock
        # band's album as "Pop"). When the song's/artist's genres point to another
        # family, that family wins.
        fam = family_of(names)
        if fam and not fits(main, fam):
            main = fam
        names = [n for n, _ in names]
        low = main.lower()
        skip = {low} | SAME_AS.get(low, set())
        subs = []
        if src == "gsb" and low != "pop":
            skip.add("pop")
        for n in names:
            if n.lower() not in skip and n.lower() not in (s.lower() for s in subs):
                subs.append(_nice(n))
            if len(subs) >= MAX_SUBS:
                break
        out = {"main": main, "subs": subs, "from": src if (subs or src == "gsb") else "", "at": int(time.time()), "v": 2}
        if deezer_failed and not main:
            return dict(out, partial=True)     # Deezer busy: show what we have, don't remember it
        with self._lock:
            self._cache[k] = out
            if len(self._cache) > 3000:
                for old in list(self._cache)[:300]:
                    self._cache.pop(old, None)
            self._save()
        return out


class DemoGenres:
    MAP = {"energetic": ("Electronic", ["Synthwave", "Nu-disco"]), "festive": ("Latin Music", ["Cumbia", "Salsa"]),
           "mellow": ("Jazz", ["Soul jazz"]), "groovy": ("R&B", ["Neo soul", "Funk"]),
           "warm": ("Pop", ["Indie pop"]), "upbeat": ("Pop", ["Dance-pop"]), "night": ("Electronic", ["Deep house"])}

    def __init__(self, tags_of):
        self.tags_of = tags_of

    def get(self, isrc: str = "", title: str = "", artist: str = "") -> dict:
        tags = self.tags_of(title) or []
        main, subs = self.MAP.get(tags[0] if tags else "", ("Pop", []))
        return {"main": main, "subs": subs, "from": "recording"}
