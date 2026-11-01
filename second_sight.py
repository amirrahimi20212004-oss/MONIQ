#!/usr/bin/env python3
"""Second Sight V0.3: cautious, image-based object awareness for macOS.

V0.3 intentionally describes only what this single camera can support:
object detections, image position, and image-plane movement. It does not
estimate distance, predict collisions, or issue navigation instructions.
"""

from __future__ import annotations

import argparse
import heapq
import math
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import wave
from collections import deque
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Deque, Iterable, Optional

import cv2


APP_NAME = "SECOND SIGHT V0.3"
PROJECT_DIR = Path(__file__).resolve().parent
DEFAULT_MODEL_PATH = PROJECT_DIR / "yolo11n.pt"
CAMERA_INDEX = 1
CONFIDENCE_THRESHOLD = 0.55
IMAGE_SIZE = 640
MAX_DETECTIONS = 10

# Conservative, bounded settings for an 8 GB MacBook Air.
HISTORY_LENGTH = 12
MOTION_WINDOW_SECONDS = 1.2
MEMORY_TTL_SECONDS = 5.0
MAX_MEMORY_ITEMS = 24
MIN_CONFIRMATIONS = 2
MIN_MOTION_SAMPLES = 3
MAX_AUDIO_QUEUE = 5

TrackKey = tuple[str, str]
BBox = tuple[float, float, float, float]


@dataclass(frozen=True)
class Detection:
    """One YOLO detection after its identity has been resolved."""

    key: TrackKey
    label: str
    confidence: float
    bbox: BBox

    @property
    def centre(self) -> tuple[float, float]:
        x1, y1, x2, y2 = self.bbox
        return ((x1 + x2) / 2, (y1 + y2) / 2)

    @property
    def area(self) -> float:
        x1, y1, x2, y2 = self.bbox
        return max(0.0, x2 - x1) * max(0.0, y2 - y1)


@dataclass(frozen=True)
class Observation:
    timestamp: float
    centre_x: float
    centre_y: float
    area: float
    confidence: float
    position: str


@dataclass(frozen=True)
class Motion:
    """Image-plane movement only; it is not a distance or risk estimate."""

    horizontal: str = "still"
    vertical: str = "still"
    size_trend: str = "stable"
    sample_count: int = 0


@dataclass
class TrackState:
    key: TrackKey
    label: str
    created_at: float
    history: Deque[Observation] = field(
        default_factory=lambda: deque(maxlen=HISTORY_LENGTH)
    )
    last_seen: float = 0.0
    expires_at: float = 0.0
    last_confidence: float = 0.0
    motion: Motion = field(default_factory=Motion)
    new_announced: bool = False
    last_motion_signature: str = ""
    last_motion_announcement: float = -float("inf")


@dataclass(frozen=True)
class MemorySnapshot:
    key: TrackKey
    label: str
    position: str
    confidence: float
    expires_in: float
    live: bool
    motion: Motion


def spatial_position(centre_x: float, frame_width: int) -> str:
    """Return a coarse image position, deliberately not a navigation cue."""
    if centre_x < frame_width / 3:
        return "left"
    if centre_x > frame_width * 2 / 3:
        return "right"
    return "centre"


def position_phrase(position: str) -> str:
    if position == "centre":
        return "ahead"
    return f"on your {position}"


def bbox_iou(first: BBox, second: BBox) -> float:
    """Intersection-over-union, used only when ByteTrack has no ID yet."""
    ax1, ay1, ax2, ay2 = first
    bx1, by1, bx2, by2 = second
    ix1, iy1 = max(ax1, bx1), max(ay1, by1)
    ix2, iy2 = min(ax2, bx2), min(ay2, by2)
    intersection = max(0.0, ix2 - ix1) * max(0.0, iy2 - iy1)
    first_area = max(0.0, ax2 - ax1) * max(0.0, ay2 - ay1)
    second_area = max(0.0, bx2 - bx1) * max(0.0, by2 - by1)
    union = first_area + second_area - intersection
    return intersection / union if union else 0.0


class VisualMemory:
    """Keeps a small, expiring history for each tracked object."""

    def __init__(
        self,
        *,
        ttl_seconds: float = MEMORY_TTL_SECONDS,
        history_length: int = HISTORY_LENGTH,
        max_items: int = MAX_MEMORY_ITEMS,
        motion_window_seconds: float = MOTION_WINDOW_SECONDS,
    ) -> None:
        self.ttl_seconds = ttl_seconds
        self.history_length = history_length
        self.max_items = max_items
        self.motion_window_seconds = motion_window_seconds
        self._tracks: dict[TrackKey, TrackState] = {}
        self._untracked_sequence = 0

    @property
    def tracks(self) -> dict[TrackKey, TrackState]:
        """Expose state read-only by convention for drawing and tests."""
        return self._tracks

    def resolve_key(
        self,
        label: str,
        tracker_id: Optional[int],
        bbox: BBox,
        now: float,
    ) -> TrackKey:
        """Prefer ByteTrack IDs; make a short-lived IoU fallback if absent."""
        if tracker_id is not None:
            return ("bytetrack", f"{label}:{tracker_id}")

        best_key: Optional[TrackKey] = None
        best_iou = 0.25
        for key, state in self._tracks.items():
            if key[0] != "fallback" or state.label != label:
                continue
            if now > state.expires_at or not state.history:
                continue
            previous_box = self._observation_bbox(state)
            if previous_box is None:
                continue
            overlap = bbox_iou(bbox, previous_box)
            if overlap > best_iou:
                best_key, best_iou = key, overlap

        if best_key is not None:
            return best_key
        self._untracked_sequence += 1
        return ("fallback", f"{label}:{self._untracked_sequence}")

    @staticmethod
    def _observation_bbox(state: TrackState) -> Optional[BBox]:
        """Make a conservative square proxy when a box is briefly unavailable."""
        if not state.history:
            return None
        observation = state.history[-1]
        side = math.sqrt(max(observation.area, 1.0))
        return (
            observation.centre_x - side / 2,
            observation.centre_y - side / 2,
            observation.centre_x + side / 2,
            observation.centre_y + side / 2,
        )

    def observe(
        self,
        detection: Detection,
        now: float,
        frame_width: int,
        frame_height: int,
    ) -> tuple[TrackState, Motion, bool]:
        """Record a detection and return its state, image motion, and novelty."""
        self.prune(now)
        state = self._tracks.get(detection.key)
        is_new = state is None
        if state is None:
            self._make_room()
            state = TrackState(
                key=detection.key,
                label=detection.label,
                created_at=now,
                history=deque(maxlen=self.history_length),
            )
            self._tracks[detection.key] = state

        centre_x, centre_y = detection.centre
        observation = Observation(
            timestamp=now,
            centre_x=centre_x,
            centre_y=centre_y,
            area=detection.area,
            confidence=detection.confidence,
            position=spatial_position(centre_x, frame_width),
        )
        state.history.append(observation)
        state.last_seen = now
        state.expires_at = now + self.ttl_seconds
        state.last_confidence = detection.confidence
        state.motion = self._classify_motion(
            state.history, now, frame_width, frame_height
        )
        return state, state.motion, is_new

    def _make_room(self) -> None:
        while len(self._tracks) >= self.max_items:
            oldest_key = min(
                self._tracks, key=lambda key: self._tracks[key].last_seen
            )
            del self._tracks[oldest_key]

    def _classify_motion(
        self,
        history: Iterable[Observation],
        now: float,
        frame_width: int,
        frame_height: int,
    ) -> Motion:
        samples = [
            item
            for item in history
            if now - item.timestamp <= self.motion_window_seconds
        ]
        if len(samples) < MIN_MOTION_SAMPLES:
            return Motion(sample_count=len(samples))

        first, last = samples[0], samples[-1]
        horizontal_delta = last.centre_x - first.centre_x
        vertical_delta = last.centre_y - first.centre_y
        horizontal_threshold = max(14.0, frame_width * 0.025)
        vertical_threshold = max(14.0, frame_height * 0.035)

        if horizontal_delta > horizontal_threshold:
            horizontal = "right"
        elif horizontal_delta < -horizontal_threshold:
            horizontal = "left"
        else:
            horizontal = "still"

        if vertical_delta > vertical_threshold:
            vertical = "down"
        elif vertical_delta < -vertical_threshold:
            vertical = "up"
        else:
            vertical = "still"

        # This is deliberately called an image-size trend, never distance.
        area_ratio = last.area / max(first.area, 1.0)
        if area_ratio >= 1.25:
            size_trend = "larger in image"
        elif area_ratio <= 0.80:
            size_trend = "smaller in image"
        else:
            size_trend = "stable"

        return Motion(
            horizontal=horizontal,
            vertical=vertical,
            size_trend=size_trend,
            sample_count=len(samples),
        )

    def prune(self, now: float) -> None:
        expired = [
            key for key, state in self._tracks.items() if now > state.expires_at
        ]
        for key in expired:
            del self._tracks[key]

    def snapshots(self, now: float, limit: int = 5) -> list[MemorySnapshot]:
        """Return live and recently remembered objects with decaying confidence."""
        self.prune(now)
        snapshots: list[MemorySnapshot] = []
        for state in self._tracks.values():
            age = max(0.0, now - state.last_seen)
            remaining = max(0.0, state.expires_at - now)
            confidence = state.last_confidence * (remaining / self.ttl_seconds)
            position = state.history[-1].position
            snapshots.append(
                MemorySnapshot(
                    key=state.key,
                    label=state.label,
                    position=position,
                    confidence=confidence,
                    expires_in=remaining,
                    live=age < 0.15,
                    motion=state.motion,
                )
            )
        return sorted(
            snapshots,
            key=lambda item: (not item.live, -item.confidence),
        )[:limit]


@dataclass(frozen=True)
class PlannedAnnouncement:
    track_key: TrackKey
    kind: str
    signature: str
    message: str
    position: str
    priority: int


class AnnouncementPlanner:
    """Turns confirmed visual changes into sparse, meaningful speech events."""

    def __init__(self, motion_cooldown_seconds: float = 6.0) -> None:
        self.motion_cooldown_seconds = motion_cooldown_seconds

    def plan(
        self, state: TrackState, motion: Motion, now: float
    ) -> Optional[PlannedAnnouncement]:
        latest = state.history[-1]
        priority = 10 if latest.position == "centre" else 20

        # Requiring two detections reduces one-frame false-positive speech.
        if not state.new_announced and len(state.history) >= MIN_CONFIRMATIONS:
            return PlannedAnnouncement(
                track_key=state.key,
                kind="new",
                signature="new",
                message=f"{state.label} detected {position_phrase(latest.position)}",
                position=latest.position,
                priority=priority,
            )

        # Only horizontal image movement is spoken. Vertical and apparent-size
        # changes remain visual context because camera motion can cause both.
        if (
            state.new_announced
            and motion.horizontal != "still"
            and motion.sample_count >= MIN_MOTION_SAMPLES
        ):
            signature = f"motion:{motion.horizontal}:{latest.position}"
            if (
                signature != state.last_motion_signature
                and now - state.last_motion_announcement
                >= self.motion_cooldown_seconds
            ):
                return PlannedAnnouncement(
                    track_key=state.key,
                    kind="motion",
                    signature=signature,
                    message=(
                        f"{state.label} moving {motion.horizontal}, "
                        f"{position_phrase(latest.position)}"
                    ),
                    position=latest.position,
                    priority=priority + 5,
                )
        return None

    @staticmethod
    def mark_dispatched(
        state: TrackState, announcement: PlannedAnnouncement, now: float
    ) -> None:
        if announcement.kind == "new":
            state.new_announced = True
        elif announcement.kind == "motion":
            state.last_motion_signature = announcement.signature
            state.last_motion_announcement = now


@dataclass(order=True)
class AudioEvent:
    priority: int
    sequence: int
    created_at: float = field(compare=False)
    message: str = field(compare=False)
    position: str = field(compare=False)
    dedupe_key: str = field(compare=False)


def _write_stereo_tone(path: Path, position: str) -> None:
    """Write a short stereo cue whose level is weighted to one channel."""
    gains = {
        "left": (0.86, 0.18),
        "centre": (0.64, 0.64),
        "right": (0.18, 0.86),
    }
    left_gain, right_gain = gains.get(position, gains["centre"])
    sample_rate = 44_100
    duration = 0.12
    frame_count = int(sample_rate * duration)

    with wave.open(str(path), "wb") as tone:
        tone.setnchannels(2)
        tone.setsampwidth(2)
        tone.setframerate(sample_rate)
        frames = bytearray()
        for index in range(frame_count):
            fraction = index / frame_count
            envelope = math.sin(math.pi * fraction) ** 2
            sample = int(
                13_000
                * envelope
                * math.sin(2 * math.pi * 720 * index / sample_rate)
            )
            frames.extend(int(sample * left_gain).to_bytes(2, "little", signed=True))
            frames.extend(int(sample * right_gain).to_bytes(2, "little", signed=True))
        tone.writeframes(bytes(frames))


class AudioAnnouncer:
    """A single worker serializes cues and speech away from the vision loop."""

    def __init__(
        self,
        *,
        speech_enabled: bool = True,
        cues_enabled: bool = True,
        max_queue: int = MAX_AUDIO_QUEUE,
        play_callback: Optional[Callable[[AudioEvent], None]] = None,
        autostart: bool = True,
    ) -> None:
        self.speech_enabled = speech_enabled
        self.cues_enabled = cues_enabled
        self.max_queue = max_queue
        self.play_callback = play_callback
        self._events: list[AudioEvent] = []
        self._pending: set[str] = set()
        self._sequence = 0
        self._closed = False
        self._started = False
        self._condition = threading.Condition()
        self._process_lock = threading.Lock()
        self._current_process: Optional[subprocess.Popen[bytes]] = None
        self._cue_directory: Optional[tempfile.TemporaryDirectory[str]] = None
        self._cues: dict[str, Path] = {}
        self._can_speak = speech_enabled and shutil.which("say") is not None
        self._can_play_cues = cues_enabled and shutil.which("afplay") is not None
        self._thread = threading.Thread(
            target=self._run, name="second-sight-audio", daemon=True
        )

        if self._can_play_cues:
            try:
                self._cue_directory = tempfile.TemporaryDirectory(
                    prefix="second-sight-cues-"
                )
                base = Path(self._cue_directory.name)
                for position in ("left", "centre", "right"):
                    cue_path = base / f"{position}.wav"
                    _write_stereo_tone(cue_path, position)
                    self._cues[position] = cue_path
            except (OSError, wave.Error) as error:
                print(f"Audio cues unavailable: {error}")
                self._can_play_cues = False
                if self._cue_directory is not None:
                    self._cue_directory.cleanup()
                    self._cue_directory = None

        if autostart:
            self.start()

    def start(self) -> None:
        with self._condition:
            if not self._started:
                self._started = True
                self._thread.start()

    def offer(self, announcement: PlannedAnnouncement) -> bool:
        """Queue a fresh event; retain more important events when overloaded."""
        dedupe_key = f"{announcement.track_key}:{announcement.signature}"
        with self._condition:
            if self._closed or dedupe_key in self._pending:
                return False
            self._sequence += 1
            event = AudioEvent(
                priority=announcement.priority,
                sequence=self._sequence,
                created_at=time.monotonic(),
                message=announcement.message,
                position=announcement.position,
                dedupe_key=dedupe_key,
            )
            if len(self._events) >= self.max_queue:
                least_important = max(
                    self._events, key=lambda item: (item.priority, item.sequence)
                )
                if event.priority >= least_important.priority:
                    return False
                self._events.remove(least_important)
                self._pending.discard(least_important.dedupe_key)
                heapq.heapify(self._events)

            heapq.heappush(self._events, event)
            self._pending.add(dedupe_key)
            self._condition.notify()
        return True

    def _run(self) -> None:
        while True:
            with self._condition:
                while not self._events and not self._closed:
                    self._condition.wait()
                if self._closed:
                    return
                event = heapq.heappop(self._events)
                self._pending.discard(event.dedupe_key)

            # Old messages are worse than silence.
            if time.monotonic() - event.created_at <= 12.0:
                self._play(event)

    def _play(self, event: AudioEvent) -> None:
        if self.play_callback is not None:
            self.play_callback(event)
            return

        print(f"SECOND SIGHT: {event.message}")
        # afplay finishes before say begins, so no two messages overlap.
        cue = self._cues.get(event.position)
        if self._can_play_cues and cue is not None:
            self._run_audio_command(["afplay", str(cue)], timeout=2.0)
        if self._can_speak:
            self._run_audio_command(["say", event.message], timeout=15.0)

    def _run_audio_command(self, command: list[str], timeout: float) -> None:
        try:
            process = subprocess.Popen(
                command,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            with self._process_lock:
                if self._closed:
                    process.terminate()
                    return
                self._current_process = process
            try:
                process.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                process.terminate()
                process.wait(timeout=1.0)
        except (OSError, subprocess.SubprocessError) as error:
            print(f"Audio playback unavailable: {error}")
        finally:
            with self._process_lock:
                self._current_process = None

    def stop(self) -> None:
        with self._condition:
            self._closed = True
            self._events.clear()
            self._pending.clear()
            self._condition.notify_all()
        with self._process_lock:
            if self._current_process is not None and self._current_process.poll() is None:
                self._current_process.terminate()
        if self._started:
            self._thread.join(timeout=2.0)
        if self._cue_directory is not None:
            self._cue_directory.cleanup()


def open_camera(
    camera_index: int = CAMERA_INDEX, cv2_module: object = cv2
) -> Optional[object]:
    """Open the established AVFoundation camera, returning None on failure."""
    try:
        backend = getattr(cv2_module, "CAP_AVFOUNDATION")
        camera = cv2_module.VideoCapture(camera_index, backend)
    except Exception as error:  # OpenCV backends can raise platform-specific errors.
        print(f"Cannot initialise camera {camera_index}: {error}")
        return None

    if not camera.isOpened():
        print(f"Cannot access camera {camera_index} with AVFoundation")
        camera.release()
        return None

    # A one-frame buffer helps avoid stale frames if detection briefly slows down.
    try:
        camera.set(getattr(cv2_module, "CAP_PROP_BUFFERSIZE"), 1)
    except Exception:
        pass
    return camera


def load_model(model_path: Path):
    if not model_path.is_file():
        raise FileNotFoundError(f"YOLO model not found: {model_path}")
    try:
        from ultralytics import YOLO

        return YOLO(str(model_path))
    except Exception as error:
        raise RuntimeError(f"Could not load YOLO11n model: {error}") from error


def extract_detections(
    results: Iterable[object], model: object, memory: VisualMemory, now: float
) -> list[Detection]:
    """Translate Ultralytics boxes into defensive, lightweight records."""
    detections: list[Detection] = []
    names = getattr(model, "names", {})
    for result in results:
        result_names = getattr(result, "names", names)
        boxes = getattr(result, "boxes", None)
        if boxes is None:
            continue
        for box in boxes:
            try:
                class_id = int(box.cls[0])
                label = str(result_names[class_id])
                confidence = float(box.conf[0])
                x1, y1, x2, y2 = (float(value) for value in box.xyxy[0])
                tracker_id = (
                    int(box.id[0]) if getattr(box, "id", None) is not None else None
                )
            except (IndexError, KeyError, TypeError, ValueError):
                continue
            bbox = (x1, y1, x2, y2)
            key = memory.resolve_key(label, tracker_id, bbox, now)
            detections.append(Detection(key, label, confidence, bbox))
    return detections


def draw_memory_overlay(frame, memory: VisualMemory, now: float):
    """Draw a compact, caution-labelled view of live and remembered objects."""
    overlay = frame.copy()
    snapshots = memory.snapshots(now)
    if snapshots:
        cv2.rectangle(overlay, (8, 8), (620, 34 + 22 * len(snapshots)), (0, 0, 0), -1)
    cv2.putText(
        overlay,
        "Image motion only — not distance, collision, or navigation advice",
        (12, 26),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.46,
        (255, 255, 255),
        1,
        cv2.LINE_AA,
    )
    for row, snapshot in enumerate(snapshots, start=1):
        source = "seen" if snapshot.live else f"memory {snapshot.expires_in:.1f}s"
        line = (
            f"{snapshot.label}: {snapshot.position}, {source}, "
            f"{snapshot.motion.horizontal}, {snapshot.motion.size_trend}, "
            f"conf {snapshot.confidence:.2f}"
        )
        cv2.putText(
            overlay,
            line,
            (12, 26 + 22 * row),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.46,
            (100, 255, 100) if snapshot.live else (140, 190, 255),
            1,
            cv2.LINE_AA,
        )
    return overlay


def camera_smoke_test(camera_index: int, frame_limit: int) -> int:
    """Controlled no-model test of the documented camera configuration."""
    camera = open_camera(camera_index)
    if camera is None:
        return 3
    captured = 0
    deadline = time.monotonic() + 10.0
    try:
        while captured < frame_limit and time.monotonic() < deadline:
            success, frame = camera.read()
            if success and getattr(frame, "size", 0):
                captured += 1
            else:
                time.sleep(0.05)
    finally:
        camera.release()
    if captured == frame_limit:
        print(
            f"Camera smoke test passed: {captured} frames from AVFoundation "
            f"camera index {camera_index}."
        )
        return 0
    print(f"Camera smoke test failed: received {captured}/{frame_limit} usable frames.")
    return 3


def run(args: argparse.Namespace) -> int:
    if args.camera_smoke_test:
        return camera_smoke_test(args.camera_index, args.max_frames or 30)

    try:
        model = load_model(args.model)
    except (FileNotFoundError, RuntimeError) as error:
        print(error)
        return 2

    camera = open_camera(args.camera_index)
    if camera is None:
        return 3

    memory = VisualMemory()
    planner = AnnouncementPlanner()
    announcer = AudioAnnouncer(
        speech_enabled=not args.no_audio,
        cues_enabled=not args.no_audio and not args.no_cues,
    )
    frames_processed = 0
    camera_failures = 0
    display_enabled = not args.no_display

    print(f"{APP_NAME} — OBJECT AWARENESS ACTIVE")
    print("Motion describes image changes only; no safety or navigation commands are used.")
    if display_enabled:
        print("Press Q in the video window to quit")

    try:
        while True:
            success, frame = camera.read()
            if not success or frame is None:
                camera_failures += 1
                print(f"Camera frame unavailable ({camera_failures}/10)")
                if camera_failures >= 10:
                    print("Stopping after repeated camera frame failures.")
                    return 3
                time.sleep(0.05)
                continue
            camera_failures = 0
            height, width = frame.shape[:2]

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

            now = time.monotonic()
            memory.prune(now)
            for detection in extract_detections(results, model, memory, now):
                state, motion, _ = memory.observe(detection, now, width, height)
                planned = planner.plan(state, motion, now)
                if planned is not None and announcer.offer(planned):
                    planner.mark_dispatched(state, planned, now)

            frames_processed += 1
            if display_enabled:
                try:
                    annotated = results[0].plot() if results else frame.copy()
                    annotated = draw_memory_overlay(annotated, memory, now)
                    cv2.imshow(f"{APP_NAME} — OBJECT AWARENESS", annotated)
                    if cv2.waitKey(1) & 0xFF == ord("q"):
                        return 0
                except cv2.error as error:
                    # Headless operation remains useful for a controlled test.
                    display_enabled = False
                    print(f"Display unavailable; continuing without preview: {error}")

            if args.max_frames and frames_processed >= args.max_frames:
                print(f"Completed controlled run of {frames_processed} frames.")
                return 0
    except KeyboardInterrupt:
        print("Stopped by user.")
        return 0
    finally:
        announcer.stop()
        camera.release()
        if display_enabled:
            try:
                cv2.destroyAllWindows()
            except cv2.error:
                pass


def parse_args(argv: Optional[list[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--camera-index", type=int, default=CAMERA_INDEX)
    parser.add_argument("--model", type=Path, default=DEFAULT_MODEL_PATH)
    parser.add_argument("--confidence", type=float, default=CONFIDENCE_THRESHOLD)
    parser.add_argument("--image-size", type=int, default=IMAGE_SIZE)
    parser.add_argument("--no-audio", action="store_true", help="Disable speech and cues")
    parser.add_argument("--no-cues", action="store_true", help="Disable stereo cue tones")
    parser.add_argument("--no-display", action="store_true", help="Run without an OpenCV window")
    parser.add_argument(
        "--max-frames",
        type=int,
        default=0,
        help="Exit after this many inference frames (0 means run until Q/Ctrl-C)",
    )
    parser.add_argument(
        "--camera-smoke-test",
        action="store_true",
        help="Read a fixed number of AVFoundation frames without loading YOLO",
    )
    args = parser.parse_args(argv)
    if not 0.0 < args.confidence <= 1.0:
        parser.error("--confidence must be between 0 and 1")
    if args.image_size < 32:
        parser.error("--image-size must be at least 32")
    if args.max_frames < 0:
        parser.error("--max-frames cannot be negative")
    return args


if __name__ == "__main__":
    raise SystemExit(run(parse_args()))
