"""Recorder timing instrumentation: wall clock, IDs, per-second FPS, delays."""

from __future__ import annotations

import csv
import json
import tempfile
import time
import unittest
from pathlib import Path

import cv2
import numpy as np

from second_sight_diag.recorder import (
    CODEC_FALLBACKS, read_timestamps, record_session, sidecar_paths,
)
from second_sight_v03 import VideoSource
from tools.record_session import warm_up_preview


class _Clock:
    now = 0.0

    def __call__(self) -> float:
        return self.now


class _ScheduledCamera:
    """Behaves like a real camera: read() blocks until the next frame is due,
    or returns immediately if the recorder fell behind (frame already waiting)."""

    def __init__(self, times, clock) -> None:
        self.times, self.clock, self.index = list(times), clock, 0

    def read(self):
        if self.index >= len(self.times):
            return False, None
        due = self.times[self.index]
        if self.clock.now < due:
            self.clock.now = due
        self.index += 1
        return True, np.full((24, 32, 3), self.index % 250, dtype=np.uint8)


def record(tmp, times, *, preview=None, wall_clock=None, clock=None):
    clock = clock or _Clock()
    path = Path(tmp) / "clip.mp4"
    record_session(
        _ScheduledCamera(times, clock), path,
        duration_s=1e9, codec="avc1", reported_fps=30.0,
        writer_factory=cv2.VideoWriter, fourcc=cv2.VideoWriter_fourcc,
        # avc1 on macOS; mp4v where the platform has no H.264 encoder (Linux pip
        # OpenCV). The timing behaviour under test does not depend on the codec.
        codec_fallbacks=CODEC_FALLBACKS["avc1"], reader_factory=cv2.VideoCapture,
        clock=clock, wall_clock=wall_clock or (lambda: 0.0),
        preview=preview, max_queue=0, calibration_frames=0, max_consecutive_failures=2,
    )
    with sidecar_paths(path)[0].open() as handle:
        rows = list(csv.DictReader(handle))
    return path, rows, json.loads(sidecar_paths(path)[1].read_text())


def regular(fps, count, start=0.0):
    return [start + i / fps for i in range(count)]


class WallClockTests(unittest.TestCase):
    def test_capture_wall_is_taken_before_preview_work(self) -> None:
        wall = {"t": 1000.0}

        def slow_preview(frame, elapsed):
            wall["t"] += 5.0  # a slow preview advances wall time after the read
            return None

        with tempfile.TemporaryDirectory() as tmp:
            _, rows, _ = record(tmp, regular(30, 10), preview=slow_preview,
                                wall_clock=lambda: wall["t"])
        # Row k must carry the wall time read before its own preview call.
        self.assertEqual([1000.0 + 5.0 * k for k in range(10)],
                         [float(r["capture_wall"]) for r in rows])


class SequenceTests(unittest.TestCase):
    def test_ids_are_sequential_and_timestamps_monotonic(self) -> None:
        times = regular(30, 40) + regular(15, 20, start=40 / 30 + 0.2)
        with tempfile.TemporaryDirectory() as tmp:
            path, rows, _ = record(tmp, times)
            stamps = read_timestamps(path)
        self.assertEqual(list(range(60)), [int(r["capture_index"]) for r in rows])
        self.assertEqual(list(range(60)), [int(r["video_frame"]) for r in rows])
        monotonic = [float(r["capture_monotonic"]) for r in rows]
        self.assertTrue(all(b >= a for a, b in zip(monotonic, monotonic[1:])))
        np.testing.assert_allclose(times, stamps, atol=1e-6)


class FrameRateReportTests(unittest.TestCase):
    def test_per_second_windows_and_variation(self) -> None:
        times = regular(30, 90) + regular(15, 46, start=3.0)  # 3 s at 30, ~3 s at 15
        with tempfile.TemporaryDirectory() as tmp:
            _, _, meta = record(tmp, times)
        self.assertEqual([30, 30, 30, 15, 15, 15], meta["fps_per_second"])
        variation = meta["fps_variation"]
        self.assertEqual((15, 30, 6), (variation["min"], variation["max"], variation["windows"]))
        self.assertEqual(22.5, variation["median"])
        self.assertAlmostEqual(30.0, meta["measured_capture_fps_median_gap"], places=2)
        self.assertAlmostEqual(6.0, meta["duration_s"], places=3)

    def test_rate_change_is_not_reported_as_drops_against_nominal_period(self) -> None:
        # Long gaps are judged against the recording's own median gap.
        times = regular(30, 300)
        with tempfile.TemporaryDirectory() as tmp:
            _, _, meta = record(tmp, times)
        self.assertEqual([], meta["long_gaps"])
        self.assertEqual(0, meta["camera_frames_skipped_est_total"])


class DelayAttributionTests(unittest.TestCase):
    def test_camera_wait_and_recorder_delay_are_separated(self) -> None:
        clock = _Clock()
        times = regular(30, 30) + regular(30, 30, start=29 / 30 + 0.3)  # camera pauses 0.3 s
        times += regular(30, 30, start=times[-1] + 1 / 30)

        calls = {"n": 0}

        def preview(frame, elapsed):
            if calls["n"] == 70:  # recorder stalls once, after frame 70
                clock.now += 0.25
            calls["n"] += 1
            return None

        with tempfile.TemporaryDirectory() as tmp:
            _, rows, meta = record(tmp, times, preview=preview, clock=clock)
        causes = {g["capture_index"]: g["attributed_to"] for g in meta["long_gaps"]}
        self.assertEqual("camera_wait", causes[30])
        self.assertEqual("recorder_delay", causes[71])
        self.assertEqual({"camera_wait": 1, "recorder_delay": 1, "mixed": 0},
                         meta["delay_breakdown"]["long_gap_attribution"])
        self.assertAlmostEqual(250.0, float(rows[71]["outside_read_ms"]), places=1)
        self.assertLess(float(rows[71]["read_ms"]), 1.0)  # frame was already waiting
        self.assertAlmostEqual(300.0, float(rows[30]["read_ms"]), places=1)  # waited for camera
        self.assertEqual("", rows[0]["outside_read_ms"])


class SemanticsTests(unittest.TestCase):
    def test_metadata_states_timestamp_meaning_and_nominal_container(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            _, _, meta = record(tmp, regular(30, 20))
        semantics = meta["timestamp_semantics"]
        self.assertIn("after camera.read() returns", semantics["capture_monotonic"])
        self.assertIn("not available", semantics["sensor_exposure_timestamp"])
        self.assertIn("never proves", semantics["camera_frames_skipped_est"])
        self.assertIn("timestamps CSV", meta["container_fps_note"])


class ReplayTimingTests(unittest.TestCase):
    def test_replay_uses_capture_timestamps_not_container_rate(self) -> None:
        times = regular(30, 30) + regular(12, 30, start=1.0 + 0.4)
        with tempfile.TemporaryDirectory() as tmp:
            path, _, meta = record(tmp, times)
            source = VideoSource(path)
            replayed = [source.read()[2] for _ in range(60)]
            self.assertFalse(source.read()[0])  # end of video
            source.release()
        np.testing.assert_allclose([t - times[0] for t in times], replayed, atol=1e-6)
        # Reading past the end must not relabel the source as exhausted.
        self.assertEqual("sidecar", source.timestamp_source)
        # The container is nominal: its implied timing differs from capture timing.
        self.assertNotAlmostEqual(1.0, meta["container_to_capture_duration_ratio"], places=2)


class WarmUpTests(unittest.TestCase):
    def test_preview_window_is_shown_before_recording(self) -> None:
        clock = _Clock()
        camera = _ScheduledCamera(regular(30, 200), clock)
        shown, messages = [], []
        count = warm_up_preview(camera, lambda f, e: shown.append(e), 2.0,
                                clock=clock, announce=messages.append)
        self.assertGreater(count, 50)
        self.assertEqual(count, len(shown))
        self.assertTrue(all(e < 0 for e in shown))  # negative = before recording
        self.assertEqual(["Recording starts in 2...", "Recording starts in 1..."], messages)

    def test_countdown_without_preview_reads_no_frames(self) -> None:
        clock = _Clock()
        camera = _ScheduledCamera(regular(30, 10), clock)
        start = time.monotonic()
        self.assertEqual(0, warm_up_preview(camera, None, 0.15, announce=lambda m: None))
        self.assertEqual(0, camera.index)
        self.assertGreaterEqual(time.monotonic() - start, 0.15)


if __name__ == "__main__":
    unittest.main()
