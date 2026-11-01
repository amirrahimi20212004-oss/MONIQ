"""Camera recording with per-frame capture timestamps. No inference runs.

Outputs (all under recordings/, which Git ignores):

  <name>.<mp4|avi>            the video, frames in capture order
  <name>.timestamps.csv       one row per captured frame
  <name>.meta.json            scene, camera, codec, counts and gap statistics

Every captured frame gets a CSV row. Frames the writer could not keep up with
are marked `video_frame = -1` (dropped by the recorder), so recorder drops,
camera gaps and scene events (markers) stay distinguishable.
"""

from __future__ import annotations

import csv
import json
import queue
import statistics
import threading
import time
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Optional

CSV_FIELDS = (
    "capture_index",
    "video_frame",
    "capture_monotonic",
    "capture_wall",
    "read_ms",
    "gap_s",
    "camera_frames_skipped_est",
    "marker",
)
CODECS = {"avc1": ".mp4", "mp4v": ".mp4", "mjpg": ".avi"}
_STOP = object()


@dataclass
class RecordingResult:
    video_path: Path
    timestamps_path: Path
    meta_path: Path
    frames_captured: int = 0
    frames_written: int = 0
    recorder_dropped: int = 0
    read_failures: int = 0
    duration_s: float = 0.0
    markers: list = field(default_factory=list)
    stopped_by: str = "duration"


def sidecar_paths(video_path: Path) -> tuple[Path, Path]:
    stem = video_path.with_suffix("")
    return (
        stem.parent / f"{stem.name}.timestamps.csv",
        stem.parent / f"{stem.name}.meta.json",
    )


def read_timestamps(video_path: Path) -> list[float]:
    """Capture timestamps of the frames actually in the video, in order."""
    timestamps_path, _ = sidecar_paths(video_path)
    with timestamps_path.open(newline="", encoding="utf-8") as handle:
        rows = [r for r in csv.DictReader(handle) if int(r["video_frame"]) >= 0]
    rows.sort(key=lambda r: int(r["video_frame"]))
    return [float(r["capture_monotonic"]) for r in rows]


def _gap_stats(gaps: list[float]) -> dict[str, Optional[float]]:
    if not gaps:
        return {"median_s": None, "p95_s": None, "max_s": None}
    ordered = sorted(gaps)
    return {
        "median_s": round(statistics.median(ordered), 5),
        "p95_s": round(ordered[min(len(ordered) - 1, round(0.95 * (len(ordered) - 1)))], 5),
        "max_s": round(ordered[-1], 5),
    }


def record_session(
    camera: Any,
    video_path: Path,
    *,
    duration_s: float,
    codec: str,
    reported_fps: Optional[float],
    writer_factory: Callable[..., Any],
    fourcc: Callable[..., int],
    metadata: Optional[dict] = None,
    preview: Optional[Callable[[Any, float], Optional[str]]] = None,
    clock: Callable[[], float] = time.monotonic,
    wall_clock: Callable[[], float] = time.time,
    max_queue: int = 64,
    max_consecutive_failures: int = 30,
) -> RecordingResult:
    """Record until `duration_s` elapses, preview returns 'q', or the camera fails."""
    if codec not in CODECS:
        raise ValueError(f"unknown codec {codec!r}; choose from {sorted(CODECS)}")
    if video_path.suffix != CODECS[codec]:
        raise ValueError(f"{codec} needs a {CODECS[codec]} file")
    timestamps_path, meta_path = sidecar_paths(video_path)
    for path in (video_path, timestamps_path, meta_path):
        if path.exists():
            raise FileExistsError(f"refusing to overwrite {path}")
    video_path.parent.mkdir(parents=True, exist_ok=True)

    result = RecordingResult(video_path, timestamps_path, meta_path)
    plausible = reported_fps is not None and 1.0 <= reported_fps <= 240.0
    nominal_fps = reported_fps if plausible else 30.0
    period = 1.0 / nominal_fps

    # First frame fixes the video size.
    first = None
    failures = 0
    while first is None:
        read_start = clock()
        ok, frame = camera.read()
        if ok and frame is not None and getattr(frame, "size", 0):
            first = (frame, read_start, clock())
        else:
            failures += 1
            result.read_failures += 1
            if failures >= max_consecutive_failures:
                raise RuntimeError("camera produced no usable frames")
    height, width = first[0].shape[:2]

    writer_code = "MJPG" if codec == "mjpg" else codec
    writer = writer_factory(str(video_path), fourcc(*writer_code), nominal_fps, (width, height))
    if not writer.isOpened():
        raise RuntimeError(f"cannot open video writer for codec {codec}")

    frames: "queue.Queue[Any]" = queue.Queue(maxsize=max_queue)
    write_errors: list[str] = []

    def write_loop() -> None:
        while True:
            item = frames.get()
            if item is _STOP:
                return
            try:
                writer.write(item)
            except Exception as error:  # pragma: no cover - codec failure
                write_errors.append(str(error))

    worker = threading.Thread(target=write_loop, name="second-sight-recorder", daemon=True)
    worker.start()

    gaps: list[float] = []
    skipped_total = 0
    started = first[2]
    previous: Optional[float] = None
    pending = first

    with timestamps_path.open("w", newline="", encoding="utf-8") as handle:
        rows = csv.DictWriter(handle, fieldnames=CSV_FIELDS)
        rows.writeheader()
        failures = 0
        try:
            while True:
                if pending is None:
                    read_start = clock()
                    ok, frame = camera.read()
                    captured = clock()
                    if not ok or frame is None or not getattr(frame, "size", 0):
                        result.read_failures += 1
                        failures += 1
                        if failures >= max_consecutive_failures:
                            result.stopped_by = "camera_failure"
                            break
                        if captured - started >= duration_s:
                            break
                        continue
                    failures = 0
                else:
                    frame, read_start, captured = pending
                    pending = None

                gap = None if previous is None else captured - previous
                skipped = None if gap is None else max(0, round(gap / period) - 1)
                if gap is not None:
                    gaps.append(gap)
                    skipped_total += skipped
                previous = captured

                if frame.shape[:2] != (height, width):
                    video_frame = -1  # size changed mid-recording; cannot be written
                    result.recorder_dropped += 1
                else:
                    try:
                        frames.put_nowait(frame)
                        video_frame = result.frames_written
                        result.frames_written += 1
                    except queue.Full:
                        video_frame = -1
                        result.recorder_dropped += 1

                marker = ""
                if preview is not None:
                    key = preview(frame, captured - started)
                    if key == "q":
                        result.stopped_by = "user"
                    elif key:
                        marker = key
                        result.markers.append(
                            {"capture_index": result.frames_captured, "marker": key,
                             "t": round(captured - started, 4)}
                        )

                rows.writerow(
                    {
                        "capture_index": result.frames_captured,
                        "video_frame": video_frame,
                        "capture_monotonic": f"{captured:.6f}",
                        "capture_wall": f"{wall_clock():.6f}",
                        "read_ms": f"{(captured - read_start) * 1000:.3f}",
                        "gap_s": "" if gap is None else f"{gap:.6f}",
                        "camera_frames_skipped_est": "" if skipped is None else skipped,
                        "marker": marker,
                    }
                )
                result.frames_captured += 1
                if result.stopped_by == "user" or captured - started >= duration_s:
                    break
        except KeyboardInterrupt:
            result.stopped_by = "keyboard_interrupt"
        finally:
            frames.put(_STOP)
            worker.join()
            writer.release()

    result.duration_s = (previous or started) - started
    measured = (
        (result.frames_captured - 1) / result.duration_s if result.duration_s > 0 else None
    )
    meta = {
        **(metadata or {}),
        "video_file": video_path.name,
        "codec": codec,
        "frame_size": [width, height],
        "camera_reported_fps": reported_fps,
        "nominal_fps_used": nominal_fps,
        "frames_captured": result.frames_captured,
        "frames_written": result.frames_written,
        "recorder_dropped": result.recorder_dropped,
        "read_failures": result.read_failures,
        "duration_s": round(result.duration_s, 4),
        "measured_capture_fps": None if measured is None else round(measured, 3),
        "gap_stats": _gap_stats(gaps),
        "camera_frames_skipped_est_total": skipped_total,
        "markers": result.markers,
        "stopped_by": result.stopped_by,
        "write_errors": write_errors,
        "finished_wall": datetime.now().isoformat(timespec="seconds"),
    }
    meta_path.write_text(json.dumps(meta, indent=2, sort_keys=True), encoding="utf-8")
    return result


def result_dict(result: RecordingResult) -> dict:
    data = asdict(result)
    for key in ("video_path", "timestamps_path", "meta_path"):
        data[key] = str(data[key])
    return data
