"""Active-user count: one tiny signal every 24 hours.

What goes out, and nothing else:
  - a random number made the first time VibeDeck runs (it says nothing
    about you, your PC or your music; it only makes each install count once)
  - the edition and the version

The PC decides when a signal is due and remembers it in vibedeck-id.json,
so one install sends one signal a day, however many screens are open.
The deck page sends it to GoatCounter as a counter image (the way
GoatCounter asks to be used), from whichever screen asks first.
"""

from __future__ import annotations

import json
import secrets
import threading
import time
from pathlib import Path
from urllib.parse import quote

COUNTER = "https://vibedeck-latchdrift.goatcounter.com/count"
EVERY = 24 * 3600


class Heartbeat:
    def __init__(self, path: Path, edition: str, version: str, now=time.time):
        self.path = Path(path)
        self.edition, self.version, self.now = edition, version, now
        self._lock = threading.Lock()
        self.data = self._load()

    def _load(self) -> dict:
        try:
            d = json.loads(self.path.read_text(encoding="utf-8"))
            if isinstance(d, dict) and isinstance(d.get("id"), str) and len(d["id"]) >= 16:
                return d
        except Exception:
            pass
        return {"id": secrets.token_hex(8), "last": 0}

    def _save(self):
        try:
            self.path.write_text(json.dumps(self.data), encoding="utf-8")
        except Exception:
            pass                        # a read-only folder just means it may count twice

    def due(self) -> dict:
        """The counter URL if this install hasn't checked in for 24 hours, else nothing.
        Marked as sent right away, so two screens asking at once send only one."""
        with self._lock:
            if self.now() - float(self.data.get("last") or 0) < EVERY:
                return {"due": False}
            self.data["last"] = int(self.now())
            self._save()
        p = f"/{self.edition}/{self.data['id']}"
        t = f"{self.edition} {self.version}"
        return {"due": True, "url": f"{COUNTER}?p={quote(p)}&t={quote(t)}"}
