"""Android entry point: runs the IsmaVibe server inside the app.

Called from VibeDeckService (Kotlin) on a background thread:
    serve(files_dir)  -> blocks until stop() is called
"""

import json
import logging
import threading
from pathlib import Path

from vibedeck.server import build, load_config

PORT = 5000
_srv = None
_lock = threading.Lock()


def serve(files_dir: str) -> None:
    global _srv
    logging.basicConfig(level=logging.INFO,
                        format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    cfg_path = Path(files_dir) / "config.json"
    if not cfg_path.exists():
        cfg_path.write_text(json.dumps({"player": "android"}, indent=2), encoding="utf-8")
    cfg = load_config(cfg_path)
    cfg["port"] = PORT
    # reachable from other devices on the Wi-Fi too (e.g. a phone as remote)
    cfg["host"] = "0.0.0.0"
    with _lock:
        if _srv is not None:
            return
        _engine, _srv = build(cfg, cfg_path=cfg_path)
    _srv.serve_forever()


def stop() -> None:
    global _srv
    with _lock:
        srv, _srv = _srv, None
    if srv is not None:
        srv.shutdown()
        srv.server_close()
