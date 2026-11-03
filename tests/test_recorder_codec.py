"""Codec probing, cross-platform fallback and the metadata that records them.

The "H.264 unavailable" case is simulated on every platform by a writer factory
that refuses the avc1 fourcc, so the fallback path is exercised on macOS too and
the real-encoder path is exercised wherever the suite runs.
"""

from __future__ import annotations

import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path

import cv2
import numpy as np

from second_sight_diag.recorder import (
    CODEC_FALLBACKS,
    CODECS,
    probe_codec,
    read_timestamps,
    record_session,
    select_codec,
    sidecar_paths,
)

AVC1 = cv2.VideoWriter_fourcc(*"avc1")


class _Closed:
    def isOpened(self) -> bool:
        return False

    def write(self, frame) -> None:  # pragma: no cover - never called
        raise AssertionError("write on a closed writer")

    def release(self) -> None:
        pass


def no_h264(path, code, fps, size):
    """cv2.VideoWriter as it behaves with pip OpenCV on Linux: no H.264 encoder."""
    if code == AVC1:
        return _Closed()
    return cv2.VideoWriter(path, code, fps, size)


class _Clock:
    now = 0.0

    def __call__(self) -> float:
        return self.now


class _Camera:
    def __init__(self, count: int, clock: _Clock, fps: float = 30.0) -> None:
        self.count, self.clock, self.fps, self.index = count, clock, fps, 0

    def read(self):
        if self.index >= self.count:
            return False, None
        self.clock.now = self.index / self.fps
        value = (self.index * 9) % 250
        self.index += 1
        return True, np.full((48, 64, 3), value, dtype=np.uint8)


def record(tmp, *, frames=40, codec="avc1", writer_factory=no_h264, **kwargs):
    clock = _Clock()
    path = Path(tmp) / f"clip{CODECS[codec]}"
    result = record_session(
        _Camera(frames, clock), path,
        duration_s=1e9, codec=codec, reported_fps=30.0,
        writer_factory=writer_factory, fourcc=cv2.VideoWriter_fourcc,
        reader_factory=kwargs.pop("reader_factory", cv2.VideoCapture),
        clock=clock, wall_clock=lambda: 0.0, max_queue=0,
        calibration_frames=kwargs.pop("calibration_frames", 0),
        max_consecutive_failures=2, **kwargs,
    )
    return path, result, json.loads(sidecar_paths(path)[1].read_text())


def probe(codec="mp4v", **kwargs):
    options = dict(writer_factory=cv2.VideoWriter, fourcc=cv2.VideoWriter_fourcc,
                   reader_factory=cv2.VideoCapture, fps=30.0, size=(48, 64))
    options.update(kwargs)
    return probe_codec(codec, **options)


class _ListReader:
    """A decoder that returns a prepared list of frames."""

    def __init__(self, frames) -> None:
        self.frames = list(frames)

    def read(self):
        return (True, self.frames.pop(0)) if self.frames else (False, None)

    def release(self) -> None:
        pass


def _frames(values, shape=(48, 64, 3)):
    return [np.full(shape, v, dtype=np.uint8) for v in values]


class ProbeTests(unittest.TestCase):
    def test_working_codec_writes_and_decodes_in_order(self) -> None:
        report = probe("mp4v")
        self.assertTrue(report["ok"], report)
        self.assertTrue(report["writer_opened"])
        self.assertTrue(report["decode_checked"])
        self.assertEqual(10, report["frames_written"])
        self.assertEqual(10, report["frames_decoded"])
        self.assertTrue(report["size_ok"])
        self.assertTrue(report["order_ok"])
        self.assertIsNone(report["error"])

    def test_mjpg_probe_uses_avi_and_decodes(self) -> None:
        self.assertTrue(probe("mjpg")["ok"])

    def test_writer_that_does_not_open_fails(self) -> None:
        report = probe("avc1", writer_factory=no_h264)
        self.assertFalse(report["ok"])
        self.assertFalse(report["writer_opened"])
        self.assertEqual("writer did not open", report["error"])

    def test_writer_that_raises_fails_without_propagating(self) -> None:
        def boom(*args):
            raise cv2.error("encoder missing")

        report = probe(writer_factory=boom)
        self.assertFalse(report["ok"])
        self.assertIn("writer raised", report["error"])

    def test_reordered_frames_fail_the_order_check(self) -> None:
        values = [20 + 20 * i for i in range(10)]
        values[3], values[4] = values[4], values[3]
        report = probe(reader_factory=lambda path: _ListReader(_frames(values)))
        self.assertFalse(report["order_ok"])
        self.assertFalse(report["ok"])

    def test_missing_frames_fail(self) -> None:
        values = [20 + 20 * i for i in range(8)]
        report = probe(reader_factory=lambda path: _ListReader(_frames(values)))
        self.assertEqual(8, report["frames_decoded"])
        self.assertFalse(report["ok"])

    def test_wrong_decoded_size_fails(self) -> None:
        values = [20 + 20 * i for i in range(10)]
        report = probe(reader_factory=lambda path: _ListReader(_frames(values, (24, 32, 3))))
        self.assertFalse(report["size_ok"])
        self.assertFalse(report["ok"])

    def test_without_reader_only_writing_is_verified(self) -> None:
        report = probe(reader_factory=None)
        self.assertTrue(report["ok"])
        self.assertFalse(report["decode_checked"])
        self.assertIsNone(report["frames_decoded"])

    def test_probe_writes_nothing_outside_a_temporary_directory(self) -> None:
        seen = []

        def spy(path, *args):
            seen.append(Path(path))
            return cv2.VideoWriter(path, *args)

        probe(writer_factory=spy)
        self.assertEqual(1, len(seen))
        self.assertTrue(seen[0].name.startswith("probe"))
        self.assertFalse(seen[0].exists())  # temporary directory already removed


class SelectionTests(unittest.TestCase):
    def options(self, **kwargs):
        options = dict(writer_factory=cv2.VideoWriter, fourcc=cv2.VideoWriter_fourcc,
                       reader_factory=cv2.VideoCapture, fps=30.0, size=(48, 64))
        options.update(kwargs)
        return options

    def test_requested_codec_is_kept_when_it_works(self) -> None:
        codec, attempts = select_codec("mp4v", (), **self.options())
        self.assertEqual("mp4v", codec)
        self.assertEqual(["mp4v"], [a["codec"] for a in attempts])

    def test_falls_back_to_mp4v_when_h264_is_unavailable(self) -> None:
        codec, attempts = select_codec("avc1", ("mp4v",), **self.options(writer_factory=no_h264))
        self.assertEqual("mp4v", codec)
        self.assertEqual([False, True], [a["ok"] for a in attempts])

    def test_no_working_codec_raises_with_every_attempt(self) -> None:
        with self.assertRaises(RuntimeError) as caught:
            select_codec("avc1", ("mp4v",),
                         **self.options(writer_factory=lambda *a: _Closed()))
        self.assertIn("avc1: writer did not open", str(caught.exception))
        self.assertIn("mp4v: writer did not open", str(caught.exception))

    def test_fallback_table_never_changes_the_container(self) -> None:
        for codec, fallbacks in CODEC_FALLBACKS.items():
            for fallback in fallbacks:
                self.assertEqual(CODECS[codec], CODECS[fallback])

    def test_real_encoder_on_this_platform(self) -> None:
        codec, attempts = select_codec("avc1", CODEC_FALLBACKS["avc1"], **self.options())
        self.assertIn(codec, ("avc1", "mp4v"))
        if sys.platform == "darwin":
            # macOS behaviour is preserved: H.264 is available and is used.
            self.assertEqual("avc1", codec)
            self.assertEqual(1, len(attempts))


class RecordingFallbackTests(unittest.TestCase):
    def test_fallback_recording_metadata_and_timestamps(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path, result, meta = record(tmp, codec_fallbacks=("mp4v",),
                                        metadata={"scene_id": "S1"})
            self.assertEqual(".mp4", path.suffix)
            self.assertEqual("mp4v", meta["codec"])
            self.assertEqual("avc1", meta["codec_requested"])
            self.assertTrue(meta["codec_fallback_used"])
            self.assertEqual(["mp4v"], meta["codec_fallbacks_allowed"])
            self.assertEqual(["avc1", "mp4v"], [a["codec"] for a in meta["codec_probe"]])
            self.assertIn("not scientifically interchangeable", meta["codec_equivalence_note"])
            self.assertEqual({"system", "machine", "platform", "python"},
                             set(meta["recording_platform"]))
            self.assertEqual("S1", meta["scene_id"])
            self.assertEqual({"frames_decoded": 40, "matches_frames_written": True},
                             meta["post_recording_decode"])
            # Timestamp sidecar and frame order are unaffected by the codec.
            with sidecar_paths(path)[0].open() as handle:
                rows = list(csv.DictReader(handle))
            self.assertEqual(list(range(40)), [int(r["video_frame"]) for r in rows])
            stamps = read_timestamps(path)
            self.assertEqual(sorted(stamps), stamps)
            np.testing.assert_allclose([i / 30 for i in range(40)], stamps, atol=1e-6)
            capture = cv2.VideoCapture(str(path))
            means = []
            while True:
                ok, frame = capture.read()
                if not ok:
                    break
                means.append(frame.mean())
            capture.release()
            np.testing.assert_allclose([(i * 9) % 250 for i in range(40)], means, atol=12)
            self.assertEqual(40, result.frames_written)
            # Only the recording and its two sidecars are written next to it.
            self.assertEqual(sorted([path.name, *(p.name for p in sidecar_paths(path))]),
                             sorted(p.name for p in Path(tmp).iterdir()))

    def test_no_fallback_means_no_files_and_a_clear_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(RuntimeError) as caught:
                record(tmp)
            self.assertIn("no usable video codec", str(caught.exception))
            self.assertEqual([], list(Path(tmp).iterdir()))

    def test_codec_is_never_substituted_after_recording_starts(self) -> None:
        calls = []

        def probe_ok_then_fail(path, code, fps, size):
            calls.append((Path(path).name, code))
            if Path(path).name.startswith("probe"):
                # The avc1 probe passes on every platform: mp4v stands in for
                # the encoder, so this test does not depend on H.264 support.
                return cv2.VideoWriter(path, cv2.VideoWriter_fourcc(*"mp4v"), fps, size)
            return _Closed()  # the real recording writer fails to open

        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(RuntimeError) as caught:
                record(tmp, writer_factory=probe_ok_then_fail, codec_fallbacks=("mp4v",))
        self.assertIn("cannot open video writer for codec avc1", str(caught.exception))
        real = [code for name, code in calls if not name.startswith("probe")]
        self.assertEqual([AVC1], real)  # no second codec tried for the real file

    def test_fallback_that_changes_container_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                record(tmp, codec_fallbacks=("mjpg",))
            with self.assertRaises(ValueError):
                record(tmp, codec_fallbacks=("h265",))

    def test_probe_uses_the_calibrated_frame_size(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            _, _, meta = record(tmp, frames=120, calibration_frames=60,
                                writer_factory=cv2.VideoWriter,
                                codec_fallbacks=CODEC_FALLBACKS["avc1"])
        self.assertEqual([64, 48], meta["codec_probe"][-1]["probe_size"])
        self.assertEqual(30.0, meta["container_fps"])

    def test_without_reader_metadata_says_decode_was_not_checked(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            _, _, meta = record(tmp, codec="mp4v", writer_factory=cv2.VideoWriter,
                                reader_factory=None)
        self.assertIsNone(meta["post_recording_decode"])
        self.assertFalse(meta["codec_probe"][0]["decode_checked"])
        self.assertFalse(meta["codec_fallback_used"])


if __name__ == "__main__":
    unittest.main()
