"""One pace for every Deezer call IsmaVibe makes.

Deezer's public API allows about 50 requests every 5 seconds per IP and,
above that, answers 200 OK with {"error": {"code": 4, "message": "Quota
limit exceeded"}} instead of data. The Rebel Edition asks Deezer more often
(YouTube Music gives no ISRC, so songs are found by name), so all calls
share this pacer: at most ~7 per second, and a short rest when Deezer
says the quota is used up.
"""

from __future__ import annotations

import threading
import time

GAP = 0.15          # seconds between calls (~33 per 5 s, under Deezer's 50)
_lock = threading.Lock()
_next = [0.0]


class DeezerBusy(RuntimeError):
    pass


def wait():
    with _lock:
        now = time.time()
        at = max(now, _next[0])
        _next[0] = at + GAP
    if at > now:
        time.sleep(at - now)


def check(body):
    """Raise DeezerBusy on Deezer's quota answer (and rest a moment)."""
    err = (body or {}).get("error") if isinstance(body, dict) else None
    if isinstance(err, dict) and err.get("code") == 4:
        with _lock:
            _next[0] = max(_next[0], time.time() + 5)
        raise DeezerBusy("Deezer quota exceeded")
    return body


def get(session, url, params=None, timeout=8):
    """GET + JSON with pacing; one retry after a quota rest."""
    for attempt in (1, 2):
        wait()
        r = session.get(url, params=params or {}, timeout=timeout)
        r.raise_for_status()
        try:
            return check(r.json())
        except DeezerBusy:
            if attempt == 2:
                raise
