#!/usr/bin/env python3
"""Second Sight V0.3: temporal object awareness in image coordinates.

Adds track lifecycles (tentative, active, lost, expired), image-plane motion
with explicit uncertainty, short-term memory, and structured events on top of
the V0.2 camera, YOLO11n + ByteTrack and audio configuration.

This is not a navigation or safety device. It does not estimate distance,
world-relative motion, collision risk or safe paths.
"""

from __future__ import annotations

import argparse
import resource
import statistics
import sys
import time
from dataclasses import replace
from datetime import datetime
from pathlib import Path
from typing import Iterable, Optional, Protocol

import cv2

from second_sight import (
    CAMERA_INDEX,
    CONFIDENCE_THRESHOLD,
    DEFAULT_MODEL_PATH,
    IMAGE_SIZE,
    MAX_DETECTIONS,
    PROJECT_DIR,
    AudioAnnouncer,
    PlannedAnnouncement,
    camera_smoke_test,
    load_model,
    open_camera,
)
from second_sight_core import (
    Event,
    EventDetector,
    RawDetection,
    SpeechPolicy,
    TemporalConfig,
    TrackMemory,
    TrackState,
)
from second_sight_core.event_log import JsonlEventLog
from second_sight_diag.probe import UltralyticsProbe
from second_sight_diag.recorder import read_timestamps, sidecar_paths
from second_sight_diag.trace import (
    FrameClock,
    StageStats,
    StageTimer,
    TraceWriter,
    bbox_list,
    config_dict,
    describe_records,
    environment_info,
)

APP_NAME = "SECOND SIGHT V0.3"
IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".bmp"}


# ------------------------------------------------------------------ detections
def extract_raw_detections(
    results: Iterable[object], fallback_names: object
) -> list[RawDetection]:
    """Translate Ultralytics results defensively; malformed boxes are skipped."""
    detections: list[RawDetection] = []
    for result in results or []:
        names = getattr(result, "names", None) or fallback_names or {}
        boxes = getattr(result, "boxes", None)
        if boxes is None:
            continue
        for box in boxes:
            try:
                label = str(names[int(box.cls[0])])
                confidence = float(box.conf[0])
                x1, y1, x2, y2 = (float(v) for v in box.xyxy[0])
                box_id = getattr(box, "id", None)
                tracker_id = int(box_id[0]) if box_id is not None else None
            except (IndexError, KeyError, TypeError, ValueError):
                continue
            detections.append(
                RawDetection(label, confidence, (x1, y1, x2, y2), tracker_id)
            )
    return detections


# --------------------------------------------------------------- frame sources
class FrameSource(Protocol):
    def read(self) -> tuple[bool, object, float]: ...
    def release(self) -> None: ...
    @property
    def finite(self) -> bool: ...


class CameraSource:
    finite = False
    source_frame = None
    timestamp_source = "monotonic_after_read"

    def __init__(self, camera: object) -> None:
        self._camera = camera
        try:
            fps = float(camera.get(cv2.CAP_PROP_FPS))
        except Exception:
            fps = 0.0
        self.nominal_fps = fps if fps > 0 else None

    def read(self) -> tuple[bool, object, float]:
        ok, frame = self._camera.read()
        return ok, frame, time.monotonic()

    def release(self) -> None:
        self._camera.release()


class VideoSource:
    """Replays a recorded clip using its own timestamps (deterministic).

    Recordings from tools/record_session.py carry a timestamps sidecar with
    the real capture times; those are used when present. Other clips use the
    container timestamps as before.
    """

    finite = True

    def __init__(self, path: Path) -> None:
        self._capture = cv2.VideoCapture(str(path))
        if not self._capture.isOpened():
            raise OSError(f"Cannot open video: {path}")
        fps = self._capture.get(cv2.CAP_PROP_FPS)
        self._fps = fps if fps and fps > 0 else 30.0
        self.nominal_fps = self._fps
        self._count = 0
        self.source_frame: Optional[int] = None
        timestamps_path, _ = sidecar_paths(Path(path))
        self._timestamps = (
            read_timestamps(Path(path)) if timestamps_path.exists() else None
        )
        self.timestamp_source = "sidecar" if self._timestamps else "container"

    def read(self) -> tuple[bool, object, float]:
        ok, frame = self._capture.read()
        index = self._count
        if not ok:
            timestamp = 0.0  # end of video: no frame, so no timestamp claim
        elif self._timestamps:
            if index < len(self._timestamps):
                timestamp = self._timestamps[index] - self._timestamps[0]
            else:  # more video frames than sidecar rows: extrapolate, flagged
                self.timestamp_source = "sidecar_exhausted"
                last = len(self._timestamps) - 1
                timestamp = (
                    self._timestamps[last] - self._timestamps[0]
                    + (index - last) / self._fps
                )
        else:
            position = self._capture.get(cv2.CAP_PROP_POS_MSEC) / 1000.0
            timestamp = position if position > 0 else self._count / self._fps
        self.source_frame = index
        self._count += 1
        return ok, frame, timestamp

    def release(self) -> None:
        self._capture.release()


class ImageSource:
    """Repeats one still image at a synthetic frame rate (a static scene)."""

    finite = True
    timestamp_source = "synthetic"

    def __init__(self, path: Path, frames: int, fps: float = 10.0) -> None:
        self._image = cv2.imread(str(path))
        if self._image is None:
            raise OSError(f"Cannot read image: {path}")
        self._frames = frames
        self._fps = fps
        self.nominal_fps = fps
        self._count = 0
        self.source_frame: Optional[int] = None

    def read(self) -> tuple[bool, object, float]:
        self.source_frame = self._count
        if self._count >= self._frames:
            return False, None, 0.0
        timestamp = self._count / self._fps
        self._count += 1
        return True, self._image.copy(), timestamp

    def release(self) -> None:
        pass


# --------------------------------------------------------------------- pipeline
class Pipeline:
    """Memory -> events -> (log, speech). No camera or model access."""

    def __init__(
        self,
        config: TemporalConfig,
        *,
        announcer: Optional[AudioAnnouncer] = None,
        event_log: Optional[JsonlEventLog] = None,
        print_events: bool = True,
    ) -> None:
        self.memory = TrackMemory(config)
        self.detector = EventDetector(config)
        self.policy = SpeechPolicy()
        self.announcer = announcer
        self.event_log = event_log
        self.print_events = print_events
        self.core_latencies: list[float] = []
        self.event_counts: dict[str, int] = {}
        self.spoken: list[str] = []
        self.last_speech: list[str] = []

    def process(
        self,
        detections: list[RawDetection],
        now: float,
        frame_index: int,
        width: int,
        height: int,
    ) -> list[Event]:
        started = time.perf_counter()
        result = self.memory.update(detections, now, frame_index, width, height)
        events = self.detector.process(self.memory, result)
        requests = [self.policy.consider(event) for event in events]
        self.core_latencies.append(time.perf_counter() - started)
        self.last_speech = []

        for event, request in zip(events, requests):
            self.event_counts[event.type.value] = (
                self.event_counts.get(event.type.value, 0) + 1
            )
            if self.event_log is not None:
                self.event_log.write(event.to_dict())
            if self.print_events:
                print(_format_event(event))
            if request is None:
                continue
            self.spoken.append(request.message)
            self.last_speech.append(request.message)
            if self.announcer is not None:
                self.announcer.offer(
                    PlannedAnnouncement(
                        track_key=("v03", request.track_id),
                        kind=request.kind,
                        signature=request.signature,
                        message=request.message,
                        position=request.region,
                        priority=request.priority,
                    )
                )
        return events


def _format_event(event: Event) -> str:
    parts = [f"[{event.timestamp:8.2f}s] {event.type.value}"]
    if event.track_id:
        parts.append(f"{event.label or '?'} ({event.track_id})")
    if event.region:
        parts.append(f"region={event.region}")
    if event.certainty not in ("observed", "n/a"):
        parts.append(f"certainty={event.certainty}")
    for key in ("direction", "reason", "unobserved_seconds"):
        if key in event.details:
            parts.append(f"{key}={event.details[key]}")
    return "EVENT " + " ".join(parts)


# ---------------------------------------------------------------------- overlay
_STATE_COLOURS = {
    TrackState.TENTATIVE: (0, 220, 255),
    TrackState.ACTIVE: (80, 220, 80),
    TrackState.LOST: (150, 150, 150),
}


def draw_overlay(frame, memory: TrackMemory, now: float):
    """Draw tracks with their state; LOST boxes are labelled as old positions."""
    out = frame.copy()
    for record in memory.records.values():
        if record.state is TrackState.EXPIRED:
            continue
        last = record.last_observation
        x1, y1, x2, y2 = (int(v) for v in last.bbox)
        colour = _STATE_COLOURS[record.state]
        if record.state is TrackState.LOST:
            text = (
                f"{record.label} {record.track_id} LOST - last seen "
                f"{record.seconds_since_observed(now):.1f}s ago"
            )
        else:
            text = (
                f"{record.label} {record.track_id} {record.state.value} "
                f"{record.motion.label.value} ({record.motion.certainty.value})"
            )
            if record.identity_uncertain:
                text += " id?"
        cv2.rectangle(out, (x1, y1), (x2, y2), colour, 1 if record.state is TrackState.LOST else 2)
        cv2.putText(out, text, (x1, max(14, y1 - 6)), cv2.FONT_HERSHEY_SIMPLEX, 0.45, colour, 1, cv2.LINE_AA)

    header = [
        "Image motion only - not distance, collision or navigation advice",
        f"camera motion evidence: {memory.camera_status.value}",
    ]
    cv2.rectangle(out, (6, 6), (560, 12 + 20 * len(header)), (0, 0, 0), -1)
    for row, line in enumerate(header):
        cv2.putText(out, line, (10, 22 + 20 * row), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1, cv2.LINE_AA)
    return out


# -------------------------------------------------------------------------- run
def _percentile(values: list[float], fraction: float) -> float:
    ordered = sorted(values)
    index = min(len(ordered) - 1, max(0, round(fraction * (len(ordered) - 1))))
    return ordered[index]


def _latency_line(name: str, seconds: list[float]) -> str:
    if not seconds:
        return f"{name}: no samples"
    ms = [s * 1000 for s in seconds]
    return (
        f"{name}: median {statistics.median(ms):.2f} ms, p95 {_percentile(ms, 0.95):.2f} ms, "
        f"p99 {_percentile(ms, 0.99):.2f} ms, max {max(ms):.2f} ms (n={len(ms)})"
    )


def print_summary(
    pipeline: Pipeline, inference: list[float], frames: int, wall_seconds: float
) -> None:
    print("--- run summary ---")
    print(f"frames processed: {frames}")
    if wall_seconds > 0 and frames:
        print(f"effective loop rate: {frames / wall_seconds:.2f} fps (wall clock)")
    print(_latency_line("YOLO track() latency", inference))
    print(_latency_line("temporal core latency", pipeline.core_latencies))
    # macOS reports ru_maxrss in bytes.
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    divisor = 1 if sys.platform == "darwin" else 1024
    print(f"peak resident memory: {peak / divisor / 1_048_576:.0f} MB")
    print(f"events: {dict(sorted(pipeline.event_counts.items()))}")
    print(f"speech requests: {len(pipeline.spoken)}")


def _peak_rss_mb() -> float:
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return peak / (1 if sys.platform == "darwin" else 1024) / 1_048_576


class RunTracer:
    """Opt-in per-frame diagnostics (--trace). Observes only."""

    def __init__(
        self,
        path: Path,
        args: argparse.Namespace,
        config: TemporalConfig,
        source: FrameSource,
        model: object,
    ) -> None:
        self.writer = TraceWriter(path)
        self.probe: Optional[UltralyticsProbe] = None
        probe_note = "model has no callback API (test double)"
        if hasattr(model, "add_callback"):
            try:
                self.probe = UltralyticsProbe()
                self.probe.attach(model)
                probe_note = "attached before first track() call"
            except RuntimeError as error:
                self.probe = None
                probe_note = str(error)
        self.clock = FrameClock(getattr(source, "nominal_fps", None))
        self.stats = StageStats()
        self._previous_write_ms: Optional[float] = None
        self.writer.start(
            started_wall=datetime.now().isoformat(timespec="seconds"),
            argv=sys.argv,
            args={k: str(v) for k, v in vars(args).items()},
            temporal_config=config_dict(config),
            tracker="bytetrack.yaml",
            detector_conf_before_tracker=args.confidence,
            source=type(source).__name__,
            source_nominal_fps=getattr(source, "nominal_fps", None),
            camera_frames_skipped_est_basis=(
                "source nominal fps; for a live camera this is CAP_PROP_FPS, which can be "
                "wrong (this Mac's camera reports 15 but delivers ~30), so treat the "
                "estimate as unreliable for live runs"
            ),
            timestamp_source=getattr(source, "timestamp_source", "unknown"),
            probe=probe_note,
            environment=environment_info(),
        )

    def frame(
        self,
        *,
        frame_index: int,
        now: float,
        frame_size: tuple[int, int],
        timer: StageTimer,
        consumed: list[RawDetection],
        events: list[Event],
        pipeline: Pipeline,
        source: FrameSource,
    ) -> None:
        self.stats.add(timer)
        observed = (
            self.probe.take()
            if self.probe is not None
            else {"available": False, "detector": [], "tracker_ran": False,
                  "tracker_outputs": [], "tracker_state": None}
        )
        write_start = time.perf_counter()
        self.writer.frame(
            frame_index=frame_index,
            timestamp=round(now, 6),
            source_frame=getattr(source, "source_frame", None),
            timestamp_source=getattr(source, "timestamp_source", "unknown"),
            frame_size=list(frame_size),
            **self.clock.tick(now),
            timing_ms=timer.as_ms(),
            previous_trace_write_ms=self._previous_write_ms,
            detector_available=observed["available"],
            detector=observed["detector"],
            tracker_ran=observed["tracker_ran"],
            tracker_outputs=observed["tracker_outputs"],
            tracker_state=observed["tracker_state"],
            consumed=[
                {"tracker_id": d.tracker_id, "label": d.label,
                 "conf": round(d.confidence, 4), "bbox": bbox_list(d.bbox)}
                for d in consumed
            ],
            passthrough_without_ids=bool(consumed)
            and all(d.tracker_id is None for d in consumed),
            records=describe_records(pipeline.memory, frame_index, now),
            camera_status=pipeline.memory.camera_status.value,
            events=[e.to_dict() for e in events],
            speech=list(pipeline.last_speech),
        )
        self._previous_write_ms = round((time.perf_counter() - write_start) * 1000, 3)

    def close(self, pipeline: Pipeline, frames: int, wall_seconds: float) -> dict:
        summary = {
            "frames": frames,
            "wall_seconds": round(wall_seconds, 3),
            "effective_fps": round(frames / wall_seconds, 3) if wall_seconds > 0 else None,
            "stage_ms": self.stats.summary(),
            "peak_rss_mb": round(_peak_rss_mb(), 1),
            "events": dict(sorted(pipeline.event_counts.items())),
            "speech_requests": len(pipeline.spoken),
        }
        try:
            self.writer.end(**summary)
        finally:
            self.writer.close()
        return summary


def build_source(args: argparse.Namespace) -> Optional[FrameSource]:
    if args.replay is not None:
        try:
            if args.replay.suffix.lower() in IMAGE_SUFFIXES:
                return ImageSource(args.replay, args.max_frames or 30)
            return VideoSource(args.replay)
        except OSError as error:
            print(error)
            return None
    camera = open_camera(args.camera_index)
    return CameraSource(camera) if camera is not None else None


def run(
    args: argparse.Namespace,
    *,
    model: Optional[object] = None,
    source: Optional[FrameSource] = None,
) -> int:
    if args.camera_smoke_test:
        return camera_smoke_test(args.camera_index, args.max_frames or 30)

    if model is None:
        try:
            model = load_model(args.model)
        except (FileNotFoundError, RuntimeError) as error:
            print(error)
            return 2

    if source is None:
        source = build_source(args)
        if source is None:
            return 3

    config = replace(TemporalConfig(), memory_ttl_seconds=args.memory_ttl)
    event_log = None
    if args.log_events:
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        event_log = JsonlEventLog(PROJECT_DIR / "logs" / f"events-{stamp}.jsonl")
        print(f"Logging events to {event_log.path}")
    announcer = None
    if not args.no_audio:
        announcer = AudioAnnouncer(speech_enabled=True, cues_enabled=not args.no_cues)
    pipeline = Pipeline(
        config, announcer=announcer, event_log=event_log, print_events=not args.quiet
    )

    tracer = None
    if args.trace:
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        tracer = RunTracer(
            args.trace_dir / f"trace-{stamp}.jsonl", args, config, source, model
        )
        print(f"Tracing frames to {tracer.writer.path}")

    display_enabled = not args.no_display
    inference: list[float] = []
    frames = 0
    failures = 0
    started = time.perf_counter()
    print(f"{APP_NAME} - TEMPORAL AWARENESS ACTIVE")
    print("Image motion only; no distance, collision, safety or navigation claims.")
    if display_enabled:
        print("Press Q in the video window to quit")

    try:
        while True:
            timer = StageTimer()
            read_start = time.perf_counter()
            ok, frame, now = source.read()
            timer.add("read", time.perf_counter() - read_start)
            if not ok or frame is None:
                if source.finite:
                    print("End of replay.")
                    return 0
                failures += 1
                print(f"Camera frame unavailable ({failures}/10)")
                if failures >= 10:
                    print("Stopping after repeated camera frame failures.")
                    return 3
                time.sleep(0.05)
                continue
            failures = 0
            height, width = frame.shape[:2]

            inference_start = time.perf_counter()
            try:
                results = model.track(
                    frame,
                    persist=True,
                    verbose=False,
                    conf=args.confidence,
                    tracker="bytetrack.yaml",
                    imgsz=args.image_size,
                    max_det=MAX_DETECTIONS,
                )
            except Exception as error:
                print(f"Inference failed: {error}")
                return 4
            inference.append(time.perf_counter() - inference_start)
            timer.add("inference", inference[-1])

            stage_start = time.perf_counter()
            detections = extract_raw_detections(results, getattr(model, "names", {}))
            timer.add("extract", time.perf_counter() - stage_start)
            stage_start = time.perf_counter()
            events = pipeline.process(detections, now, frames, width, height)
            timer.add("pipeline", time.perf_counter() - stage_start)
            frame_index = frames
            frames += 1

            quit_requested = False
            if display_enabled:
                try:
                    stage_start = time.perf_counter()
                    annotated = draw_overlay(frame, pipeline.memory, now)
                    timer.add("overlay", time.perf_counter() - stage_start)
                    stage_start = time.perf_counter()
                    cv2.imshow(f"{APP_NAME}", annotated)
                    quit_requested = cv2.waitKey(1) & 0xFF == ord("q")
                    timer.add("display", time.perf_counter() - stage_start)
                except cv2.error as error:
                    display_enabled = False
                    print(f"Display unavailable; continuing without preview: {error}")
            timer.add("loop", time.perf_counter() - read_start)

            if tracer is not None:
                tracer.frame(
                    frame_index=frame_index,
                    now=now,
                    frame_size=(width, height),
                    timer=timer,
                    consumed=detections,
                    events=events,
                    pipeline=pipeline,
                    source=source,
                )
            if quit_requested:
                return 0

            if args.max_frames and frames >= args.max_frames:
                print(f"Completed controlled run of {frames} frames.")
                return 0
    except KeyboardInterrupt:
        print("Stopped by user.")
        return 0
    finally:
        wall_seconds = time.perf_counter() - started
        print_summary(pipeline, inference, frames, wall_seconds)
        if tracer is not None:
            summary = tracer.close(pipeline, frames, wall_seconds)
            print("stage timings (median / p95 ms): " + ", ".join(
                f"{name} {s['median_ms']:.2f}/{s['p95_ms']:.2f}"
                for name, s in summary["stage_ms"].items()
            ))
            print(f"Trace written to {tracer.writer.path}")
        if announcer is not None:
            announcer.stop()
        if event_log is not None:
            event_log.close()
        source.release()
        if display_enabled:
            try:
                cv2.destroyAllWindows()
            except cv2.error:
                pass


def parse_args(argv: Optional[list[str]] = None) -> argparse.Namespace:
    # V0.2/V0.3 option names and defaults are preserved; new options follow.
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--camera-index", type=int, default=CAMERA_INDEX)
    parser.add_argument("--model", type=Path, default=DEFAULT_MODEL_PATH)
    parser.add_argument("--confidence", type=float, default=CONFIDENCE_THRESHOLD)
    parser.add_argument("--image-size", type=int, default=IMAGE_SIZE)
    parser.add_argument("--no-audio", action="store_true", help="Disable speech and cues")
    parser.add_argument("--no-cues", action="store_true", help="Disable stereo cue tones")
    parser.add_argument("--no-display", action="store_true", help="Run without an OpenCV window")
    parser.add_argument("--max-frames", type=int, default=0, help="Stop after N frames (0 = no limit)")
    parser.add_argument("--camera-smoke-test", action="store_true", help="Read frames without loading YOLO")
    parser.add_argument("--replay", type=Path, help="Use a video file or still image instead of the camera")
    parser.add_argument("--log-events", action="store_true", help="Write events to logs/events-*.jsonl")
    parser.add_argument(
        "--memory-ttl",
        type=float,
        default=TemporalConfig().memory_ttl_seconds,
        help="Seconds a lost object is remembered before it expires",
    )
    parser.add_argument("--quiet", action="store_true", help="Do not print each event")
    parser.add_argument(
        "--trace",
        action="store_true",
        help="Write a per-frame diagnostic trace to logs/trace-*.jsonl (observes only)",
    )
    parser.add_argument("--trace-dir", type=Path, default=PROJECT_DIR / "logs")
    args = parser.parse_args(argv)
    if not 0.0 < args.confidence <= 1.0:
        parser.error("--confidence must be between 0 and 1")
    if args.image_size < 32:
        parser.error("--image-size must be at least 32")
    if args.max_frames < 0:
        parser.error("--max-frames cannot be negative")
    try:
        replace(TemporalConfig(), memory_ttl_seconds=args.memory_ttl)
    except ValueError as error:
        parser.error(f"--memory-ttl: {error}")
    return args


if __name__ == "__main__":
    raise SystemExit(run(parse_args()))
