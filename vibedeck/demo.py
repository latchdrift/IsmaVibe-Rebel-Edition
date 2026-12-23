"""Demo mode: fake Sonos + fake TIDAL so the UI can be tried with no
speakers and no API keys (python -m vibedeck --demo)."""

from __future__ import annotations

import random
import time

_PALETTE = ["#ff4d6d", "#ffb703", "#3a86ff", "#8338ec", "#06d6a0",
            "#fb5607", "#00b4d8", "#e63946", "#2ec4b6", "#f72585"]

_CATALOG = [
    # id, title, artist, album, bpm, key, scale, tags
    ("1001", "Neon Avenue", "Midnight Ferry", "City Lights", 122, "A", "MINOR", ["energetic", "night"]),
    ("1002", "Golden Hour Drive", "Sol Collective", "Coastline", 118, "C", "MAJOR", ["warm", "upbeat"]),
    ("1003", "Pulse Theory", "Kilowatt Kids", "Voltage", 126, "E", "MINOR", ["energetic", "dark"]),
    ("1004", "Cumbia del Puerto", "Los Faroles", "Marea", 96, "G", "MAJOR", ["festive", "warm"]),
    ("1005", "Slow Motion Party", "Velvet Arcade", "Afterglow", 104, "D", "MINOR", ["groovy", "night"]),
    ("1006", "Static Hearts", "Paper Planets", "Orbit", 124, "A", "MAJOR", ["upbeat", "bright"]),
    ("1007", "Bailando en Bogotá", "La Sabana Sound", "Altiplano", 100, "F", "MAJOR", ["festive", "upbeat"]),
    ("1008", "Afterhours", "Midnight Ferry", "City Lights", 120, "D", "MINOR", ["night", "groovy"]),
    ("1009", "Firefly Club", "Neon Tigers", "Jungle Glow", 128, "B", "MINOR", ["energetic", "bright"]),
    ("1010", "Sunday Vinyl", "The Low Lamps", "Dust & Grooves", 92, "Bb", "MAJOR", ["mellow", "warm"]),
    ("1011", "Electric Salsa", "Orquesta Nova", "Voltaje Latino", 110, "C", "MINOR", ["festive", "energetic"]),
    ("1012", "Higher Ground Loop", "Kilowatt Kids", "Voltage", 130, "E", "MINOR", ["energetic", "dark"]),
]


def _art(title: str, color: str) -> str:
    initials = "".join(w[0] for w in title.split()[:2]).upper()
    svg = (
        "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 300 300'>"
        f"<defs><linearGradient id='g' x1='0' y1='0' x2='1' y2='1'>"
        f"<stop offset='0' stop-color='{color}'/><stop offset='1' stop-color='#111'/>"
        "</linearGradient></defs><rect width='300' height='300' fill='url(#g)'/>"
        "<circle cx='150' cy='150' r='95' fill='none' stroke='rgba(255,255,255,.25)' stroke-width='18'/>"
        f"<text x='150' y='172' font-family='Arial' font-size='64' font-weight='700' "
        f"fill='white' text-anchor='middle'>{initials}</text></svg>"
    )
    from urllib.parse import quote
    return "data:image/svg+xml;utf8," + quote(svg)


def _track(row, i):
    tid, title, artist, album, bpm, key, scale, tags = row
    return {"id": tid, "title": title, "artist": artist, "album": album,
            "cover": _art(title, _PALETTE[i % len(_PALETTE)]), "bpm": bpm,
            "key": key, "key_scale": scale, "tags": tags,
            "popularity": round(random.uniform(0.4, 0.95), 2),
            "explicit": False, "duration": 200 + i * 7, "source": "tidal"}


TRACKS = {row[0]: _track(row, i) for i, row in enumerate(_CATALOG)}


class DemoBridge:
    def __init__(self):
        self.room = "Sala (demo)"
        self.queue = ["1001", "1002", "1003", "1004"]
        self.pos = 1
        self.started = time.time()
        self.playing = True
        self.paused_at = 0
        self.volume = 35

    def _elapsed(self):
        if not self.playing:
            return self.paused_at
        e = int(time.time() - self.started)
        dur = TRACKS[self.queue[self.pos - 1]]["duration"]
        if e >= dur:
            self._advance()
            return 0
        return e

    def _advance(self):
        if self.pos < len(self.queue):
            self.pos += 1
        self.started = time.time()

    def rooms(self):
        return [{"name": "Sala (demo)", "label": "Sala (demo)"},
                {"name": "Terraza (demo)", "label": "Terraza (demo)"}]

    def set_room(self, name):
        self.room = name

    def state(self, queue_preview=5):
        el = self._elapsed()
        t = TRACKS[self.queue[self.pos - 1]]
        nxt = [{"title": TRACKS[i]["title"], "artist": TRACKS[i]["artist"],
                "art": TRACKS[i]["cover"]} for i in self.queue[self.pos:self.pos + queue_preview]]
        return {"room": self.room, "state": "PLAYING" if self.playing else "PAUSED_PLAYBACK",
                "title": t["title"], "artist": t["artist"], "album": t["album"],
                "art": t["cover"], "position": el, "duration": t["duration"],
                "uri": f"x-sonos-http:track%2f{t['id']}.flac?sid=174",
                "tidal_id": t["id"], "from_queue": True, "queue_pos": self.pos,
                "next": nxt, "queue_left": len(self.queue) - self.pos,
                "volume": self.volume, "speaker_ip": "demo"}

    def queue_ids(self):
        return set(self.queue)

    def queue_list(self, max_items=300):
        items = [{"n": i + 1, "title": TRACKS[t]["title"], "artist": TRACKS[t]["artist"],
                  "art": TRACKS[t]["cover"], "duration": TRACKS[t]["duration"], "tidal_id": t}
                 for i, t in enumerate(self.queue)]
        return {"from_queue": True, "current": self.pos, "position": self._elapsed(),
                "duration": TRACKS[self.queue[self.pos - 1]]["duration"], "items": items}

    def upcoming_ids(self):
        return list(self.queue[self.pos:])

    def control(self, action, value=None):
        if action in ("toggle", "play", "pause"):
            if self.playing and action != "play":
                self.paused_at = self._elapsed(); self.playing = False
            elif not self.playing and action != "pause":
                self.started = time.time() - self.paused_at; self.playing = True
        elif action == "next":
            self._advance()
        elif action == "previous":
            if self.pos > 1:
                self.pos -= 1
            self.started = time.time()
        elif action == "seek":
            s = max(0.0, float(value))
            if self.playing:
                self.started = time.time() - s
            else:
                self.paused_at = s
        elif action == "volume":
            self.volume = max(0, min(100, int(value)))

    def enqueue_tidal(self, track_id, mode="next", **_):
        if mode == "end":
            self.queue.append(track_id); at = len(self.queue)
        else:
            self.queue.insert(self.pos, track_id); at = self.pos + 1
            if mode == "now":
                self._advance()
        cur = self.pos if mode != "now" else at
        eta = None
        if mode != "now":
            left = TRACKS[self.queue[self.pos - 1]]["duration"] - self._elapsed()
            eta = left + sum(TRACKS[t]["duration"] for t in self.queue[self.pos:at - 1])
        return {"ok": True, "position": at, "mode": mode, "note": "", "current": cur,
                "ahead": max(0, at - cur - 1), "eta": eta}


class DemoTidal:
    enabled = True

    def get_track(self, tid):
        return TRACKS.get(str(tid))

    def similar(self, tid, limit=20):
        return [dict(t) for k, t in TRACKS.items() if k != str(tid)][:limit]

    def search_track(self, artist, title):
        return None

    def search_tracks(self, query, limit=10):
        import time
        time.sleep(.3)
        q = (query or "").lower()
        return [dict(t) for t in TRACKS.values() if t["artist"].lower() == q][:limit]


def demo_artists(cc):
    """Demo mode: every country "has" the demo artists, found a bit slowly so the deck shows its progress."""
    import time
    time.sleep(1.5)
    seen = []
    for t in TRACKS.values():
        if t["artist"] not in seen:
            seen.append(t["artist"])
    return seen
