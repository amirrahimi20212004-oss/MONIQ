"""Small shared helpers: hashing, time, atomic files, errors."""

from __future__ import annotations

import json
import os
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable, Optional

from second_sight_lab.errors import SplitViolation
from second_sight_lab.manifest import sha256_file, sha256_json  # reused, not re-implemented

__all__ = [
    "Clock", "EngineError", "GovernanceError", "ProtectedDataViolation", "atomic_write_json",
    "atomic_write_text", "canonical_json", "parse_utc", "sha256_bytes", "sha256_file", "sha256_json",
]


class EngineError(Exception):
    """A precondition of the learning engine failed; nothing was written."""


class GovernanceError(EngineError):
    """The action needs a human approval or would break a governance rule."""


class ProtectedDataViolation(SplitViolation):
    """The input belongs to protected research data (sealed, pilot or evaluation sets)."""


def canonical_json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), default=str)


def sha256_bytes(data: bytes) -> str:
    import hashlib
    return hashlib.sha256(data).hexdigest()


def parse_utc(text: str) -> datetime:
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


class Clock:
    """Injectable UTC clock. Tests pass a fixed start and advance it explicitly."""

    def __init__(self, start: Optional[datetime] = None) -> None:
        self._fixed = start
        self._now_fn: Callable[[], datetime] = lambda: datetime.now(timezone.utc)

    def now(self) -> datetime:
        return self._fixed if self._fixed is not None else self._now_fn()

    def iso(self) -> str:
        return self.now().isoformat().replace("+00:00", "Z")

    def advance(self, seconds: float) -> None:
        if self._fixed is None:
            raise EngineError("only a fixed test clock can be advanced")
        self._fixed = self._fixed + timedelta(seconds=seconds)


def atomic_write_text(path: Path, text: str) -> Path:
    """Write via a temporary file and rename, so a crash never leaves a partial file."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise
    return path


def atomic_write_json(path: Path, value: Any) -> Path:
    return atomic_write_text(path, json.dumps(value, indent=2, sort_keys=True, default=str))
