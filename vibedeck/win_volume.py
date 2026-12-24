"""Volume of the Pear Desktop app in the Windows volume mixer.

Pear's API passes volume changes to a YouTube Music page control that no
longer listens, so when Pear runs on this same Windows PC IsmaVibe sets the
app's own slider in the Windows mixer instead (only Pear's, never the PC's
master volume or other apps). Needs pycaw (installed on Windows only).
"""

from __future__ import annotations

import logging
import sys

log = logging.getLogger("vibedeck.volume")

APP_NAMES = ("youtube music.exe", "pear desktop.exe", "pear-desktop.exe")


def available() -> bool:
    if sys.platform != "win32":
        return False
    try:
        import pycaw  # noqa: F401
        return True
    except ImportError:
        return False


def _sessions(utilities=None):
    if utilities is None:
        import comtypes
        try:
            comtypes.CoInitialize()      # the web server answers from many threads
        except OSError:
            pass
        from pycaw.pycaw import AudioUtilities as utilities
    out = []
    for s in utilities.GetAllSessions():
        try:
            if s.Process and s.Process.name().lower() in APP_NAMES:
                out.append(s)
        except Exception:  # noqa: BLE001  (process ended meanwhile)
            continue
    return out


def get(utilities=None) -> int | None:
    """Pear's mixer volume (0-100), or None if Pear isn't playing sound."""
    for s in _sessions(utilities):
        try:
            return round(s.SimpleAudioVolume.GetMasterVolume() * 100)
        except Exception as e:  # noqa: BLE001
            log.debug("mixer read failed: %s", e)
    return None


def sounding(utilities=None) -> bool | None:
    """True if Pear is putting out sound right now, False if it's silent,
    None if we can't tell (no session, muted slider, or the meter failed).

    Pear's API doesn't always report a pause made from Pear itself, the
    media keys or Windows, so IsmaVibe listens to the app's level meter."""
    try:
        from pycaw.pycaw import IAudioMeterInformation
    except ImportError:
        try:
            from pycaw.api.endpointvolume import IAudioMeterInformation
        except ImportError:
            return None
    seen = False
    for s in _sessions(utilities):
        try:
            if s.SimpleAudioVolume.GetMasterVolume() <= 0.001 or s.SimpleAudioVolume.GetMute():
                continue                  # muted on purpose: the meter would read 0 anyway
            meter = s._ctl.QueryInterface(IAudioMeterInformation)
            seen = True
            if meter.GetPeakValue() > 0.0001:
                return True
        except Exception as e:  # noqa: BLE001
            log.debug("mixer meter failed: %s", e)
    return False if seen else None


def set(value: int, utilities=None) -> bool:  # noqa: A001
    done = False
    for s in _sessions(utilities):
        try:
            s.SimpleAudioVolume.SetMasterVolume(max(0, min(100, int(value))) / 100, None)
            done = True
        except Exception as e:  # noqa: BLE001
            log.debug("mixer write failed: %s", e)
    return done
