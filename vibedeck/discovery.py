"""Lets the TV app find this PC on the home network without typing an IP.

The app sends "VIBEDECK?" by UDP broadcast to port 47800; every VibeDeck
server on the network answers "VIBEDECK <port> <name>". Nothing leaves the
local network and nothing is answered to other messages.
"""

from __future__ import annotations

import logging
import socket
import threading

log = logging.getLogger("vibedeck.discovery")

PORT = 47800
ASK = b"VIBEDECK?"


def answer(msg: bytes, web_port: int, name: str) -> bytes | None:
    if msg.strip() != ASK:
        return None
    safe = "".join(c for c in name if c.isprintable())[:40] or "VibeDeck"
    return f"VIBEDECK {int(web_port)} {safe}".encode()


def start(web_port: int, name: str | None = None) -> threading.Thread | None:
    name = name or socket.gethostname()
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.bind(("0.0.0.0", PORT))
    except OSError as e:
        log.info("TV discovery off (port %d busy: %s); type the PC's address on the TV instead", PORT, e)
        return None

    def loop():
        while True:
            try:
                msg, addr = sock.recvfrom(64)
                reply = answer(msg, web_port, name)
                if reply:
                    sock.sendto(reply, addr)
            except OSError as e:
                log.debug("discovery: %s", e)

    t = threading.Thread(target=loop, name="tv-discovery", daemon=True)
    t.start()
    return t
