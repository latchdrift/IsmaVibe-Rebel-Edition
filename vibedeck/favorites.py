"""Favorite songs: a list kept on the PC (vibedeck-favorites.json), shared by every screen.

Each favorite keeps what's needed to play it again (the catalog id) and to show it
(title, artist, album, cover, BPM and key). Newest first; adding a song that's
already there just moves it to the top.
"""

from __future__ import annotations

import json
import threading
import time
from pathlib import Path

FIELDS = ("id", "title", "artist", "album", "cover", "bpm", "camelot", "country")
MAX = 1000


class Favorites:
    def __init__(self, path: Path | None):
        self.path = Path(path) if path else None
        self._lock = threading.Lock()
        self.rev = 0
        self.items: list[dict] = self._load()

    def _load(self) -> list[dict]:
        if not self.path:
            return []
        try:
            d = json.loads(self.path.read_text(encoding="utf-8"))
            return [i for i in d if isinstance(i, dict) and i.get("id")] if isinstance(d, list) else []
        except Exception:  # noqa: BLE001
            return []

    def _save(self):
        if not self.path:
            return
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.items, ensure_ascii=False, indent=1), encoding="utf-8")
        tmp.replace(self.path)

    def list(self) -> list[dict]:
        with self._lock:
            return [dict(i) for i in self.items]

    def ids(self) -> list[str]:
        with self._lock:
            return [i["id"] for i in self.items]

    def add(self, track: dict) -> dict:
        tid = str(track.get("id") or "").strip()
        if not tid:
            raise ValueError("this song has no id to play it again")
        item = {k: track.get(k) for k in FIELDS if track.get(k) not in (None, "")}
        item["id"] = tid
        item["added"] = int(time.time())
        with self._lock:
            self.items = [item] + [i for i in self.items if i["id"] != tid]
            del self.items[MAX:]
            self.rev += 1
            self._save()
        return item

    def remove(self, tid: str) -> bool:
        tid = str(tid or "")
        with self._lock:
            n = len(self.items)
            self.items = [i for i in self.items if i["id"] != tid]
            changed = len(self.items) != n
            if changed:
                self.rev += 1
                self._save()
        return changed
