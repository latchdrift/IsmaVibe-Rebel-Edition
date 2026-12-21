import argparse
import logging
from pathlib import Path

from .server import load_config, run


def main():
    p = argparse.ArgumentParser(prog="vibedeck", description="VibeDeck Rebel Edition for YM")
    p.add_argument("--config", default=str(Path(__file__).resolve().parent.parent / "config.json"))
    p.add_argument("--demo", action="store_true", help="fake speakers and music, no setup needed")
    p.add_argument("--port", type=int)
    p.add_argument("--host")
    p.add_argument("--debug", action="store_true")
    a = p.parse_args()
    logging.basicConfig(level=logging.DEBUG if a.debug else logging.INFO,
                        format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    cfg = load_config(Path(a.config))
    if a.port:
        cfg["port"] = a.port
    if a.host:
        cfg["host"] = a.host
    run(cfg, demo=a.demo, cfg_path=Path(a.config))


if __name__ == "__main__":
    main()
