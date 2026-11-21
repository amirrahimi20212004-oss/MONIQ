"""Load-time and run-time guards for real models (pattern from the X4 lab).

- `verify_weights`: size and SHA-256 must equal the pinned values before load.
- `no_network`: refuses IP connections and DNS lookups inside the block.
- `GUARD_ENV`: Ultralytics offline, no auto-install, Hugging Face offline.
The engine never downloads weights; the owner supplies files with pinned digests.
"""

from __future__ import annotations

import contextlib
import os
import socket
from pathlib import Path
from typing import Iterator

from ..util import EngineError, GovernanceError, sha256_file

GUARD_ENV = {"YOLO_OFFLINE": "1", "YOLO_AUTOINSTALL": "False", "HF_HUB_OFFLINE": "1", "YOLO_VERBOSE": "False"}


class NetworkBlocked(RuntimeError):
    pass


def verify_weights(path: Path, spec: dict) -> str:
    if not spec or not spec.get("sha256") or not spec.get("bytes"):
        raise GovernanceError(f"{spec.get('name') if spec else path}: no pinned size and SHA-256; pin them from "
                              "official release information before any load")
    path = Path(path)
    if not path.is_file() or path.stat().st_size != spec["bytes"]:
        raise EngineError(f"{spec['name']}: missing or wrong size at {path}")
    digest = sha256_file(path)
    if digest != spec["sha256"]:
        raise EngineError(f"{spec['name']}: SHA-256 {digest} differs from the pinned {spec['sha256']}")
    return digest


@contextlib.contextmanager
def no_network() -> Iterator[None]:
    """Refuse every IP connection and DNS lookup in this process (Unix sockets stay allowed)."""
    saved = (socket.socket.connect, socket.socket.connect_ex, socket.create_connection, socket.getaddrinfo)

    def refuse_connect(self, address, *a, **k):
        if self.family in (socket.AF_INET, socket.AF_INET6):
            raise NetworkBlocked(f"network access attempted: {address!r}")
        return saved[0](self, address, *a, **k)

    def refuse_connect_ex(self, address, *a, **k):
        if self.family in (socket.AF_INET, socket.AF_INET6):
            raise NetworkBlocked(f"network access attempted: {address!r}")
        return saved[1](self, address, *a, **k)

    def refuse(*a, **k):
        raise NetworkBlocked(f"network access attempted: {a[:2]!r}")

    socket.socket.connect, socket.socket.connect_ex = refuse_connect, refuse_connect_ex
    socket.create_connection, socket.getaddrinfo = refuse, refuse
    try:
        yield
    finally:
        socket.socket.connect, socket.socket.connect_ex, socket.create_connection, socket.getaddrinfo = saved


@contextlib.contextmanager
def guarded_environment() -> Iterator[None]:
    saved = {k: os.environ.get(k) for k in GUARD_ENV}
    os.environ.update(GUARD_ENV)
    try:
        with no_network():
            yield
    finally:
        for key, value in saved.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
