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
    "outside_read_ms",
)
TIMESTAMP_SEMANTICS = {
    "capture_monotonic": "application time.monotonic() taken immediately after camera.read() returns",
    "capture_wall": "application time.time() taken immediately after camera.read() returns",
    "read_ms": "time blocked inside camera.read() (waiting for the camera)",
    "outside_read_ms": "time from the previous frame's capture to this read starting (recorder work: preview, CSV, queue)",
    "sensor_exposure_timestamp": "not available: OpenCV's AVFoundation capture path does not expose it",
    "camera_frames_skipped_est": "per-row estimate from the nominal container period; a gap never proves a physical frame drop",
}
CODECS = {"avc1": ".mp4", "mp4v": ".mp4", "mjpg": ".avi"}
# Codecs that may stand in for a requested one when its encoder is unavailable
# on this platform (pip OpenCV on Linux ships FFmpeg without an H.264 encoder).
# Only same-container substitutes are listed, so the file extension stays valid.
CODEC_FALLBACKS = {"avc1": ("mp4v",)}
CODEC_PROBE_FRAMES = 10
CODEC_PROBE_SIZE = (48, 64)  # (height, width) when no calibration frame is known
CODEC_PROBE_TOLERANCE = 12.0  # max mean-brightness error of a decoded probe frame
CODEC_EQUIVALENCE_NOTE = (
    "Recordings made with different codecs are not scientifically interchangeable: "
    "compression artefacts differ, so detection equivalence must be checked before "
    "pooling or comparing results across codecs."
)
_STOP = object()


def _writer_code(codec: str) -> str:
    return "MJPG" if codec == "mjpg" else codec


def probe_codec(
    codec: str,
    *,
    writer_factory: Callable[..., Any],
    fourcc: Callable[..., int],
    reader_factory: Optional[Callable[[str], Any]],
    fps: float,
    size: tuple[int, int],
) -> dict:
    """Write a short test clip with `codec` in a temporary directory and, when a
    reader is given, decode it back and check frame count, size and order.

    Nothing is written next to the real recording. Returns a report dict whose
    "ok" says whether the codec is usable for this recording.
    """
    import tempfile

    import numpy as np

    height, width = size
    report: dict = {
        "codec": codec, "probe_size": [width, height], "writer_opened": False,
        "frames_written": 0, "decode_checked": reader_factory is not None,
        "frames_decoded": None, "size_ok": None, "order_ok": None, "ok": False, "error": None,
    }
    expected = [20.0 + 20.0 * i for i in range(CODEC_PROBE_FRAMES)]
    with tempfile.TemporaryDirectory(prefix="second-sight-codec-probe-") as tmp:
        path = str(Path(tmp) / f"probe{CODECS[codec]}")
        try:
            writer = writer_factory(path, fourcc(*_writer_code(codec)), fps, (width, height))
        except Exception as error:  # an encoder can raise instead of failing to open
            report["error"] = f"writer raised: {error}"
            return report
        try:
            if not writer.isOpened():
                report["error"] = "writer did not open"
                return report
            report["writer_opened"] = True
            for value in expected:
                writer.write(np.full((height, width, 3), int(value), dtype=np.uint8))
                report["frames_written"] += 1
        except Exception as error:
            report["error"] = f"write failed: {error}"
            return report
        finally:
            writer.release()
        if reader_factory is None:
            report["ok"] = True
            return report
        capture = reader_factory(path)
        means, shapes = [], set()
        try:
            while True:
                ok, frame = capture.read()
                if not ok or frame is None:
                    break
                shapes.add(tuple(frame.shape[:2]))
                means.append(float(frame.mean()))
        finally:
            capture.release()
    report["frames_decoded"] = len(means)
    report["size_ok"] = shapes == {(height, width)}
    report["order_ok"] = len(means) == len(expected) and all(
        abs(got - want) <= CODEC_PROBE_TOLERANCE for got, want in zip(means, expected)
    )
    report["ok"] = report["size_ok"] and report["order_ok"]
    if not report["ok"]:
        report["error"] = (
            f"decoded {len(means)}/{len(expected)} frames, sizes {sorted(shapes)}, "
            "frame order/content did not match"
        )
    return report


def select_codec(
    requested: str,
    fallbacks: tuple[str, ...] | list[str],
    *,
    writer_factory: Callable[..., Any],
    fourcc: Callable[..., int],
    reader_factory: Optional[Callable[[str], Any]],
    fps: float,
    size: tuple[int, int],
) -> tuple[str, list[dict]]:
    """First codec, in order requested + fallbacks, that passes `probe_codec`.

    Raises RuntimeError (with every attempt in the message) if none works.
    """
    attempts = []
    for codec in (requested, *fallbacks):
        if CODECS[codec] != CODECS[requested]:
            raise ValueError(f"fallback {codec} changes the container from {CODECS[requested]}")
        report = probe_codec(codec, writer_factory=writer_factory, fourcc=fourcc,
                             reader_factory=reader_factory, fps=fps, size=size)
        attempts.append(report)
        if report["ok"]:
            return codec, attempts
    details = "; ".join(f"{a['codec']}: {a['error']}" for a in attempts)
    raise RuntimeError(f"no usable video codec ({details})")


def platform_info() -> dict:
    import platform

    return {"system": platform.system(), "machine": platform.machine(),
            "platform": platform.platform(), "python": platform.python_version()}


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


# Frame-rate calibration: before recording, a short pre-roll of frames is read
# and discarded while their capture times establish the real rate. Nothing is
# buffered (60 frames of 1080p would hold ~370 MB). Some cameras report a wrong
# CAP_PROP_FPS (measured on this Mac: reports 15, delivers ~30).
CALIBRATION_FRAMES = 60
CALIBRATION_SECONDS = 3.0
MIN_CALIBRATION_GAPS = 5
# A gap longer than this many measured periods is listed in the metadata.
LONG_GAP_PERIODS = 1.5
SKIP_ESTIMATE_NOTE = (
    "camera_frames_skipped_est = round(gap / measured median period) - 1. "
    "A long gap may be skipped camera frames or a capture/processing delay; "
    "timestamps alone cannot distinguish the two."
)


def measure_frame_rate(capture_times: list[float]) -> Optional[float]:
    """Frame rate from capture times. None if unusable.

    Gaps longer than 1.5x the median (a slow first frame, a stall) are
    excluded; the rest are averaged, so per-frame jitter cancels out.
    """
    gaps = [b - a for a, b in zip(capture_times, capture_times[1:]) if b > a]
    if len(gaps) < MIN_CALIBRATION_GAPS:
        return None
    typical = statistics.median(gaps)
    kept = [g for g in gaps if g <= LONG_GAP_PERIODS * typical]
    fps = len(kept) / sum(kept)
    return fps if 1.0 <= fps <= 240.0 else None


def choose_container_fps(
    measured: Optional[float], reported: Optional[float]
) -> tuple[float, str]:
    if measured is not None:
        return round(measured, 3), "measured_capture_timestamps"
    if reported is not None and 1.0 <= reported <= 240.0:
        return float(reported), "camera_reported_fallback"
    return 30.0, "default_30_fallback"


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
    calibration_frames: int = CALIBRATION_FRAMES,
    calibration_seconds: float = CALIBRATION_SECONDS,
    codec_fallbacks: tuple[str, ...] = (),
    reader_factory: Optional[Callable[[str], Any]] = None,
) -> RecordingResult:
    """Record until `duration_s` elapses, preview returns 'q', or the camera fails.

    Before the first recorded frame the codec is probed (a short clip written in
    a temporary directory and, with `reader_factory`, decoded back). If the
    requested codec fails, `codec_fallbacks` are tried in order; each must use
    the same container. Once recording starts the codec never changes: if the
    real writer then fails to open, recording stops with an error.
    """
    if codec not in CODECS:
        raise ValueError(f"unknown codec {codec!r}; choose from {sorted(CODECS)}")
    if video_path.suffix != CODECS[codec]:
        raise ValueError(f"{codec} needs a {CODECS[codec]} file")
    for fallback in codec_fallbacks:
        if fallback not in CODECS or CODECS[fallback] != CODECS[codec]:
            raise ValueError(f"fallback {fallback!r} must be a known {CODECS[codec]} codec")
    timestamps_path, meta_path = sidecar_paths(video_path)
    for path in (video_path, timestamps_path, meta_path):
        if path.exists():
            raise FileExistsError(f"refusing to overwrite {path}")
    video_path.parent.mkdir(parents=True, exist_ok=True)

    result = RecordingResult(video_path, timestamps_path, meta_path)
    state = {"failures": 0, "started": None, "stop": False}

    def read_one():
        """One camera read -> (frame, read_start, captured, marker) or None."""
        read_start = clock()
        ok, frame = camera.read()
        captured = clock()
        captured_wall = wall_clock()
        if not ok or frame is None or not getattr(frame, "size", 0):
            result.read_failures += 1
            state["failures"] += 1
            if state["failures"] >= max_consecutive_failures:
                if state["started"] is None:
                    raise RuntimeError("camera produced no usable frames")
                result.stopped_by = "camera_failure"
                state["stop"] = True
            elif state["started"] is not None and captured - state["started"] >= duration_s:
                state["stop"] = True
            return None
        state["failures"] = 0
        if state["started"] is None:
            state["started"] = captured
        marker = ""
        if preview is not None:
            key = preview(frame, captured - state["started"])
            if key == "q":
                result.stopped_by = "user"
                state["stop"] = True
            elif key:
                marker = key
        if captured - state["started"] >= duration_s:
            state["stop"] = True
        return frame, read_start, captured, captured_wall, marker

    # Phase 1: pre-roll. Read and discard frames to measure the real rate.
    calibration_times: list[float] = []
    calibration_start: Optional[float] = None
    size = None
    failures = 0
    while len(calibration_times) < calibration_frames:
        ok, frame = camera.read()
        captured = clock()
        if not ok or frame is None or not getattr(frame, "size", 0):
            result.read_failures += 1
            failures += 1
            if failures >= max_consecutive_failures:
                if size is None:
                    raise RuntimeError("camera produced no usable frames")
                break
            continue
        failures = 0
        size = frame.shape[:2]
        calibration_times.append(captured)
        if calibration_start is None:
            calibration_start = captured
        if captured - calibration_start >= calibration_seconds:
            break
    measured_fps = measure_frame_rate(calibration_times)
    container_fps, fps_source = choose_container_fps(measured_fps, reported_fps)
    period = 1.0 / container_fps

    # Codec selection happens here, before any frame is recorded, and is final.
    selected, codec_attempts = select_codec(
        codec, codec_fallbacks, writer_factory=writer_factory, fourcc=fourcc,
        reader_factory=reader_factory, fps=container_fps,
        size=tuple(size) if size is not None else CODEC_PROBE_SIZE,
    )

    # Phase 2: record. The first recorded frame fixes the video size.
    first = None
    while first is None:
        item = read_one()
        if item is not None:
            first = item
        elif state["stop"]:
            raise RuntimeError("camera stopped after calibration; nothing recorded")
    height, width = first[0].shape[:2]

    writer = writer_factory(str(video_path), fourcc(*_writer_code(selected)), container_fps,
                            (width, height))
    if not writer.isOpened():
        # No substitution at this point: the codec was fixed before recording.
        raise RuntimeError(f"cannot open video writer for codec {selected}")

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
    capture_times: list[float] = []
    read_times: list[float] = []
    outside_times: list[Optional[float]] = []
    started = first[2]
    previous: Optional[float] = None

    with timestamps_path.open("w", newline="", encoding="utf-8") as handle:
        rows = csv.DictWriter(handle, fieldnames=CSV_FIELDS)
        rows.writeheader()

        def store(frame, read_start: float, captured: float, captured_wall: float,
                  marker: str) -> None:
            nonlocal previous
            gap = None if previous is None else captured - previous
            skipped = None if gap is None else max(0, round(gap / period) - 1)
            outside = None if previous is None else max(0.0, read_start - previous)
            if gap is not None:
                gaps.append(gap)
            capture_times.append(captured)
            read_times.append(captured - read_start)
            outside_times.append(outside)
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

            if marker:
                result.markers.append(
                    {"capture_index": result.frames_captured, "marker": marker,
                     "t": round(captured - started, 4)}
                )
            rows.writerow(
                {
                    "capture_index": result.frames_captured,
                    "video_frame": video_frame,
                    "capture_monotonic": f"{captured:.6f}",
                    "capture_wall": f"{captured_wall:.6f}",
                    "read_ms": f"{(captured - read_start) * 1000:.3f}",
                    "gap_s": "" if gap is None else f"{gap:.6f}",
                    "camera_frames_skipped_est": "" if skipped is None else skipped,
                    "marker": marker,
                    "outside_read_ms": "" if outside is None else f"{outside * 1000:.3f}",
                }
            )
            result.frames_captured += 1

        try:
            store(*first)
            while not state["stop"]:
                item = read_one()
                if item is not None:
                    store(*item)
        except KeyboardInterrupt:
            result.stopped_by = "keyboard_interrupt"
        finally:
            frames.put(_STOP)
            worker.join()
            writer.release()

    result.duration_s = (previous or started) - started
    mean_fps = (
        (result.frames_captured - 1) / result.duration_s if result.duration_s > 0 else None
    )
    median_gap = statistics.median(gaps) if gaps else None
    timing = timing_report(capture_times, read_times, outside_times)
    container_duration = result.frames_written / container_fps
    decode_check = None
    if reader_factory is not None:
        capture = reader_factory(str(video_path))
        decoded = 0
        try:
            while True:
                ok, frame = capture.read()
                if not ok or frame is None:
                    break
                decoded += 1
        finally:
            capture.release()
        decode_check = {"frames_decoded": decoded,
                        "matches_frames_written": decoded == result.frames_written}
    meta = {
        **(metadata or {}),
        "video_file": video_path.name,
        "codec": selected,
        "codec_requested": codec,
        "codec_fallback_used": selected != codec,
        "codec_fallbacks_allowed": list(codec_fallbacks),
        "codec_probe": codec_attempts,
        "codec_equivalence_note": CODEC_EQUIVALENCE_NOTE,
        "recording_platform": platform_info(),
        "post_recording_decode": decode_check,
        "frame_size": [width, height],
        "camera_reported_fps": reported_fps,
        "calibration_measured_fps": None if measured_fps is None else round(measured_fps, 3),
        "calibration_frames_discarded": len(calibration_times),
        "calibration_seconds": (
            round(calibration_times[-1] - calibration_times[0], 4)
            if len(calibration_times) > 1 else 0.0
        ),
        "container_fps": container_fps,
        "container_fps_source": fps_source,
        "container_duration_s": round(container_duration, 4),
        "container_to_capture_duration_ratio": (
            round(container_duration / (result.duration_s + period), 4)
            if result.duration_s > 0 else None
        ),
        "frames_captured": result.frames_captured,
        "frames_written": result.frames_written,
        "recorder_dropped": result.recorder_dropped,
        "read_failures": result.read_failures,
        "duration_s": round(result.duration_s, 4),
        "measured_capture_fps": None if mean_fps is None else round(mean_fps, 3),
        "measured_capture_fps_median_gap": (
            None if not median_gap else round(1.0 / median_gap, 3)
        ),
        "gap_stats": _gap_stats(gaps),
        "camera_frames_skipped_est_total": timing["gap_excess_periods_total"],
        "skip_estimate_note": SKIP_ESTIMATE_NOTE,
        "long_gaps": timing["long_gaps"],
        "fps_per_second": timing["fps_per_second"],
        "fps_variation": timing["fps_variation"],
        "delay_breakdown": timing["delay_breakdown"],
        "timestamp_semantics": TIMESTAMP_SEMANTICS,
        "container_fps_note": (
            "nominal only: the container plays every frame at container_fps, which may not "
            "match real capture timing (see container_to_capture_duration_ratio). Scientific "
            "replay must use the timestamps CSV."
        ),
        "markers": result.markers,
        "stopped_by": result.stopped_by,
        "write_errors": write_errors,
        "timestamps_authoritative": (
            "the video container is constant-rate; the timestamps CSV holds the real capture times"
        ),
        "finished_wall": datetime.now().isoformat(timespec="seconds"),
    }
    meta_path.write_text(json.dumps(meta, indent=2, sort_keys=True), encoding="utf-8")
    return result


def timing_report(
    capture_times: list[float],
    read_times: list[float],
    outside_times: list[Optional[float]],
) -> dict:
    """Timing summary computed from the recording's own timestamps.

    Long gaps are judged against the recording's median gap, not the nominal
    container rate. Each is attributed to waiting inside camera.read() or to
    recorder work outside it when one clearly dominates. A long gap is never
    evidence on its own that the camera dropped a frame.
    """
    gaps = [b - a for a, b in zip(capture_times, capture_times[1:])]
    report: dict = {
        "long_gaps": [],
        "gap_excess_periods_total": 0,
        "fps_per_second": [],
        "fps_variation": None,
        "delay_breakdown": None,
    }
    if not gaps:
        return report
    median = statistics.median(gaps)
    counts = {"camera_wait": 0, "recorder_delay": 0, "mixed": 0}
    for i, gap in enumerate(gaps, start=1):
        if median > 0:
            report["gap_excess_periods_total"] += max(0, round(gap / median) - 1)
        if median > 0 and gap > LONG_GAP_PERIODS * median:
            read, outside = read_times[i], outside_times[i] or 0.0
            cause = (
                "camera_wait" if read >= 0.5 * gap
                else "recorder_delay" if outside >= 0.5 * gap
                else "mixed"
            )
            counts[cause] += 1
            report["long_gaps"].append(
                {"capture_index": i, "gap_s": round(gap, 5), "periods": round(gap / median, 2),
                 "read_ms": round(read * 1000, 3), "outside_read_ms": round(outside * 1000, 3),
                 "attributed_to": cause}
            )
    start = capture_times[0]
    whole_seconds = int(capture_times[-1] - start)
    per_second = [0] * whole_seconds
    for t in capture_times:
        k = int(t - start)
        if k < whole_seconds:
            per_second[k] += 1
    report["fps_per_second"] = per_second
    if per_second:
        report["fps_variation"] = {
            "windows": len(per_second),
            "min": min(per_second),
            "median": statistics.median(per_second),
            "max": max(per_second),
            "stdev": round(statistics.pstdev(per_second), 3),
            "note": "frames counted in each complete 1 s window from the first recorded frame",
        }
    outside = [o for o in outside_times if o is not None]
    report["delay_breakdown"] = {
        "read_ms": _ms_stats(read_times),
        "outside_read_ms": _ms_stats(outside),
        "long_gap_attribution": counts,
    }
    return report


def _ms_stats(values: list[float]) -> Optional[dict]:
    if not values:
        return None
    ordered = sorted(values)
    return {
        "median": round(statistics.median(ordered) * 1000, 3),
        "p95": round(ordered[min(len(ordered) - 1, round(0.95 * (len(ordered) - 1)))] * 1000, 3),
        "max": round(ordered[-1] * 1000, 3),
    }


def result_dict(result: RecordingResult) -> dict:
    data = asdict(result)
    for key in ("video_path", "timestamps_path", "meta_path"):
        data[key] = str(data[key])
    return data
