"""Auto-DJ: keeps the party going by queueing the best vibe match.

Modes
  off     - only suggests, never queues by itself
  end     - (default) waits until the Sonos queue is about to run out,
            then adds the best match, so your own queue is respected
  always  - near the end of every song, puts the best match right after
            it, unless someone (a person or another VibeDeck) already
            queued something during this song: people go first

Runs in the server, not in the browser, so it keeps working when the
tablet screen turns off.
"""

from __future__ import annotations

import logging
import threading
import time

log = logging.getLogger("vibedeck.autodj")

MODES = ("off", "end", "always")


class AutoDJ:
    def __init__(self, engine, mode: str = "end", lead_seconds: int = 25,
                 interval: float = 3.0):
        self.engine = engine
        self.mode = mode if mode in MODES else "end"
        self.lead = int(lead_seconds)
        self.interval = interval
        self.last: dict | None = None      # last track Auto-DJ queued (for the UI)
        self.last_error = ""
        self._done_for: set[str] = set()   # track keys we already acted on
        self._recent_artists: list[str] = []
        self._snap_key = None              # song the queue snapshot belongs to
        self._snap: list[str] = []         # upcoming queue when that song started
        self.skipped_for_people = 0
        self._stop = threading.Event()
        self._thread = None

    # ------------------------------------------------------------ control
    def set_mode(self, mode: str):
        if mode not in MODES:
            raise ValueError(f"mode must be one of {MODES}")
        self.mode = mode
        log.info("Auto-DJ mode: %s", mode)

    def status(self) -> dict:
        return {"mode": self.mode, "last": self.last, "error": self.last_error,
                "lead_seconds": self.lead}

    def start(self):
        self._thread = threading.Thread(target=self._loop, name="autodj", daemon=True)
        self._thread.start()

    def stop(self):
        self._stop.set()

    # --------------------------------------------------------------- loop
    def _loop(self):
        while not self._stop.wait(self.interval):
            if self.mode == "off":
                continue
            try:
                self.tick()
            except Exception as e:  # noqa: BLE001
                self.last_error = str(e)
                log.warning("Auto-DJ tick failed: %s", e)

    @staticmethod
    def _key(st: dict) -> str:
        return st.get("tidal_id") or f"{st.get('artist','')}|{st.get('title','')}|{st.get('queue_pos')}"

    def tick(self):
        st = self.engine.bridge.state()
        if not st.get("title") or not st.get("from_queue"):
            return  # nothing playing, or Sonos is not using its queue
        playing = st.get("state") == "PLAYING"
        dur, pos = st.get("duration") or 0, st.get("position") or 0
        if not playing or not dur:
            return
        key = self._key(st)
        if key != self._snap_key:          # new song: remember what was queued
            self._snap_key = key
            try:
                self._snap = self.engine.bridge.upcoming_ids()
            except Exception as e:  # noqa: BLE001
                log.debug("queue snapshot failed: %s", e)
                self._snap = []
        remaining = dur - pos
        if remaining > self.lead:
            return
        if key in self._done_for:
            return
        try:  # read the queue again right before acting
            upcoming = self.engine.bridge.upcoming_ids()
        except Exception:  # noqa: BLE001
            upcoming = None
        queue_ends_here = not upcoming if upcoming is not None else not st.get("next")
        if self.mode == "end" and not queue_ends_here:
            return
        if self.mode == "always" and upcoming is not None:
            before = set(self._snap)
            if any(u not in before for u in upcoming):
                # someone queued during this song: let their pick play first
                self._done_for.add(key)
                self.skipped_for_people += 1
                log.info("Auto-DJ: someone already queued during this song, skipping")
                return

        pick = self._pick(st)
        self._done_for.add(key)
        if len(self._done_for) > 500:
            self._done_for = set(list(self._done_for)[-200:])
        if not pick:
            if "same kind of music" not in self.last_error:
                self.last_error = "Auto-DJ: no suggestion available for this song"
            return

        mode = "next" if self.mode == "always" else "end"
        self.engine.bridge.enqueue_tidal(
            pick["id"], mode, title=pick.get("title", ""), artist=pick.get("artist", ""),
            album=pick.get("album", ""), art=pick.get("cover") or "")
        self.engine.forget(pick["id"])
        self._recent_artists = ([pick.get("artist", "").lower()] + self._recent_artists)[:3]
        self.last = {"id": pick["id"], "title": pick.get("title"), "artist": pick.get("artist"),
                     "cover": pick.get("cover"), "match": pick.get("match"),
                     "mode": self.mode, "at": int(time.time())}
        self.last_error = ""
        log.info("Auto-DJ (%s) queued: %s - %s", self.mode, pick.get("artist"), pick.get("title"))

    def _pick(self, st: dict) -> dict | None:
        res = self.engine.suggestions(st)
        try:  # suggestions may be cached from before something was queued
            in_queue = set(self.engine.bridge.queue_ids())
        except Exception:  # noqa: BLE001
            in_queue = set()
        seen, items = set(), []
        for i in list(res.get("items") or []) + list(res.get("_pool") or []):
            if i.get("id") and i["id"] not in in_queue and i["id"] not in seen:
                seen.add(i["id"])
                items.append(i)
        self.last_error = ""
        if not items:
            return None
        cc = getattr(self.engine, "country_filter", "")
        if cc:
            # a country is picked: its artists first. If none of them fits (or
            # the radio has none), the party goes on with the rest.
            mine = [i for i in items if i.get("country") == cc]
            explore = getattr(self.engine, "explore_items", None)
            if explore:   # the country's own music, found by "explore a country"
                have = {i.get("id") for i in mine}
                mine += [i for i in explore(res) if i.get("id") and i["id"] not in in_queue and i["id"] not in have]
            pick = self._choose(st, res, mine)
            if pick:
                return pick
            self.last_error = ""
        return self._choose(st, res, items)

    def _choose(self, st: dict, res: dict, items: list) -> dict | None:
        if not items:
            return None
        avoid = {st.get("artist", "").lower(), *self._recent_artists}

        def ok(i):
            return i.get("artist", "").lower() not in avoid

        def same(i):
            return i.get("energy") in ("same", None)

        keep_genre = getattr(self.engine, "filter", "all") == "keep" and \
            bool((res.get("current") or {}).get("family"))
        if keep_genre:
            # "Mantener": never jump to another kind of music. Same family or a
            # neighbour first, then songs whose genre isn't known yet, and only
            # as a last resort the same artist again (same genre for sure).
            fits = [i for i in items if (i.get("gfit") or 0) >= 0.7]
            unknown = [i for i in items if i.get("gfit") is None]
            pools = ([i for i in fits if ok(i) and same(i)], [i for i in fits if ok(i)],
                     [i for i in unknown if ok(i) and same(i)], [i for i in unknown if ok(i)],
                     [i for i in fits if same(i)], fits)
        else:
            # prefer same energy, then anything, always skipping repeated artists
            pools = ([i for i in items if ok(i) and same(i)], [i for i in items if ok(i)], items)
        for pool in pools:
            if pool:
                return max(pool, key=lambda i: (i.get("gfit") or 0, i.get("match") or 0) if keep_genre
                           else (i.get("match") or 0))
        if keep_genre:
            self.last_error = "Auto-DJ: nothing in the same kind of music for this song"
        return None
