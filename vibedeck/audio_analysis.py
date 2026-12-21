"""Estimate BPM and key by listening to a track's 30-second preview.

Used by "manual matching" when Deezer and GetSongBPM have no data for a song.
The same small algorithm runs in two places:
  - On the Android app, natively in Kotlin (AudioAnalyzer.kt), so the APK
    doesn't grow.
  - On a PC, here in Python with numpy + miniaudio (both optional: if they're
    missing, manual matching simply isn't offered).

Tempo: spectral-flux onset envelope -> autocorrelation, with a gentle
preference around 120 BPM. Key: chroma from the spectrum, matched against the
Krumhansl-Kessler major/minor profiles. Results are estimates, not lab data.
"""

from __future__ import annotations

import logging

log = logging.getLogger("vibedeck.analysis")

NOTES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
MAJOR = [6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88]
MINOR = [6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17]
SR = 11025


def _android_analyzer():
    try:
        from java import jclass  # only exists inside the Android app (Chaquopy)
        return jclass("io.github.latchdrift.vibedeck.AudioAnalyzer")
    except Exception:  # noqa: BLE001
        return None


def _numpy():
    try:
        import miniaudio  # noqa: F401
        import numpy  # noqa: F401
        return True
    except Exception:  # noqa: BLE001
        return False


class Analyzer:
    def __init__(self, session=None, timeout: float = 15.0):
        self.android = _android_analyzer()
        self.desktop = (not self.android) and _numpy()
        self.timeout = timeout
        self._s = session

    @property
    def available(self) -> bool:
        return bool(self.android or self.desktop)

    def analyze_url(self, url: str) -> dict | None:
        """Download a short preview (mp3) and return {bpm, note, scale}."""
        if self.android:
            out = str(self.android.analyze(url) or "")
            parts = out.split(";")
            if len(parts) != 3 or not parts[0]:
                return None
            return {"bpm": float(parts[0]), "note": parts[1], "scale": parts[2]}
        if self.desktop:
            import miniaudio
            import numpy as np
            import requests
            s = self._s or requests
            r = s.get(url, timeout=self.timeout)
            r.raise_for_status()
            dec = miniaudio.decode(r.content, output_format=miniaudio.SampleFormat.FLOAT32,
                                   nchannels=1, sample_rate=SR)
            y = np.asarray(dec.samples, dtype=np.float32)
            return analyze_samples(y, SR)
        return None


def analyze_samples(y, sr: int = SR) -> dict | None:
    """y: mono float samples at `sr`. Returns {bpm, note, scale} or None."""
    import numpy as np
    y = np.asarray(y, dtype=np.float64)
    if y.size < sr * 8:
        return None
    y = y / (np.max(np.abs(y)) or 1.0)

    # ---- tempo: onset envelope from spectral flux ------------------------
    n_fft, hop = 1024, 128
    win = np.hanning(n_fft)
    frames = 1 + (y.size - n_fft) // hop
    idx = np.arange(n_fft)[None, :] + hop * np.arange(frames)[:, None]
    spec = np.abs(np.fft.rfft(y[idx] * win, axis=1))
    logspec = np.log1p(100 * spec)
    flux = np.maximum(0.0, np.diff(logspec, axis=0)).sum(axis=1)
    k = 16
    flux = flux - np.convolve(flux, np.ones(k) / k, mode="same")
    flux = np.maximum(flux, 0)
    fps = sr / hop
    ac = np.correlate(flux, flux, mode="full")[flux.size - 1:]
    ac = ac / (ac[0] or 1.0)

    def at(lag):   # autocorrelation at a fractional lag (linear interpolation)
        lag = np.asarray(lag, dtype=np.float64)
        i0 = np.clip(np.floor(lag).astype(int), 0, ac.size - 2)
        f = lag - i0
        return ac[i0] * (1 - f) + ac[i0 + 1] * f

    # Score each tempo of one octave (78-156 BPM) together with its half and
    # double: a beat at T also shows up at T/2 and 2T, and picking the single
    # highest peak flips octaves at random (92 BPM read as 184, 175 as 87).
    # DJ tools show tempos in one octave for the same reason.
    bpms = np.arange(78.0, 156.0, 0.1)
    lag1 = 60.0 * fps / bpms
    score = at(lag1) + 0.5 * at(lag1 * 2) + 0.5 * at(lag1 / 2) + 0.25 * at(lag1 * 4)
    bpm = float(bpms[int(np.argmax(score))])

    # ---- key: chroma + Krumhansl profiles -------------------------------
    n_fft2, hop2 = 4096, 2048
    frames2 = 1 + (y.size - n_fft2) // hop2
    idx2 = np.arange(n_fft2)[None, :] + hop2 * np.arange(frames2)[:, None]
    mag = np.abs(np.fft.rfft(y[idx2] * np.hanning(n_fft2), axis=1)).mean(axis=0)
    freqs = np.fft.rfftfreq(n_fft2, 1.0 / sr)
    sel = (freqs >= 65) & (freqs <= 2000)
    pcs = (np.round(12 * np.log2(freqs[sel] / 440.0)).astype(int) + 9) % 12
    chroma = np.bincount(pcs, weights=np.sqrt(mag[sel]), minlength=12)
    chroma = (chroma - chroma.mean()) / (chroma.std() or 1.0)
    best = (-2.0, 0, "MAJOR")
    for prof, scale in ((MAJOR, "MAJOR"), (MINOR, "MINOR")):
        p = np.asarray(prof)
        p = (p - p.mean()) / p.std()
        for tonic in range(12):
            r = float(np.dot(chroma, np.roll(p, tonic)) / 12)
            if r > best[0]:
                best = (r, tonic, scale)
    return {"bpm": round(float(bpm), 1), "note": NOTES[best[1]], "scale": best[2]}
