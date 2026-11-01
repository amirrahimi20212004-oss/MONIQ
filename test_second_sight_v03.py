"""Fast, camera-free checks for Second Sight V0.3."""

from __future__ import annotations

import contextlib
import io
from pathlib import Path
import threading
import time
import unittest

import numpy as np

from second_sight import (
    AudioAnnouncer,
    Detection,
    PlannedAnnouncement,
    VisualMemory,
    draw_memory_overlay,
    open_camera,
    parse_args,
    run,
)


class VisualMemoryTests(unittest.TestCase):
    def _detection(self, centre_x: float, width: float = 40.0) -> Detection:
        return Detection(
            key=("bytetrack", "person:7"),
            label="person",
            confidence=0.80,
            bbox=(centre_x - width / 2, 150, centre_x + width / 2, 210),
        )

    def test_synthetic_frames_classify_rightward_image_motion(self) -> None:
        memory = VisualMemory(ttl_seconds=4.0)
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        for timestamp, centre_x in ((0.0, 100), (0.2, 130), (0.4, 170)):
            state, motion, _ = memory.observe(
                self._detection(centre_x), timestamp, frame.shape[1], frame.shape[0]
            )

        self.assertEqual("right", motion.horizontal)
        self.assertEqual("stable", motion.size_trend)
        self.assertEqual(3, len(state.history))

        annotated = draw_memory_overlay(frame, memory, 0.4)
        self.assertEqual(frame.shape, annotated.shape)
        self.assertGreater(int(annotated.sum()), 0)

    def test_memory_confidence_decays_then_expires(self) -> None:
        memory = VisualMemory(ttl_seconds=2.0)
        memory.observe(self._detection(320), 10.0, 640, 480)

        snapshot = memory.snapshots(11.0)[0]
        self.assertAlmostEqual(0.40, snapshot.confidence, places=2)
        self.assertFalse(snapshot.live)
        self.assertEqual([], memory.snapshots(12.01))

    def test_image_size_change_is_not_called_distance(self) -> None:
        memory = VisualMemory(ttl_seconds=4.0)
        for timestamp, width in ((0.0, 20), (0.2, 30), (0.4, 40)):
            _, motion, _ = memory.observe(
                self._detection(320, width), timestamp, 640, 480
            )
        self.assertEqual("larger in image", motion.size_trend)


class AudioQueueTests(unittest.TestCase):
    def test_prioritised_events_are_serial_and_non_overlapping(self) -> None:
        played: list[str] = []
        active = 0
        maximum_active = 0
        lock = threading.Lock()
        finished = threading.Event()

        def record(event) -> None:
            nonlocal active, maximum_active
            with lock:
                active += 1
                maximum_active = max(maximum_active, active)
                played.append(event.message)
            time.sleep(0.02)
            with lock:
                active -= 1
                if len(played) == 2:
                    finished.set()

        announcer = AudioAnnouncer(
            speech_enabled=False,
            cues_enabled=False,
            play_callback=record,
            autostart=False,
        )
        low = PlannedAnnouncement(
            track_key=("bytetrack", "chair:1"),
            kind="new",
            signature="new",
            message="chair detected on your left",
            position="left",
            priority=20,
        )
        high = PlannedAnnouncement(
            track_key=("bytetrack", "person:2"),
            kind="new",
            signature="new",
            message="person detected ahead",
            position="centre",
            priority=10,
        )
        self.assertTrue(announcer.offer(low))
        self.assertTrue(announcer.offer(high))
        announcer.start()
        self.assertTrue(finished.wait(timeout=2.0))
        announcer.stop()

        self.assertEqual([high.message, low.message], played)
        self.assertEqual(1, maximum_active)


class CameraFailureTests(unittest.TestCase):
    def test_no_camera_is_handled_without_accessing_real_hardware(self) -> None:
        class ClosedCamera:
            released = False

            def isOpened(self) -> bool:
                return False

            def release(self) -> None:
                self.released = True

        class FakeCV2:
            CAP_AVFOUNDATION = 88
            CAP_PROP_BUFFERSIZE = 99

            def __init__(self) -> None:
                self.calls: list[tuple[int, int]] = []
                self.camera = ClosedCamera()

            def VideoCapture(self, index: int, backend: int) -> ClosedCamera:
                self.calls.append((index, backend))
                return self.camera

        fake_cv2 = FakeCV2()
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertIsNone(open_camera(1, fake_cv2))
        self.assertEqual([(1, 88)], fake_cv2.calls)
        self.assertTrue(fake_cv2.camera.released)

    def test_defaults_preserve_camera_index_one(self) -> None:
        self.assertEqual(1, parse_args([]).camera_index)

    def test_missing_model_returns_a_clean_error_before_camera_access(self) -> None:
        missing_model = Path(__file__).with_name("model-does-not-exist.pt")
        arguments = parse_args(["--model", str(missing_model), "--no-display"])
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            result = run(arguments)
        self.assertEqual(2, result)
        self.assertIn("YOLO model not found", output.getvalue())


if __name__ == "__main__":
    unittest.main()
