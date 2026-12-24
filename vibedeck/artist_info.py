"""The ⓘ card: who is this artist?

Who it is, members, years and country come from Wikidata (CC0): its
search finds the artist only when the description says it makes music
(a band, a singer…), never one of its albums or songs. The short review is
the summary of the artist's own Wikipedia article (CC BY-SA 4.0), Spanish
first, English if there's none; the deck credits and links it, as the
license asks. MusicBrainz is only a quiet extra for bands whose members
Wikidata doesn't list, and is skipped while it's busy: the card never
shows an error because of it.

Nothing is looked up until someone taps ⓘ; every answer is cached per
artist (a miss is retried after a day).
"""

from __future__ import annotations

import json
import logging
import threading
import time
from pathlib import Path
from urllib.parse import quote

import requests

log = logging.getLogger("vibedeck.artist")

MISS_RETRY = 24 * 3600
WD_API = "https://www.wikidata.org/w/api.php"
# a search hit is this artist only if its description says it makes music…
MUSIC = ("band", "banda", "group", "grupo", "singer", "cantante", "musician", "músico", "música", "rapper", "rapero",
         "duo", "dúo", "trio", "trío", "songwriter", "cantautor", "dj", "orchestra", "orquesta", "composer",
         "compositor", "producer", "productor", "vocalist", "vocalista", "music", "ensemble", "conjunto", "intérprete")
# …and it isn't one of its records, songs or labels
NOT_ARTIST = ("album", "álbum", "song", "canción", "single", "sencillo", "discograph", "discograf", "record label",
              "sello", "film", "película", "episode", "episodio", "video game", "videojuego", "tour", "gira")
BIO_MAX = 700            # characters of the Wikipedia summary shown in the card
LANGS = ("es", "en")


def _first(artist: str) -> str:
    from .audio_features import _first_artist
    return _first_artist(artist or "").strip()


def _norm(s: str) -> str:
    from .audio_features import _norm as n
    return n(s or "")


def _year(d: str | None) -> str:
    return (d or "")[:4]


def _short(text: str, limit: int = BIO_MAX) -> str:
    text = " ".join((text or "").split())
    if len(text) <= limit:
        return text
    cut = text[:limit]
    end = max(cut.rfind(". "), cut.rfind("! "), cut.rfind("? "))
    return cut[: end + 1] if end > limit * 0.5 else cut.rsplit(" ", 1)[0] + "…"


class ArtistInfo:
    def __init__(self, genres, cache_file: Path | None = None):
        self.genres = genres                       # shares its MusicBrainz pacing and HTTP session
        self.http: requests.Session = genres.http
        self.cache_file = Path(cache_file) if cache_file else None
        self._lock = threading.Lock()
        self._cache: dict[str, dict] = {}
        if self.cache_file and self.cache_file.exists():
            try:
                self._cache = json.loads(self.cache_file.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                self._cache = {}

    def _save(self):
        if not self.cache_file:
            return
        try:
            if len(self._cache) > 2000:
                keep = sorted(self._cache.items(), key=lambda kv: kv[1].get("at", 0))[-1500:]
                self._cache = dict(keep)
            self.cache_file.write_text(json.dumps(self._cache, ensure_ascii=False), encoding="utf-8")
        except OSError as e:
            log.debug("artist cache not saved: %s", e)

    # ------------------------------------------------------------ public
    def get(self, artist: str, lang: str = "es") -> dict:
        """The card in the screen's language: its Wikipedia first, the other one if there's none."""
        name = _first(artist)
        if not name:
            return {"found": False, "name": ""}
        langs = ("en", "es") if lang == "en" else ("es", "en")
        key = name.lower() + ("" if langs[0] == "es" else "|en")
        with self._lock:
            hit = self._cache.get(key)
        if hit and hit.get("v") == 2 and (hit.get("found") or time.time() - hit.get("at", 0) < MISS_RETRY):
            return hit
        try:
            info = self._lookup(name, artist, langs)
        except (requests.RequestException, RuntimeError, ValueError, KeyError) as e:
            log.info("artist info for %s failed: %s", name, e)
            return {"found": False, "name": name}          # not cached: the next tap tries again
        info.update(at=int(time.time()), v=2)
        with self._lock:
            self._cache[key] = info
            self._save()
        return info

    # ----------------------------------------------------------- sources
    def _wd(self, **params) -> dict:
        r = self.http.get(WD_API, params=dict(params, format="json"), timeout=8)
        r.raise_for_status()
        return r.json()

    def _find(self, name: str, langs=LANGS) -> str:
        """The Wikidata item of this artist: a search hit whose label is the name
        and whose description says it's a band, a singer, a musician…"""
        want = _norm(name)
        for lang in langs:
            hits = self._wd(action="wbsearchentities", search=name, language=lang, uselang=lang,
                            type="item", limit=10).get("search") or []
            best = None
            for h in hits:
                label, desc = _norm(h.get("label", "")), (h.get("description") or "").lower()
                if not label or not any(k in desc for k in MUSIC) or any(k in desc for k in NOT_ARTIST):
                    continue
                if label == want:
                    return h["id"]
                if best is None and (want in label or label in want) and abs(len(label) - len(want)) <= 4:
                    best = h["id"]
            if best:
                return best
        return ""

    def _lookup(self, name: str, full: str, langs=LANGS) -> dict:
        qid = self._find(name, langs)
        if not qid:
            return {"found": False, "name": name}
        ent = self._wd(action="wbgetentities", ids=qid, props="claims|sitelinks|labels",
                       sitefilter="eswiki|enwiki", languages="es|en")["entities"][qid]
        self._lang = langs[0]
        claims = ent.get("claims") or {}
        labels = ent.get("labels") or {}
        kinds = {c for c in _ids(claims, "P31")}
        group = "Q5" not in kinds
        start = _time(claims, "P571") or (_time(claims, "P2031") if group else "")
        end = _time(claims, "P576") or _time(claims, "P2032")
        info = {
            "found": True, "qid": qid, "kind": "group" if group else "person",
            "name": (labels.get(langs[0]) or labels.get(langs[1]) or {}).get("value") or name,
            "begin": start, "end": end, "ended": bool(end),
            "country": "", "area": "", "members": [], "bio": "", "bio_lang": "", "wiki_url": "", "wiki_title": "",
            "wd_url": f"https://www.wikidata.org/wiki/{qid}", "mb_url": "",
        }
        # members (bands): "has part(s)" with their start / end qualifiers
        mem, ids = [], []
        for c in (claims.get("P527") or [])[:30]:
            mid = (((c.get("mainsnak") or {}).get("datavalue") or {}).get("value") or {}).get("id")
            if not mid:
                continue
            q = c.get("qualifiers") or {}
            b, e = _qtime(q, "P580"), _qtime(q, "P582")
            mem.append({"qid": mid, "begin": b, "end": e, "ended": bool(e), "original": False, "roles": []})
            ids.append(mid)
        place = (_ids(claims, "P495") or _ids(claims, "P27") or _ids(claims, "P17"))[:1]
        names = self._labels(ids + place) if (ids or place) else {}
        for m in mem:
            m["name"] = names.get(m.pop("qid"), "")
        info["members"] = sorted([m for m in mem if m["name"]], key=lambda m: (m["ended"], m["begin"] or "9999", m["name"]))
        if place:
            info["area"] = names.get(place[0], "")
            info["country"] = self._iso(place[0])
        # the review: Spanish article first, English if there's none
        links = ent.get("sitelinks") or {}
        for lang in langs:
            title = (links.get(f"{lang}wiki") or {}).get("title")
            if title:
                w = self._summary(lang, title)
                if w:
                    info.update(w)
                    break
        # members Wikidata doesn't list: MusicBrainz may know them (never an error if it's busy)
        if group and not info["members"]:
            info.update(self._mb_members(name))
        if not info["country"] and getattr(self.genres, "country_cached", None):
            info["country"] = self.genres.country_cached(full) or ""
        return info

    def _labels(self, ids: list[str]) -> dict:
        out = {}
        for k in range(0, len(ids), 50):
            ents = self._wd(action="wbgetentities", ids="|".join(ids[k:k + 50]), props="labels",
                            languages="es|en").get("entities") or {}
            first = getattr(self, "_lang", "es")
            for q, e in ents.items():
                lb = e.get("labels") or {}
                out[q] = (lb.get(first) or lb.get("en" if first == "es" else "es") or {}).get("value", "")
        return out

    def _iso(self, qid: str) -> str:
        """2-letter code of a country item (P297), for the flag."""
        try:
            c = self._wd(action="wbgetclaims", entity=qid, property="P297").get("claims") or {}
            v = ((((c.get("P297") or [{}])[0].get("mainsnak") or {}).get("datavalue") or {}).get("value")) or ""
            return v.upper() if len(v) == 2 else ""
        except (requests.RequestException, ValueError):
            return ""

    def _summary(self, lang: str, title: str) -> dict:
        s = self.http.get(f"https://{lang}.wikipedia.org/api/rest_v1/page/summary/"
                          + quote(title.replace(" ", "_"), safe=""), timeout=8)
        if s.status_code != 200:
            return {}
        body = s.json()
        if body.get("type") == "disambiguation" or not body.get("extract"):
            return {}
        return {"bio": _short(body.get("extract", "")), "bio_lang": lang,
                "wiki_title": body.get("title") or title,
                "wiki_url": ((body.get("content_urls") or {}).get("desktop") or {}).get("page")
                            or f"https://{lang}.wikipedia.org/wiki/" + quote(title.replace(' ', '_'))}

    def _mb_members(self, name: str) -> dict:
        g = self.genres
        if not hasattr(g, "_mb") or time.time() < getattr(g, "_mb_off_until", 0):
            return {}
        try:
            res = g._mb("/artist", {"query": 'artist:"%s"' % name.replace('"', " "), "limit": 3}) or {}
            want = _norm(name)
            mbid = next((a.get("id") for a in res.get("artists") or []
                         if int(a.get("score") or 0) >= 90 and _norm(a.get("name", "")) == want), None)
            if not mbid:
                return {}
            a = g._mb(f"/artist/{mbid}", {"inc": "artist-rels"}) or {}
            m = self._members(a)
            return {"members": m, "mb_url": f"https://musicbrainz.org/artist/{mbid}"} if m else {}
        except (requests.RequestException, RuntimeError, ValueError) as e:
            log.info("musicbrainz members for %s skipped: %s", name, e)
            return {}

    @staticmethod
    def _members(a: dict) -> list[dict]:
        """Band members from MusicBrainz ("member of band", seen from the band), current ones first."""
        out, seen = [], set()
        for r in a.get("relations") or []:
            if r.get("type") != "member of band" or r.get("direction") != "backward":
                continue
            nm = (r.get("artist") or {}).get("name", "")
            if not nm or nm.lower() in seen:
                continue
            seen.add(nm.lower())
            attrs = [x for x in (r.get("attributes") or []) if x not in ("original", "additional", "eponymous")]
            out.append({"name": nm, "begin": _year(r.get("begin")), "end": _year(r.get("end")),
                        "ended": bool(r.get("ended")), "original": "original" in (r.get("attributes") or []),
                        "roles": attrs[:4]})
        out.sort(key=lambda m: (m["ended"], m["begin"] or "9999", m["name"]))
        return out[:24]


def _ids(claims: dict, prop: str) -> list[str]:
    out = []
    for c in claims.get(prop) or []:
        v = ((c.get("mainsnak") or {}).get("datavalue") or {}).get("value")
        if isinstance(v, dict) and v.get("id"):
            out.append(v["id"])
    return out


def _time(claims: dict, prop: str) -> str:
    for c in claims.get(prop) or []:
        v = ((c.get("mainsnak") or {}).get("datavalue") or {}).get("value")
        if isinstance(v, dict) and v.get("time"):
            return v["time"].lstrip("+")[:4]
    return ""


def _qtime(q: dict, prop: str) -> str:
    for c in q.get(prop) or []:
        v = (c.get("datavalue") or {}).get("value")
        if isinstance(v, dict) and v.get("time"):
            return v["time"].lstrip("+")[:4]
    return ""


class DemoArtistInfo:
    """Made-up cards for the demo mode (no network)."""

    def get(self, artist: str, lang: str = "es") -> dict:
        name = _first(artist) or "Demo"
        return {"found": True, "name": name, "kind": "group", "country": "CO", "area": "Bogotá",
                "begin": "2009", "end": "", "ended": False, "disambiguation": "demo band",
                "members": [{"name": "Ana Ruiz", "begin": "2009", "end": "", "ended": False, "original": True, "roles": ["lead vocals"]},
                            {"name": "Leo Prada", "begin": "2009", "end": "", "ended": False, "original": True, "roles": ["guitar"]},
                            {"name": "Tomás Gil", "begin": "2009", "end": "2015", "ended": True, "original": True, "roles": ["drums"]}],
                "bio": (f"{name} is a made-up band for IsmaVibe's demo mode. "
                        "The summary of its Wikipedia article would show here.") if lang == "en" else
                       (f"{name} es una banda inventada para el modo demo de IsmaVibe. "
                        "Aquí aparecería el resumen de su artículo en Wikipedia."),
                "bio_lang": lang, "wiki_title": name, "wiki_url": "https://es.wikipedia.org/wiki/Wikipedia",
                "wd_url": "https://www.wikidata.org", "mb_url": ""}
