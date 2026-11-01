"""Append-only JSON-lines event log for offline review.

Logs describe what was seen in a home and when, so they are private:
`logs/` is excluded from Git.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Optional, TextIO


class JsonlEventLog:
    def __init__(self, path: Path) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._file: Optional[TextIO] = self.path.open("a", encoding="utf-8")

    def write(self, record: dict[str, Any]) -> None:
        if self._file is None:
            raise ValueError("event log is closed")
        self._file.write(json.dumps(record, sort_keys=True) + "\n")
        self._file.flush()

    def close(self) -> None:
        if self._file is not None:
            self._file.close()
            self._file = None

    def __enter__(self) -> "JsonlEventLog":
        return self

    def __exit__(self, *exc_info: object) -> None:
        self.close()
