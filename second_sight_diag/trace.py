"""Per-frame JSONL trace for diagnosing tracking reliability.

One `run_start` line, one `frame` line per processed frame, one `run_end`
line. Frame-level timing problems (time gaps, camera frames that were never
processed) are recorded separately from object-level visibility, so a slow
loop is never confused with an object being occluded.
"""

from __future__ import annotations

import json
import platform
import statistics
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Optional, TextIO


def _r(value: float, places: int = 4) -> float:
    return round(float(value), places)


def bbox_list(bbox) -> list[float]:
    return [_r(v, 1) for v in bbox]


class FrameClock:
    """Measures gaps between processed frames.

    `camera_frames_skipped_est` estimates how many camera frames arrived but
    were never processed, from the gap and the camera's nominal period. It is
    an estimate: AVFoundation does not expose a reliable frame counter.
    """

    def __init__(self, nominal_fps: Optional[float]) -> None:
        plausible = nominal_fps is not None and 1.0 <= nominal_fps <= 240.0
        self.nominal_period = 1.0 / nominal_fps if plausible else None
        self._previous: Optional[float] = None

    def tick(self, timestamp: float) -> dict[str, Any]:
        if self._previous is None:
            self._previous = timestamp
            return {"gap_s": None, "camera_frames_skipped_est": None}
        gap = timestamp - self._previous
        self._previous = timestamp
        skipped = None
        if self.nominal_period is not None and gap >= 0:
            skipped = max(0, round(gap / self.nominal_period) - 1)
        return {"gap_s": _r(gap), "camera_frames_skipped_est": skipped}


@dataclass
class StageTimer:
    """Collects per-stage durations (seconds) for one frame."""

    stages: dict[str, float] = field(default_factory=dict)

    def add(self, name: str, seconds: float) -> None:
        self.stages[name] = self.stages.get(name, 0.0) + seconds

    def as_ms(self) -> dict[str, float]:
        return {name: _r(seconds * 1000, 3) for name, seconds in self.stages.items()}


class StageStats:
    """Aggregates stage timings across a run for the summary."""

    def __init__(self) -> None:
        self._samples: dict[str, list[float]] = {}

    def add(self, timer: StageTimer) -> None:
        for name, seconds in timer.stages.items():
            self._samples.setdefault(name, []).append(seconds * 1000)

    def summary(self) -> dict[str, dict[str, float]]:
        out = {}
        for name, values in self._samples.items():
            ordered = sorted(values)
            out[name] = {
                "median_ms": _r(statistics.median(ordered), 3),
                "p95_ms": _r(ordered[min(len(ordered) - 1, round(0.95 * (len(ordered) - 1)))], 3),
                "max_ms": _r(ordered[-1], 3),
                "n": len(ordered),
            }
        return out


def describe_records(memory, frame_index: int, now: float) -> list[dict]:
    """Compact record states; positions of unobserved records are not current."""
    rows = []
    for record in memory.records.values():
        last = record.last_observation
        rows.append(
            {
                "track_id": record.track_id,
                "state": record.state.value,
                "label": record.label,
                "observed_now": record.observed_in_frame(frame_index),
                "last_bbox": bbox_list(last.bbox),
                "last_seen": _r(record.last_seen),
                "seconds_since_observed": _r(record.seconds_since_observed(now), 3),
                "detection_confidence": _r(last.confidence, 3),
                "tracking_confidence": _r(record.tracking_confidence, 3),
                "motion": record.motion.label.value,
                "motion_certainty": record.motion.certainty.value,
                "identity_uncertain": record.identity_uncertain,
            }
        )
    return rows


def environment_info() -> dict[str, str]:
    info = {
        "python": platform.python_version(),
        "machine": platform.machine(),
        "platform": platform.platform(),
    }
    for module in ("cv2", "numpy", "torch", "ultralytics"):
        try:
            info[module] = __import__(module).__version__
        except Exception:  # pragma: no cover - optional modules
            info[module] = "unavailable"
    return info


def config_dict(config) -> dict[str, Any]:
    return asdict(config)


class TraceWriter:
    def __init__(self, path: Path) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if self.path.exists():
            raise FileExistsError(f"trace already exists: {self.path}")
        self._file: Optional[TextIO] = self.path.open("w", encoding="utf-8")
        self.frames_written = 0

    def _write(self, record: dict[str, Any]) -> None:
        if self._file is None:
            raise ValueError("trace is closed")
        self._file.write(json.dumps(record, separators=(",", ":"), sort_keys=True) + "\n")

    def start(self, **fields: Any) -> None:
        self._write({"kind": "run_start", **fields})

    def frame(self, **fields: Any) -> None:
        self._write({"kind": "frame", **fields})
        self.frames_written += 1

    def end(self, **fields: Any) -> None:
        self._write({"kind": "run_end", "frames_traced": self.frames_written, **fields})

    def close(self) -> None:
        if self._file is not None:
            self._file.flush()
            self._file.close()
            self._file = None


def read_trace(path: Path) -> list[dict[str, Any]]:
    with Path(path).open(encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]
