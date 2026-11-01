"""T16-T20, speech queue behaviour, model errors, replay, event log."""

from __future__ import annotations

import contextlib
import io
import json
import tempfile
import threading
import time
import unittest
from pathlib import Path

import cv2
import numpy as np

from second_sight import AudioAnnouncer
from second_sight_core import Event, EventType, SpeechPolicy, TemporalConfig
from second_sight_core.event_log import JsonlEventLog
from second_sight_core.speech import FORBIDDEN_TERMS
from second_sight_v03 import (
    ImageSource,
    Pipeline,
    extract_raw_detections,
    parse_args,
    run,
)

from .helpers import WIDTH, Sim, det

DT = 0.125


class SpeechPolicyTests(unittest.TestCase):
    def test_T16_id_switch_same_label_and_region_is_spoken_once(self) -> None:
        sim = Sim()
        for i in range(5):
            sim.step([det(320, tid=1)], i * DT)
        for i in range(5, 12):  # ByteTrack hands the same phone a new ID
            sim.step([det(320, tid=2)], i * DT)
        self.assertEqual(2, len(sim.of(EventType.APPEARED)))
        self.assertEqual(["cell phone ahead"], [s.message for s in sim.speech])

    def test_same_label_after_suppression_window_is_spoken_again(self) -> None:
        policy = SpeechPolicy(repeat_suppression_seconds=10.0)
        first = Event(EventType.APPEARED, 0.0, 0, "bt:1", "cup", "left")
        again = Event(EventType.APPEARED, 9.99, 1, "bt:2", "cup", "left")
        later = Event(EventType.APPEARED, 20.0, 2, "bt:3", "cup", "left")
        elsewhere = Event(EventType.APPEARED, 1.0, 3, "bt:4", "cup", "right")
        self.assertIsNotNone(policy.consider(first))
        self.assertIsNone(policy.consider(again))
        self.assertIsNotNone(policy.consider(later))
        self.assertIsNotNone(policy.consider(elsewhere))

    def test_T17_no_forbidden_wording_across_scenarios(self) -> None:
        sim = Sim()
        for i in range(40):
            t = i * DT
            shift = max(0.0, t - 1.0) * 0.3 * WIDTH
            visible = i < 25 or i > 32
            detections = [det(500, tid=2, label="stop sign", cy=100)]
            if visible:
                detections.append(det(100 + shift, tid=1, label="person"))
            sim.step(detections, t)
        messages = [s.message for s in sim.speech]
        self.assertIn("stop sign on your right", messages)
        self.assertIn("person moving right in view", messages)
        for request, message in zip(sim.speech, messages):
            wording = message.replace("stop sign", "").replace("person", "").lower()
            for term in FORBIDDEN_TERMS:
                self.assertNotIn(term, wording)

    def test_only_appeared_and_supported_horizontal_motion_are_spoken(self) -> None:
        policy = SpeechPolicy()
        silent = [
            Event(EventType.LOST, 0, 0, "bt:1", "cup", "left"),
            Event(EventType.REAPPEARED, 0, 0, "bt:1", "cup", "left"),
            Event(EventType.EXPIRED, 0, 0, "bt:1", "cup", "left"),
            Event(EventType.REGION_CHANGED, 0, 0, "bt:1", "cup", "left"),
            Event(EventType.BECAME_STATIONARY, 0, 0, "bt:1", "cup", "left", "supported"),
            Event(EventType.CAMERA_MOTION_SUSPECTED, 0, 0),
            Event(EventType.IDENTITY_UNCERTAIN, 0, 0, "bt:1", "cup", "left", "uncertain"),
            Event(EventType.STARTED_MOVING, 0, 0, "bt:1", "cup", "left", "supported", {"direction": "moving_up"}),
            Event(EventType.STARTED_MOVING, 0, 0, "bt:1", "cup", "left", "uncertain", {"direction": "moving_left"}),
        ]
        for event in silent:
            with self.subTest(event=event.type):
                self.assertIsNone(policy.consider(event))


class SpeechQueueTests(unittest.TestCase):
    def test_pipeline_queues_dedupes_and_orders_speech(self) -> None:
        played: list[str] = []
        done = threading.Event()

        def record(event) -> None:
            played.append(event.message)
            if len(played) == 2:
                done.set()

        announcer = AudioAnnouncer(
            speech_enabled=False, cues_enabled=False, play_callback=record, autostart=False
        )
        pipeline = Pipeline(TemporalConfig(), announcer=announcer, print_events=False)
        for i in range(6):
            pipeline.process(
                [det(100, tid=1, label="chair"), det(320, tid=2, label="person")],
                i * DT, i, 640, 480,
            )
        # Each object queued once despite six frames.
        self.assertEqual(2, len(announcer._events))
        announcer.start()
        self.assertTrue(done.wait(timeout=2.0))
        announcer.stop()
        self.assertEqual(["person ahead", "chair on your left"], played)


class _Box:
    def __init__(self, cls, conf, xyxy, tid=None) -> None:
        self.cls, self.conf, self.xyxy = [cls], [conf], [xyxy]
        self.id = [tid] if tid is not None else None


class _Result:
    def __init__(self, boxes, names=None) -> None:
        self.boxes = boxes
        self.names = names


class ExtractionTests(unittest.TestCase):
    def test_T18_defensive_extraction(self) -> None:
        names = {0: "person", 1: "cup"}
        results = [
            _Result([
                _Box(1, 0.9, [10, 10, 50, 50], 4),
                _Box(0, 0.7, [60, 60, 90, 90]),  # no tracker id
                _Box(7, 0.8, [1, 1, 2, 2]),  # class index not in names
                _Box(0, "bad", [1, 1, 2, 2]),  # malformed confidence
                _Box(0, 0.8, [1, 1, 2]),  # malformed box
            ]),
            _Result(None),  # no boxes at all
        ]
        detections = extract_raw_detections(results, names)
        self.assertEqual(2, len(detections))
        self.assertEqual(("cup", 4), (detections[0].label, detections[0].tracker_id))
        self.assertIsNone(detections[1].tracker_id)
        self.assertEqual([], extract_raw_detections(None, names))


class _FakeModel:
    names = {0: "cup"}

    def __init__(self, fail_at: int | None = None) -> None:
        self.calls = 0
        self.fail_at = fail_at

    def track(self, frame, **kwargs):
        if self.fail_at is not None and self.calls >= self.fail_at:
            raise RuntimeError("simulated inference failure")
        x = 100 + self.calls * 8
        self.calls += 1
        return [_Result([_Box(0, 0.85, [x, 200, x + 60, 260], 1)])]


class _FakeSource:
    def __init__(self, frames: int | None, finite: bool = True) -> None:
        self.frames, self.finite = frames, finite
        self.count, self.released = 0, False

    def read(self):
        if self.frames is not None and self.count >= self.frames:
            return False, None, 0.0
        self.count += 1
        return True, np.zeros((480, 640, 3), dtype=np.uint8), self.count * 0.1

    def release(self) -> None:
        self.released = True


def _args(*extra: str):
    return parse_args(["--no-audio", "--no-display", "--quiet", *extra])


class RunLoopTests(unittest.TestCase):
    def _quiet_run(self, *args, **kwargs) -> tuple[int, str]:
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = run(*args, **kwargs)
        return code, output.getvalue()

    def test_model_error_returns_4_and_releases_source(self) -> None:
        source = _FakeSource(None)
        code, output = self._quiet_run(_args(), model=_FakeModel(fail_at=3), source=source)
        self.assertEqual(4, code)
        self.assertIn("simulated inference failure", output)
        self.assertTrue(source.released)

    def test_missing_model_returns_2(self) -> None:
        code, output = self._quiet_run(_args("--model", "does-not-exist.pt"))
        self.assertEqual(2, code)
        self.assertIn("YOLO model not found", output)

    def test_missing_replay_file_returns_3(self) -> None:
        code, output = self._quiet_run(
            _args("--replay", "no-such-clip.mp4"), model=_FakeModel()
        )
        self.assertEqual(3, code)

    def test_repeated_camera_failures_return_3(self) -> None:
        source = _FakeSource(0, finite=False)
        code, output = self._quiet_run(_args(), model=_FakeModel(), source=source)
        self.assertEqual(3, code)
        self.assertIn("repeated camera frame failures", output)

    def test_finite_replay_runs_to_end_and_reports_summary(self) -> None:
        code, output = self._quiet_run(_args(), model=_FakeModel(), source=_FakeSource(20))
        self.assertEqual(0, code)
        self.assertIn("End of replay.", output)
        self.assertIn("frames processed: 20", output)
        self.assertIn("temporal core latency", output)
        self.assertIn("'appeared': 1", output)

    def test_still_image_replay(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "scene.png"
            cv2.imwrite(str(path), np.zeros((480, 640, 3), dtype=np.uint8))
            source = ImageSource(path, frames=12)
            code, output = self._quiet_run(_args(), model=_FakeModel(), source=source)
        self.assertEqual(0, code)
        self.assertIn("frames processed: 12", output)

    def test_defaults_match_v02(self) -> None:
        args = parse_args([])
        self.assertEqual(1, args.camera_index)
        self.assertEqual(0.55, args.confidence)
        self.assertEqual(640, args.image_size)

    def test_invalid_memory_ttl_is_rejected(self) -> None:
        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit):
                parse_args(["--memory-ttl", "0.1"])


class EventLogTests(unittest.TestCase):
    def test_jsonl_round_trip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "nested" / "events.jsonl"
            with JsonlEventLog(path) as log:
                sim = Sim()
                for i in range(4):
                    sim.step([det(320)], i * DT)
                for event in sim.events:
                    log.write(event.to_dict())
            lines = [json.loads(line) for line in path.read_text().splitlines()]
        self.assertEqual("appeared", lines[0]["type"])
        self.assertEqual("bt:1", lines[0]["track_id"])
        self.assertRaises(ValueError, log.write, {})


class PerformanceTests(unittest.TestCase):
    def test_T20_core_handles_1000_frames_of_10_objects_under_1s(self) -> None:
        # Hardware-dependent: a regression guard, not a benchmark.
        sim = Sim()
        started = time.perf_counter()
        for frame in range(1000):
            t = frame / 15
            sim.step(
                [det(40 + k * 60 + (frame % 5), tid=k, cy=100 + (k % 3) * 120) for k in range(10)],
                t,
            )
        elapsed = time.perf_counter() - started
        self.assertLess(elapsed, 1.0, f"core took {elapsed:.3f}s")


if __name__ == "__main__":
    unittest.main()
