"""Pear's sound, sent to the TV (or any deck that asks for it).

Pear plays on this PC. When a deck turns on "Audio en esta TV", IsmaVibe
captures only Pear's own sound with Windows' per-app loopback (Windows 10
2004 or later): no WhatsApp voice notes, no notifications, nothing else
from the PC. The deck receives plain 16-bit stereo PCM at 48 kHz
(about 1.5 Mbps) and plays it with Web Audio, a few hundred ms behind.

Capture only runs while at least one deck is listening.
"""

from __future__ import annotations

import ctypes
import logging
import queue
import sys
import threading
import time

log = logging.getLogger("vibedeck.tvaudio")

RATE, CHANNELS, BYTES = 48000, 2, 2
FRAME = CHANNELS * BYTES
CHUNK = RATE * FRAME // 20          # 50 ms of sound per piece sent to the decks
APP_NAMES = ("youtube music.exe", "pear desktop.exe", "pear-desktop.exe")
MIN_BUILD = 19041                    # per-app loopback appeared in Windows 10 2004


def available() -> bool:
    if sys.platform != "win32":
        return False
    try:
        if sys.getwindowsversion().build < MIN_BUILD:
            return False
        import comtypes  # noqa: F401
        return True
    except Exception:  # noqa: BLE001
        return False


def pear_pid() -> int | None:
    """Pear's main process (its sound comes from child processes; the whole
    tree is captured)."""
    import psutil
    pears = [p for p in psutil.process_iter(["pid", "name", "ppid"])
             if (p.info.get("name") or "").lower() in APP_NAMES]
    ids = {p.info["pid"] for p in pears}
    for p in pears:
        if p.info.get("ppid") not in ids:
            return p.info["pid"]
    return pears[0].info["pid"] if pears else None


# --------------------------------------------------------------- WASAPI
def _com():
    """COM interfaces for per-app loopback (built on first use, Windows only)."""
    import comtypes
    from comtypes import COMMETHOD, GUID, HRESULT, IUnknown, COMObject
    from ctypes import POINTER, Structure, c_int, c_int64, c_uint32, c_uint64, c_ulong, c_ushort, c_void_p

    class WAVEFORMATEX(Structure):
        _fields_ = [("wFormatTag", c_ushort), ("nChannels", c_ushort), ("nSamplesPerSec", c_ulong),
                    ("nAvgBytesPerSec", c_ulong), ("nBlockAlign", c_ushort), ("wBitsPerSample", c_ushort),
                    ("cbSize", c_ushort)]

    class IAudioCaptureClient(IUnknown):
        _iid_ = GUID("{C8ADBD64-E71E-48a0-A4DE-185C395CD317}")
        _methods_ = [
            COMMETHOD([], HRESULT, "GetBuffer", (["out"], POINTER(POINTER(ctypes.c_ubyte)), "data"),
                      (["out"], POINTER(c_uint32), "frames"), (["out"], POINTER(c_uint32), "flags"),
                      (["out"], POINTER(c_uint64), "devpos"), (["out"], POINTER(c_uint64), "qpcpos")),
            COMMETHOD([], HRESULT, "ReleaseBuffer", (["in"], c_uint32, "frames")),
            COMMETHOD([], HRESULT, "GetNextPacketSize", (["out"], POINTER(c_uint32), "frames")),
        ]

    class IAudioClient(IUnknown):
        _iid_ = GUID("{1CB9AD4C-DBFA-4c32-B178-C2F568A703B2}")
        _methods_ = [
            COMMETHOD([], HRESULT, "Initialize", (["in"], c_int, "mode"), (["in"], c_ulong, "flags"),
                      (["in"], c_int64, "duration"), (["in"], c_int64, "period"),
                      (["in"], POINTER(WAVEFORMATEX), "fmt"), (["in"], POINTER(GUID), "session")),
            COMMETHOD([], HRESULT, "GetBufferSize", (["out"], POINTER(c_uint32), "n")),
            COMMETHOD([], HRESULT, "GetStreamLatency", (["out"], POINTER(c_int64), "l")),
            COMMETHOD([], HRESULT, "GetCurrentPadding", (["out"], POINTER(c_uint32), "p")),
            COMMETHOD([], HRESULT, "IsFormatSupported", (["in"], c_int, "m"), (["in"], POINTER(WAVEFORMATEX), "f"),
                      (["out"], POINTER(POINTER(WAVEFORMATEX)), "c")),
            COMMETHOD([], HRESULT, "GetMixFormat", (["out"], POINTER(POINTER(WAVEFORMATEX)), "f")),
            COMMETHOD([], HRESULT, "GetDevicePeriod", (["out"], POINTER(c_int64), "d"), (["out"], POINTER(c_int64), "m")),
            COMMETHOD([], HRESULT, "Start"),
            COMMETHOD([], HRESULT, "Stop"),
            COMMETHOD([], HRESULT, "Reset"),
            COMMETHOD([], HRESULT, "SetEventHandle", (["in"], c_void_p, "h")),
            COMMETHOD([], HRESULT, "GetService", (["in"], POINTER(GUID), "riid"),
                      (["out"], POINTER(POINTER(IUnknown)), "ppv")),
        ]

    class IActivateAudioInterfaceAsyncOperation(IUnknown):
        _iid_ = GUID("{72A22D78-CDE4-431D-B8CC-843A71199B6D}")
        _methods_ = [COMMETHOD([], HRESULT, "GetActivateResult", (["out"], POINTER(ctypes.c_long), "hr"),
                               (["out"], POINTER(POINTER(IUnknown)), "iface"))]

    class IActivateAudioInterfaceCompletionHandler(IUnknown):
        _iid_ = GUID("{41D949AB-9862-444A-80F6-C261334DA5EB}")
        _methods_ = [COMMETHOD([], HRESULT, "ActivateCompleted",
                               (["in"], POINTER(IActivateAudioInterfaceAsyncOperation), "op"))]

    class IAgileObject(IUnknown):   # Windows calls the handler from its own thread
        _iid_ = GUID("{94ea2b94-e9cc-49e0-c0ff-ee64ca8f5b90}")
        _methods_ = []

    class Done(COMObject):
        _com_interfaces_ = [IActivateAudioInterfaceCompletionHandler, IAgileObject]

        def __init__(self):
            super().__init__()
            self.event = threading.Event()
            self.client = None
            self.error = None

        def ActivateCompleted(self, op):
            try:
                hr, unk = op.GetActivateResult()
                if hr < 0:
                    self.error = f"activation failed (0x{hr & 0xFFFFFFFF:08X})"
                else:
                    self.client = unk.QueryInterface(IAudioClient)
            except Exception as e:  # noqa: BLE001
                self.error = str(e)
            finally:
                self.event.set()

    class BLOB(Structure):
        _fields_ = [("cbSize", c_ulong), ("pBlobData", c_void_p)]

    class PROPVARIANT(Structure):
        _fields_ = [("vt", c_ushort), ("r1", c_ushort), ("r2", c_ushort), ("r3", c_ushort), ("blob", BLOB)]

    class PARAMS(Structure):   # AUDIOCLIENT_ACTIVATION_PARAMS + PROCESS_LOOPBACK_PARAMS
        _fields_ = [("ActivationType", c_int), ("TargetProcessId", c_ulong), ("ProcessLoopbackMode", c_int)]

    return dict(comtypes=comtypes, WAVEFORMATEX=WAVEFORMATEX, IAudioClient=IAudioClient,
                IAudioCaptureClient=IAudioCaptureClient, Op=IActivateAudioInterfaceAsyncOperation,
                Handler=IActivateAudioInterfaceCompletionHandler, Done=Done, PROPVARIANT=PROPVARIANT,
                PARAMS=PARAMS)


class PearCapture:
    """Reads Pear's sound as 16-bit stereo 48 kHz PCM. read() returns bytes
    (silence while Pear is quiet, so the TV's stream never stalls)."""

    LOOPBACK, EVENTCALLBACK, AUTOCONVERT, SRC_QUALITY = 0x00020000, 0x00040000, 0x80000000, 0x08000000

    def __init__(self, pid: int):
        c = _com()
        self.c = c
        try:
            c["comtypes"].CoInitializeEx(c["comtypes"].COINIT_MULTITHREADED)
        except OSError:
            pass
        if not pid:
            raise RuntimeError("Pear Desktop isn't running")
        params = c["PARAMS"](1, pid, 0)            # process loopback, include Pear's child processes
        pv = c["PROPVARIANT"]()
        pv.vt = 65                                 # VT_BLOB
        pv.blob.cbSize = ctypes.sizeof(params)
        pv.blob.pBlobData = ctypes.cast(ctypes.pointer(params), ctypes.c_void_p)
        done = c["Done"]()
        handler = done.QueryInterface(c["Handler"])
        op = ctypes.POINTER(c["Op"])()
        act = ctypes.windll.mmdevapi.ActivateAudioInterfaceAsync
        act.argtypes = [ctypes.c_wchar_p, ctypes.POINTER(c["comtypes"].GUID), ctypes.POINTER(c["PROPVARIANT"]),
                        ctypes.POINTER(c["Handler"]), ctypes.POINTER(ctypes.POINTER(c["Op"]))]
        act.restype = ctypes.HRESULT
        act("VAD\\Process_Loopback", ctypes.byref(c["IAudioClient"]._iid_), ctypes.byref(pv), handler, ctypes.byref(op))
        if not done.event.wait(5) or not done.client:
            raise RuntimeError(done.error or "Windows didn't answer the capture request")
        self.client = done.client
        fmt = c["WAVEFORMATEX"](1, CHANNELS, RATE, RATE * FRAME, FRAME, BYTES * 8, 0)
        k32 = ctypes.windll.kernel32
        k32.CreateEventW.restype = ctypes.c_void_p
        self.event = k32.CreateEventW(None, False, False, None)
        self.client.Initialize(0, self.LOOPBACK | self.EVENTCALLBACK | self.AUTOCONVERT | self.SRC_QUALITY,
                               2_000_000, 0, ctypes.byref(fmt), None)
        self.client.SetEventHandle(self.event)
        self.cap = self.client.GetService(ctypes.byref(c["IAudioCaptureClient"]._iid_)).QueryInterface(
            c["IAudioCaptureClient"])
        self.client.Start()
        self.t0, self.frames = time.monotonic(), 0
        self._keep = (params, pv, done, handler, op)   # alive until the end

    def read(self) -> bytes:
        k32 = ctypes.windll.kernel32
        k32.WaitForSingleObject(ctypes.c_void_p(self.event), 100)
        out = bytearray()
        n = self.cap.GetNextPacketSize()
        while n:
            data, frames, flags, _, _ = self.cap.GetBuffer()
            out += bytes(frames * FRAME) if flags & 0x2 else ctypes.string_at(data, frames * FRAME)
            self.cap.ReleaseBuffer(frames)
            n = self.cap.GetNextPacketSize()
        self.frames += len(out) // FRAME
        # Windows sends nothing while Pear is silent: fill the gap with silence
        behind = int((time.monotonic() - self.t0) * RATE) - self.frames
        if behind > RATE // 10:
            pad = behind - RATE // 20
            out += bytes(pad * FRAME)
            self.frames += pad
        return bytes(out)

    def close(self):
        try:
            self.client.Stop()
        except Exception:  # noqa: BLE001
            pass
        try:
            ctypes.windll.kernel32.CloseHandle(ctypes.c_void_p(self.event))
        except Exception:  # noqa: BLE001
            pass


class AudioHub:
    """One capture, shared by every deck that listens. Starts with the first
    listener and stops a few seconds after the last one leaves."""

    def __init__(self, capture_factory=None, linger: float = 5.0):
        self._factory = capture_factory or (lambda: PearCapture(pear_pid() or 0))
        self._listeners: set[queue.Queue] = set()
        self._lock = threading.Lock()
        self._thread = None
        self.linger = linger
        self.error = ""

    def listeners(self) -> int:
        with self._lock:
            return len(self._listeners)

    def subscribe(self) -> queue.Queue:
        q: queue.Queue = queue.Queue(maxsize=40)      # 2 s; a slow TV loses old pieces, not the PC
        with self._lock:
            self._listeners.add(q)
            if self._thread is None or not self._thread.is_alive():
                self._thread = threading.Thread(target=self._run, name="tv-audio", daemon=True)
                self._thread.start()
        return q

    def unsubscribe(self, q):
        with self._lock:
            self._listeners.discard(q)

    def _send(self, piece: bytes):
        with self._lock:
            targets = list(self._listeners)
        for q in targets:
            try:
                q.put_nowait(piece)
            except queue.Full:
                try:
                    q.get_nowait()
                    q.put_nowait(piece)
                except (queue.Empty, queue.Full):
                    pass

    def _quit_if_alone(self) -> bool:
        """Stop only if nobody is listening (checked under the lock, so a deck
        that connects right now still gets a running capture)."""
        with self._lock:
            if self._listeners:
                return False
            self._thread = None
            return True

    def _run(self):
        idle_since = None
        while True:
            if self._quit_if_alone():
                return
            cap = None
            try:
                cap = self._factory()
                self.error = ""
                log.info("TV audio: capturing Pear's sound")
                buf = bytearray()
                while True:
                    if self.listeners():
                        idle_since = None
                    else:
                        idle_since = idle_since or time.monotonic()
                        if time.monotonic() - idle_since > self.linger and self._quit_if_alone():
                            return
                    buf += cap.read()
                    while len(buf) >= CHUNK:
                        self._send(bytes(buf[:CHUNK]))
                        del buf[:CHUNK]
            except Exception as e:  # noqa: BLE001  (Pear closed, restarted…)
                self.error = str(e)[:200]
                log.warning("TV audio capture stopped: %s", e)
                time.sleep(2)
            finally:
                if cap:
                    cap.close()
                    log.info("TV audio: capture stopped")
