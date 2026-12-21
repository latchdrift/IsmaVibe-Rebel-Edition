"""Vibe scoring: how well a candidate track follows the one that is playing.

Combines BPM and key (looked up by audio_features: Deezer + GetSongBPM),
tone tags and popularity, maps keys to the Camelot wheel that DJs use for
harmonic mixing, and blends in TIDAL's own similarity ranking.
"""

from __future__ import annotations

# Camelot wheel: (note, scale) -> code. Minor = "A", major = "B".
_CAMELOT = {
    ("Ab", "MINOR"): "1A", ("B", "MAJOR"): "1B",
    ("Eb", "MINOR"): "2A", ("F#", "MAJOR"): "2B",
    ("Bb", "MINOR"): "3A", ("Db", "MAJOR"): "3B",
    ("F", "MINOR"): "4A", ("Ab", "MAJOR"): "4B",
    ("C", "MINOR"): "5A", ("Eb", "MAJOR"): "5B",
    ("G", "MINOR"): "6A", ("Bb", "MAJOR"): "6B",
    ("D", "MINOR"): "7A", ("F", "MAJOR"): "7B",
    ("A", "MINOR"): "8A", ("C", "MAJOR"): "8B",
    ("E", "MINOR"): "9A", ("G", "MAJOR"): "9B",
    ("B", "MINOR"): "10A", ("D", "MAJOR"): "10B",
    ("F#", "MINOR"): "11A", ("A", "MAJOR"): "11B",
    ("Db", "MINOR"): "12A", ("E", "MAJOR"): "12B",
}

_ENHARMONIC = {
    "C#": "Db", "D#": "Eb", "G#": "Ab", "A#": "Bb", "Gb": "F#",
    "Cb": "B", "Fb": "E", "E#": "F", "B#": "C",
}


def _norm_note(note: str | None) -> str | None:
    if not note:
        return None
    n = str(note).strip()
    if n.upper() in ("UNKNOWN", "NONE", ""):
        return None
    n = n.replace("Sharp", "#").replace("sharp", "#").replace("Flat", "b").replace("flat", "b")
    n = n[0].upper() + n[1:]
    return _ENHARMONIC.get(n, n)


def _norm_scale(scale: str | None) -> str | None:
    if not scale:
        return None
    s = str(scale).upper()
    if "MIN" in s:
        return "MINOR"
    if "MAJ" in s:
        return "MAJOR"
    return None


def camelot(key: str | None, scale: str | None) -> str | None:
    """Return the Camelot code (e.g. '8A') or None if unknown."""
    note, sc = _norm_note(key), _norm_scale(scale)
    if not note or not sc:
        return None
    return _CAMELOT.get((note, sc))


def _split(code: str):
    return int(code[:-1]), code[-1]


def key_compat(a: str | None, b: str | None) -> float | None:
    """0..1 harmonic compatibility between two Camelot codes."""
    if not a or not b:
        return None
    na, la = _split(a)
    nb, lb = _split(b)
    if a == b:
        return 1.0
    step = min((na - nb) % 12, (nb - na) % 12)
    if la == lb and step == 1:
        return 0.9          # one step around the wheel
    if na == nb and la != lb:
        return 0.85         # relative major/minor
    if la == lb and step == 2:
        return 0.6          # energy boost (+2), still works
    if la != lb and step == 1:
        return 0.55         # diagonal move
    return 0.25


def bpm_compat(a: float | None, b: float | None) -> float | None:
    """0..1 tempo closeness, allowing half/double time."""
    if not a or not b:
        return None
    best = min(abs(a - b), abs(a * 2 - b), abs(a - b * 2))
    pct = best / max(a, 1)
    if pct <= 0.03:
        return 1.0
    if pct >= 0.20:
        return 0.1
    return round(1.0 - (pct - 0.03) / 0.17 * 0.9, 3)


def energy_dir(cur_bpm: float | None, cand_bpm: float | None) -> str:
    """'up', 'down' or 'same' compared with what is playing."""
    if not cur_bpm or not cand_bpm:
        return "same"
    # compare in the closest octave so 64 vs 128 counts as same
    c = cand_bpm
    if abs(c * 2 - cur_bpm) < abs(c - cur_bpm):
        c *= 2
    elif abs(c / 2 - cur_bpm) < abs(c - cur_bpm):
        c /= 2
    diff = c - cur_bpm
    if diff > 4:
        return "up"
    if diff < -4:
        return "down"
    return "same"


def score(current: dict, cand: dict) -> int:
    """0..100 'vibe match' of a candidate against the current track."""
    parts, weights = [], []

    b = bpm_compat(current.get("bpm"), cand.get("bpm"))
    if b is not None:
        parts.append(b); weights.append(0.45)

    k = key_compat(current.get("camelot"), cand.get("camelot"))
    if k is not None:
        parts.append(k); weights.append(0.35)

    tags_a = set(current.get("tags") or [])
    tags_b = set(cand.get("tags") or [])
    if tags_a and tags_b:
        parts.append(len(tags_a & tags_b) / len(tags_a | tags_b)); weights.append(0.10)

    pop = cand.get("popularity")
    if isinstance(pop, (int, float)):
        parts.append(max(0.0, min(1.0, float(pop)))); weights.append(0.10)

    if not weights:
        # TIDAL already ranked these as similar; keep its order meaningful
        return int(cand.get("_rank_score", 70))

    total = sum(p * w for p, w in zip(parts, weights)) / sum(weights)
    # blend with TIDAL's own similarity rank so its taste still counts
    rank = cand.get("_rank_score", 70) / 100
    return int(round((total * 0.75 + rank * 0.25) * 100))


def annotate(current: dict, candidates: list[dict]) -> list[dict]:
    """Add camelot, energy direction and match score; sort best first."""
    current = dict(current)
    current.setdefault("camelot", camelot(current.get("key"), current.get("key_scale")))
    n = max(len(candidates), 1)
    for i, c in enumerate(candidates):
        c.setdefault("camelot", camelot(c.get("key"), c.get("key_scale")))
        c["_rank_score"] = 100 - int(40 * i / n)
        c["match"] = score(current, c)
        c["energy"] = energy_dir(current.get("bpm"), c.get("bpm"))
        c.pop("_rank_score", None)
    return sorted(candidates, key=lambda x: x["match"], reverse=True)
