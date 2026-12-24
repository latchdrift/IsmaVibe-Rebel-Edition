"""YouTube Music as the catalog: track info, "radio" suggestions and search.

There is no official YouTube Music API. This uses ytmusicapi, a community
library that speaks to YouTube Music the way its web page does. No account
is needed for what IsmaVibe asks: the radio of a song (the list YouTube Music
builds when you press play) and plain search.

Tracks come back in the same shape IsmaVibe used for TIDAL, so the vibe
scoring, BPM/key lookup, genres and lyrics work unchanged. The id of a track
is its YouTube videoId.
"""

from __future__ import annotations

import logging
import re
import threading
import time

log = logging.getLogger("vibedeck.ytmusic")

VIDEO_ID = re.compile(r"^[A-Za-z0-9_-]{11}$")


def _secs(length: str | None) -> int | None:
    """'3:45' / '1:02:03' -> seconds."""
    if not length:
        return None
    try:
        parts = [int(p) for p in str(length).split(":")]
    except ValueError:
        return None
    s = 0
    for p in parts:
        s = s * 60 + p
    return s


def _cover(thumbs) -> str | None:
    """Largest thumbnail, asked at 544 px (album art, not the video frame)."""
    if not thumbs:
        return None
    best = max(thumbs, key=lambda t: (t.get("width") or 0))
    url = best.get("url") or ""
    return re.sub(r"=w\d+-h\d+", "=w544-h544", url) or None


def to_track(t: dict) -> dict | None:
    vid = t.get("videoId")
    if not vid:
        return None
    artists = [a.get("name", "") for a in (t.get("artists") or []) if a.get("name")]
    album = (t.get("album") or {}).get("name", "") if isinstance(t.get("album"), dict) else (t.get("album") or "")
    return {
        "id": vid,
        "title": t.get("title", ""),
        "artist": ", ".join(artists),
        "album": album,
        # some radio items come without a thumbnail: the video's own image always exists
        "cover": _cover(t.get("thumbnail") or t.get("thumbnails")) or f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg",
        "bpm": None, "key": None, "key_scale": None, "tags": [],
        "popularity": None, "isrc": None,
        "explicit": bool(t.get("isExplicit")),
        "duration": _secs(t.get("length") or t.get("duration")),
        # songs ("ATV") are the album versions; music videos are often longer cuts
        "video": t.get("videoType") not in (None, "MUSIC_VIDEO_TYPE_ATV"),
        "source": "ytmusic",
    }


class YTMusicClient:
    source = "ytmusic"

    def __init__(self, language: str = "es", ytmusic=None):
        self._yt = ytmusic
        self._injected = ytmusic is not None     # tests pass a fake client
        self.language = language
        self._lock = threading.Lock()
        self._tracks: dict[str, dict] = {}
        self._radio: dict[str, tuple[float, list[dict]]] = {}

    @property
    def enabled(self) -> bool:
        return True

    @property
    def yt(self):
        if self._yt is None:
            from ytmusicapi import YTMusic
            self._yt = YTMusic(language=self.language)
        return self._yt

    @property
    def search_yt(self):
        """Search runs in English: ytmusicapi finds the "Songs" section of the results
        by its name, and in other languages ("Canciones") the songs filter comes back
        empty. The language only changes labels, never which songs exist."""
        if self.language.split("-")[0] == "en" or self._injected:
            return self.yt
        if getattr(self, "_yt_en", None) is None:
            from ytmusicapi import YTMusic
            self._yt_en = YTMusic(language="en")
        return self._yt_en

    def _search(self, query: str, limit: int) -> list[dict]:
        res = self.search_yt.search(query, filter="songs", limit=limit) or []
        if not res:
            # last resort: the unfiltered results, songs and videos only
            res = [r for r in (self.search_yt.search(query, limit=limit) or [])
                   if r.get("resultType") in ("song", "video")]
        return res

    def _remember(self, tracks: list[dict]):
        with self._lock:
            for t in tracks:
                self._tracks[t["id"]] = t
            if len(self._tracks) > 3000:
                for k in list(self._tracks)[:500]:
                    self._tracks.pop(k, None)

    # ------------------------------------------------------------- queries
    def radio(self, video_id: str, limit: int = 30) -> list[dict]:
        """The song's radio (what YouTube Music would play after it), first
        item is the song itself. Cached 10 min."""
        if not VIDEO_ID.match(video_id or ""):
            return []
        with self._lock:
            hit = self._radio.get(video_id)
        if hit and time.time() - hit[0] < 600:
            return hit[1]
        res = self.yt.get_watch_playlist(videoId=video_id, limit=limit, radio=True) or {}
        tracks = [t for t in (to_track(x) for x in res.get("tracks") or []) if t]
        self._remember(tracks)
        with self._lock:
            self._radio[video_id] = (time.time(), tracks)
            if len(self._radio) > 200:
                self._radio.pop(next(iter(self._radio)))
        return tracks

    def get_track(self, video_id: str) -> dict | None:
        with self._lock:
            t = self._tracks.get(video_id)
        if t:
            return t
        r = self.radio(video_id)
        return next((x for x in r if x["id"] == video_id), r[0] if r else None)

    def get_tracks(self, ids: list[str]) -> list[dict]:
        return [t for t in (self.get_track(i) for i in ids) if t]

    def similar(self, video_id: str, limit: int = 20) -> list[dict]:
        out = [t for t in self.radio(video_id, limit=max(limit + 5, 25)) if t["id"] != video_id]
        return out[:limit]

    def similar_ids(self, video_id: str, limit: int = 20) -> list[str]:
        return [t["id"] for t in self.similar(video_id, limit)]

    def search_tracks(self, query: str, limit: int = 10) -> list[dict]:
        """Several songs for a free query (an artist name, for the country explorer)."""
        res = self._search(query, limit)
        tracks = [t for t in (to_track(x) for x in res) if t][:limit]
        self._remember(tracks)
        return tracks

    def search_track(self, artist: str, title: str) -> dict | None:
        res = self._search(f"{artist} {title}", 5)
        tracks = [t for t in (to_track(x) for x in res) if t]
        self._remember(tracks)
        return tracks[0] if tracks else None
