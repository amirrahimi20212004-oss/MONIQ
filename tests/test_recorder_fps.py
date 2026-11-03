"""Recorder frame-rate calibration: cameras whose reported FPS is wrong."""

from __future__ import annotations

import csv
import json
import random
import struct
import sys
import tempfile
import unittest
from pathlib import Path

import cv2
import numpy as np

from second_sight_diag.recorder import (
    CODEC_FALLBACKS,
    choose_container_fps,
    measure_frame_rate,
    read_timestamps,
    record_session,
    sidecar_paths,
)
from second_sight_v03 import VideoSource

PREROLL = 60  # default calibration_frames


def mp4_duration_seconds(path: Path) -> float:
    """Movie duration from the MP4 'mvhd' atom, as video players read it."""
    data = path.read_bytes()
    at = data.index(b"mvhd") + 4
    version = data[at]
    if version == 1:
        timescale, duration = struct.unpack(">IQ", data[at + 20 : at + 32])
    else:
        timescale, duration = struct.unpack(">II", data[at + 12 : at + 20])
    return duration / timescale


def regular(fps: float, count: int, start: float = 0.0) -> list[float]:
    return [start + i / fps for i in range(count)]


class _Clock:
    now = 0.0

    def __call__(self) -> float:
        return self.now


class _Camera:
    def __init__(self, times, clock) -> None:
        self.times, self.clock, self.index = list(times), clock, 0

    def read(self):
        if self.index >= len(self.times):
            return False, None
        self.clock.now = self.times[self.index]
        value = (self.index * 7) % 250
        self.index += 1
        return True, np.full((48, 64, 3), value, dtype=np.uint8)


def record(tmp: str, times, reported_fps, codec: str = "avc1", **kwargs):
    clock = _Clock()
    suffix = ".avi" if codec == "mjpg" else ".mp4"
    path = Path(tmp) / f"clip{suffix}"
    result = record_session(
        _Camera(times, clock), path,
        duration_s=kwargs.pop("duration_s", 1000.0), codec=codec, reported_fps=reported_fps,
        writer_factory=cv2.VideoWriter, fourcc=cv2.VideoWriter_fourcc,
        # avc1 on macOS; mp4v where the platform has no H.264 encoder (Linux pip
        # OpenCV). The rate measurement under test does not depend on the codec.
        codec_fallbacks=CODEC_FALLBACKS.get(codec, ()), reader_factory=cv2.VideoCapture,
        clock=clock, wall_clock=lambda: 0.0, max_consecutive_failures=3,
        # The fake camera is instantaneous; an unbounded queue keeps every frame.
        max_queue=0, **kwargs,
    )
    meta = json.loads(sidecar_paths(path)[1].read_text())
    if sys.platform == "darwin":
        assert meta["codec"] == codec, "macOS must keep the requested codec"
    assert meta["post_recording_decode"]["matches_frames_written"], meta["post_recording_decode"]
    return path, result, meta


class MeasurementUnitTests(unittest.TestCase):
    def test_slow_first_frame_is_excluded(self) -> None:
        times = [0.0] + regular(30, 30, start=0.23)
        self.assertAlmostEqual(30.0, measure_frame_rate(times), places=6)

    def test_too_few_or_implausible_samples(self) -> None:
        self.assertIsNone(measure_frame_rate([0.0, 0.033, 0.066]))
        self.assertIsNone(measure_frame_rate(regular(0.5, 8)))

    def test_container_rate_choice(self) -> None:
        self.assertEqual((29.84, "measured_capture_timestamps"), choose_container_fps(29.84, 15.0))
        self.assertEqual((15.0, "camera_reported_fallback"), choose_container_fps(None, 15.0))
        self.assertEqual((30.0, "default_30_fallback"), choose_container_fps(None, 0.0))


class MisreportingCameraTests(unittest.TestCase):
    def test_reports_15_delivers_30_container_plays_in_real_time(self) -> None:
        times = regular(30, PREROLL + 300)  # 2 s pre-roll + 10 s recording
        recorded = times[PREROLL:]
        with tempfile.TemporaryDirectory() as tmp:
            path, result, meta = record(tmp, times, reported_fps=15.0)
            self.assertEqual(15.0, meta["camera_reported_fps"])
            self.assertAlmostEqual(30.0, meta["calibration_measured_fps"], places=2)
            self.assertAlmostEqual(30.0, meta["container_fps"], places=2)
            self.assertEqual("measured_capture_timestamps", meta["container_fps_source"])
            self.assertEqual(PREROLL, meta["calibration_frames_discarded"])

            capture = cv2.VideoCapture(str(path))
            self.assertAlmostEqual(30.0, capture.get(cv2.CAP_PROP_FPS), delta=0.1)
            decoded = 0
            while capture.read()[0]:
                decoded += 1
            capture.release()
            self.assertEqual(0, result.recorder_dropped)
            self.assertEqual(300, decoded)

            # Players use the movie header: 300 frames must last ~10 s, not ~20 s.
            real = recorded[-1] - recorded[0] + 1 / 30
            self.assertAlmostEqual(real, mp4_duration_seconds(path), delta=0.02 * real)
            self.assertAlmostEqual(1.0, meta["container_to_capture_duration_ratio"], delta=0.02)

            self.assertEqual(0, meta["camera_frames_skipped_est_total"])
            self.assertEqual([], meta["long_gaps"])
            self.assertEqual(300, len(read_timestamps(path)))
            source = VideoSource(path)
            replayed = [source.read()[2] for _ in range(300)]
            source.release()
            self.assertEqual("sidecar", source.timestamp_source)
            np.testing.assert_allclose([t - recorded[0] for t in recorded], replayed, atol=1e-6)

    def test_preroll_frames_are_not_recorded(self) -> None:
        times = regular(30, PREROLL + 40)
        with tempfile.TemporaryDirectory() as tmp:
            path, result, _ = record(tmp, times, reported_fps=15.0)
            stamps = read_timestamps(path)
        self.assertEqual(40, result.frames_written)
        self.assertAlmostEqual(times[PREROLL], stamps[0])

    def test_calibration_stops_at_time_limit(self) -> None:
        times = regular(5, 40)  # slow camera: 3 s of pre-roll is only 16 frames
        with tempfile.TemporaryDirectory() as tmp:
            _, _, meta = record(tmp, times, reported_fps=30.0)
        self.assertEqual(16, meta["calibration_frames_discarded"])
        self.assertAlmostEqual(5.0, meta["container_fps"], places=2)

    def test_slow_start_and_jitter_do_not_distort_rate(self) -> None:
        rng = random.Random(5)
        times, t = [0.0], 0.23  # slow first frame, as measured on the real camera
        for _ in range(PREROLL + 299):
            times.append(t)
            t += (1 / 30) * rng.uniform(0.85, 1.15)
        with tempfile.TemporaryDirectory() as tmp:
            _, _, meta = record(tmp, times, reported_fps=15.0)
        self.assertAlmostEqual(30.0, meta["container_fps"], delta=0.3)  # within 1%
        self.assertEqual([], meta["long_gaps"])  # slow start stayed in the pre-roll

    def test_gap_estimates_use_measured_period_and_flag_ambiguity(self) -> None:
        times = regular(30, PREROLL + 60)
        times += [times[-1] + 3 / 30 + i / 30 for i in range(60)]
        with tempfile.TemporaryDirectory() as tmp:
            path, _, meta = record(tmp, times, reported_fps=15.0)
            with sidecar_paths(path)[0].open() as handle:
                rows = list(csv.DictReader(handle))
        # A 3-period gap at the real 30 fps is 2 frames, not 0 as a 15 fps report implies.
        self.assertEqual("2", rows[60]["camera_frames_skipped_est"])
        self.assertEqual(2, meta["camera_frames_skipped_est_total"])
        self.assertEqual(1, len(meta["long_gaps"]))
        gap = meta["long_gaps"][0]
        self.assertEqual({"capture_index": 60, "gap_s": 0.1, "periods": 3.0},
                         {k: gap[k] for k in ("capture_index", "gap_s", "periods")})
        self.assertEqual("camera_wait", gap["attributed_to"])
        self.assertIn("cannot distinguish", meta["skip_estimate_note"])

    def test_unusable_calibration_falls_back_and_says_so(self) -> None:
        times = regular(30, 10)
        with tempfile.TemporaryDirectory() as tmp:
            _, result, meta = record(tmp, times, reported_fps=15.0, calibration_frames=3)
            self.assertEqual("camera_reported_fallback", meta["container_fps_source"])
            self.assertEqual(15.0, meta["container_fps"])
            self.assertEqual(7, result.frames_written)
        with tempfile.TemporaryDirectory() as tmp:
            _, _, meta = record(tmp, times, reported_fps=None, calibration_frames=3)
            self.assertEqual("default_30_fallback", meta["container_fps_source"])

    def test_camera_ending_during_calibration_is_an_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(RuntimeError):
                record(tmp, regular(30, 20), reported_fps=15.0)

    def test_true_15_fps_camera_is_measured_as_15(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            _, _, meta = record(tmp, regular(15, PREROLL + 30), reported_fps=30.0)
        self.assertAlmostEqual(15.0, meta["container_fps"], places=2)

    def test_mjpg_container_also_uses_measured_rate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path, _, _ = record(tmp, regular(30, PREROLL + 60), reported_fps=15.0, codec="mjpg")
            capture = cv2.VideoCapture(str(path))
            fps = capture.get(cv2.CAP_PROP_FPS)
            capture.release()
        self.assertAlmostEqual(30.0, fps, delta=0.1)


if __name__ == "__main__":
    unittest.main()
