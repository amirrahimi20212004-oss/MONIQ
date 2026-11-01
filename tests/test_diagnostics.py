"""SS-002 instrumentation: trace, probe, recorder, replay timestamps, tools."""

from __future__ import annotations

import contextlib
import csv
import io
import json
import tempfile
import time
import unittest
from pathlib import Path

import cv2
import numpy as np

from second_sight_diag.probe import UltralyticsProbe
from second_sight_diag.recorder import read_timestamps, record_session, sidecar_paths
from second_sight_diag.scenes import SCENES
from second_sight_diag.trace import FrameClock, StageStats, StageTimer, TraceWriter, read_trace
from second_sight_v03 import VideoSource, parse_args, run

PROJECT_DIR = Path(__file__).resolve().parent.parent
MODEL = PROJECT_DIR / "yolo11n.pt"
IMAGE = PROJECT_DIR / "camera1.jpg"


class FrameClockTests(unittest.TestCase):
    def test_gap_and_skipped_frames_are_estimated_from_nominal_rate(self) -> None:
        clock = FrameClock(30.0)
        self.assertEqual({"gap_s": None, "camera_frames_skipped_est": None}, clock.tick(0.0))
        self.assertEqual(0, clock.tick(1 / 30)["camera_frames_skipped_est"])
        tick = clock.tick(1 / 30 + 0.1)  # three camera periods
        self.assertAlmostEqual(0.1, tick["gap_s"])
        self.assertEqual(2, tick["camera_frames_skipped_est"])

    def test_implausible_camera_rate_gives_no_estimate(self) -> None:
        for fps in (None, 0.0, 1000.0):
            clock = FrameClock(fps)
            clock.tick(0.0)
            self.assertIsNone(clock.tick(0.5)["camera_frames_skipped_est"])

    def test_backwards_time_is_reported_not_estimated(self) -> None:
        clock = FrameClock(30.0)
        clock.tick(1.0)
        tick = clock.tick(0.5)
        self.assertEqual(-0.5, tick["gap_s"])
        self.assertIsNone(tick["camera_frames_skipped_est"])


class TraceWriterTests(unittest.TestCase):
    def test_lines_stats_and_overwrite_protection(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "t.jsonl"
            writer = TraceWriter(path)
            writer.start(a=1)
            stats = StageStats()
            for ms in (1.0, 2.0, 3.0):
                timer = StageTimer()
                timer.add("inference", ms / 1000)
                stats.add(timer)
                writer.frame(timing_ms=timer.as_ms())
            writer.end(**{"stage_ms": stats.summary()})
            writer.close()
            lines = read_trace(path)
            self.assertEqual(["run_start", "frame", "frame", "frame", "run_end"], [l["kind"] for l in lines])
            self.assertEqual(3, lines[-1]["frames_traced"])
            self.assertEqual(2.0, lines[-1]["stage_ms"]["inference"]["median_ms"])
            with self.assertRaises(FileExistsError):
                TraceWriter(path)
            with self.assertRaises(ValueError):
                writer.frame()


# ------------------------------------------------------------------ probe fakes
class _Boxes:
    def __init__(self, rows) -> None:
        arr = np.array(rows, dtype=np.float32).reshape(-1, 6)
        self.xyxy, self.conf, self.cls = arr[:, :4], arr[:, 4], arr[:, 5]

    def __len__(self) -> int:
        return len(self.cls)


class _Result:
    names = {0: "person", 67: "cell phone"}

    def __init__(self, rows) -> None:
        self.boxes = _Boxes(rows)


class _Tracker:
    def __init__(self) -> None:
        self.tracked_stracks, self.lost_stracks, self.frame_id = [], [], 0

    def update(self, det, img=None, **kwargs):
        self.frame_id += 1
        return self.output


class _Args:
    mode = "track"


class _Predictor:
    def __init__(self, rows) -> None:
        self.args = _Args()
        self.results = [_Result(rows)]
        self.trackers = [_Tracker()]


class _Model:
    def __init__(self) -> None:
        self.callbacks: dict[str, list] = {"on_predict_postprocess_end": []}
        self.predictor = None

    def add_callback(self, event, func) -> None:
        self.callbacks[event].append(func)


class ProbeUnitTests(unittest.TestCase):
    def test_captures_detector_input_and_tracker_output_unchanged(self) -> None:
        model, probe = _Model(), UltralyticsProbe()
        probe.attach(model)
        predictor = _Predictor([[10, 10, 50, 90, 0.61, 0], [60, 60, 80, 80, 0.57, 67]])
        tracker = predictor.trackers[0]
        tracker.output = np.array([[11, 10, 51, 90, 7, 0.61, 0, 0]], dtype=np.float32)
        model.callbacks["on_predict_postprocess_end"][0](predictor)
        returned = tracker.update(predictor.results[0].boxes)
        self.assertIs(tracker.output, returned)  # exact object passed through

        seen = probe.take()
        self.assertEqual(2, len(seen["detector"]))
        self.assertEqual("cell phone", seen["detector"][1]["label"])
        self.assertEqual(0.57, seen["detector"][1]["conf"])
        self.assertEqual(
            {"track_id": 7, "det_index": 0, "cls": 0, "label": "person", "conf": 0.61,
             "bbox": [11.0, 10.0, 51.0, 90.0]},
            seen["tracker_outputs"][0],
        )
        self.assertEqual(1, seen["tracker_state"]["frame_id"])
        # Cleared after take(): a frame with no callback reports nothing.
        self.assertFalse(probe.take()["available"])

    def test_wraps_tracker_only_once(self) -> None:
        model, probe = _Model(), UltralyticsProbe()
        probe.attach(model)
        predictor = _Predictor([])
        predictor.trackers[0].output = np.zeros((0, 8))
        callback = model.callbacks["on_predict_postprocess_end"][0]
        callback(predictor)
        wrapped = predictor.trackers[0].update
        callback(predictor)
        self.assertIs(wrapped, predictor.trackers[0].update)

    def test_ignores_non_tracking_predictions(self) -> None:
        model, probe = _Model(), UltralyticsProbe()
        probe.attach(model)
        predictor = _Predictor([[1, 1, 2, 2, 0.9, 0]])
        predictor.args.mode = "predict"
        model.callbacks["on_predict_postprocess_end"][0](predictor)
        self.assertFalse(probe.take()["available"])

    def test_refuses_to_attach_after_tracking_started(self) -> None:
        model = _Model()
        model.predictor = _Predictor([])
        with self.assertRaises(RuntimeError):
            UltralyticsProbe().attach(model)


def _moving_frames() -> list[np.ndarray]:
    image = cv2.imread(str(IMAGE))
    frames = []
    for step in range(14):
        shift = step * 12
        frame = np.zeros_like(image)
        frame[:, shift:] = image[:, : image.shape[1] - shift]
        if step in (6, 7):
            frame[:] = 0  # empty frames: tracker sees no detections
        frames.append(frame)
    return frames


@unittest.skipUnless(MODEL.exists() and IMAGE.exists(), "needs local yolo11n.pt and camera1.jpg")
class ProbeEquivalenceTests(unittest.TestCase):
    """Tracking output must be identical with and without the probe."""

    def test_real_ultralytics_outputs_identical(self) -> None:
        from ultralytics import YOLO

        frames = _moving_frames()
        kwargs = dict(persist=True, verbose=False, conf=0.25, tracker="bytetrack.yaml",
                      imgsz=640, max_det=10)
        plain = YOLO(str(MODEL))
        probed = YOLO(str(MODEL))
        probe = UltralyticsProbe()
        probe.attach(probed)

        detections_seen = 0
        for frame in frames:
            a = plain.track(frame, **kwargs)[0].boxes
            b = probed.track(frame, **kwargs)[0].boxes
            observed = probe.take()
            np.testing.assert_array_equal(a.data.cpu().numpy(), b.data.cpu().numpy())
            ids_a = None if a.id is None else a.id.cpu().numpy().tolist()
            ids_b = None if b.id is None else b.id.cpu().numpy().tolist()
            self.assertEqual(ids_a, ids_b)
            self.assertTrue(observed["available"])
            detections_seen += len(observed["detector"])
            if ids_b is not None:
                self.assertEqual(sorted(ids_b), sorted(o["track_id"] for o in observed["tracker_outputs"]))
        self.assertGreater(detections_seen, 0, "test footage produced no detections")


# ------------------------------------------------------------- run loop + trace
class _UBox:
    def __init__(self, cls, conf, xyxy, tid=None) -> None:
        self.cls, self.conf, self.xyxy = [cls], [conf], [xyxy]
        self.id = [tid] if tid is not None else None


class _UResult:
    def __init__(self, boxes) -> None:
        self.boxes, self.names = boxes, {0: "cup"}


class _FakeTrackModel:
    names = {0: "cup"}

    def __init__(self) -> None:
        self.calls = 0

    def track(self, frame, **kwargs):
        x = 100 + self.calls * 8
        self.calls += 1
        return [_UResult([_UBox(0, 0.85, [x, 200, x + 60, 260], 1)])]


class _FakeSource:
    finite = True
    nominal_fps = 10.0
    timestamp_source = "fake"

    def __init__(self, frames: int) -> None:
        self.frames, self.count, self.source_frame = frames, 0, None

    def read(self):
        self.source_frame = self.count
        if self.count >= self.frames:
            return False, None, 0.0
        self.count += 1
        t = self.count * 0.1 + (0.5 if self.count > 10 else 0.0)  # one 0.6 s gap
        return True, np.zeros((480, 640, 3), dtype=np.uint8), t

    def release(self) -> None:
        pass


class RunTraceTests(unittest.TestCase):
    def _run(self, *extra: str) -> tuple[int, str]:
        args = parse_args(["--no-audio", "--no-display", "--quiet", *extra])
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = run(args, model=_FakeTrackModel(), source=_FakeSource(20))
        return code, out.getvalue()

    def test_trace_contents(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            code, output = self._run("--trace", "--trace-dir", tmp)
            self.assertEqual(0, code)
            traces = list(Path(tmp).glob("trace-*.jsonl"))
            self.assertEqual(1, len(traces))
            lines = read_trace(traces[0])
        frames = [l for l in lines if l["kind"] == "frame"]
        self.assertEqual("run_start", lines[0]["kind"])
        self.assertEqual("run_end", lines[-1]["kind"])
        self.assertEqual(20, len(frames))
        self.assertEqual(0.55, lines[0]["detector_conf_before_tracker"])
        self.assertIn("test double", lines[0]["probe"])
        self.assertEqual({"read", "inference", "extract", "pipeline", "loop"}, set(frames[1]["timing_ms"]))
        self.assertIsNone(frames[0]["gap_s"])
        self.assertAlmostEqual(0.6, frames[10]["gap_s"])
        self.assertEqual(5, frames[10]["camera_frames_skipped_est"])
        self.assertEqual(1, frames[3]["consumed"][0]["tracker_id"])
        self.assertFalse(frames[3]["passthrough_without_ids"])
        self.assertFalse(frames[3]["detector_available"])
        appeared = [f for f in frames if any(e["type"] == "appeared" for e in f["events"])]
        self.assertEqual(1, len(appeared))
        self.assertEqual(["cup on your left"], appeared[0]["speech"])
        self.assertEqual("active", frames[-1]["records"][0]["state"])
        self.assertEqual(20, lines[-1]["frames"])
        self.assertIn("Trace written to", output)

    def test_tracing_does_not_change_events_or_speech(self) -> None:
        def summary(text: str) -> list[str]:
            return [l for l in text.splitlines() if l.startswith(("events:", "speech requests:", "frames processed:"))]

        _, plain = self._run()
        with tempfile.TemporaryDirectory() as tmp:
            _, traced = self._run("--trace", "--trace-dir", tmp)
        self.assertEqual(summary(plain), summary(traced))
        self.assertEqual(3, len(summary(plain)))


# --------------------------------------------------------------------- recorder
class _FakeCamera:
    """Yields frames at given capture times from a fake clock."""

    def __init__(self, times, clock, fail_after=None, size=(48, 64)) -> None:
        self.times, self.clock, self.index = list(times), clock, 0
        self.fail_after, self.size = fail_after, size

    def read(self):
        if self.fail_after is not None and self.index >= self.fail_after:
            return False, None
        if self.index >= len(self.times):
            return False, None
        self.clock.now = self.times[self.index]
        frame = np.full((*self.size, 3), self.index % 255, dtype=np.uint8)
        self.index += 1
        return True, frame


class _Clock:
    now = 0.0

    def __call__(self) -> float:
        return self.now


class _SlowWriter:
    def __init__(self, *args) -> None:
        self.written = 0

    def isOpened(self) -> bool:
        return True

    def write(self, frame) -> None:
        time.sleep(0.05)
        self.written += 1

    def release(self) -> None:
        pass


class RecorderTests(unittest.TestCase):
    def _record(self, tmp, times, **kwargs):
        clock = _Clock()
        camera = _FakeCamera(times, clock, fail_after=kwargs.pop("fail_after", None))
        options = dict(
            duration_s=10.0, codec="mp4v", reported_fps=30.0,
            writer_factory=cv2.VideoWriter, fourcc=cv2.VideoWriter_fourcc,
            clock=clock, wall_clock=lambda: 1.7e9,
            calibration_frames=0,  # these tests cover recording, not calibration
        )
        options.update(kwargs)
        path = Path(tmp) / "S1" / "S1-rep1-test.mp4"
        return path, record_session(camera, path, **options)

    def test_records_every_frame_with_timestamps_gaps_and_markers(self) -> None:
        times = [i / 30 for i in range(10)] + [10 / 30 + 0.1 + i / 30 for i in range(10)]
        keys = {3: "1", 12: "2"}
        calls = {"n": 0}

        def preview(frame, elapsed):
            key = keys.get(calls["n"])
            calls["n"] += 1
            return key

        with tempfile.TemporaryDirectory() as tmp:
            path, result = self._record(tmp, times, preview=preview, fail_after=None,
                                        metadata={"scene_id": "S1"})
            self.assertEqual(20, result.frames_captured)
            self.assertEqual(20, result.frames_written)
            self.assertEqual(0, result.recorder_dropped)
            self.assertEqual("camera_failure", result.stopped_by)
            timestamps_path, meta_path = sidecar_paths(path)
            with timestamps_path.open() as handle:
                rows = list(csv.DictReader(handle))
            self.assertEqual(20, len(rows))
            self.assertEqual(list(range(20)), [int(r["video_frame"]) for r in rows])
            self.assertEqual("3", rows[10]["camera_frames_skipped_est"])
            self.assertEqual(["1", "2"], [rows[3]["marker"], rows[12]["marker"]])
            stamps = read_timestamps(path)
            self.assertEqual(sorted(stamps), stamps)
            self.assertAlmostEqual(times[-1], stamps[-1], places=5)
            meta = json.loads(meta_path.read_text())
            self.assertEqual("S1", meta["scene_id"])
            self.assertEqual([64, 48], meta["frame_size"])
            self.assertEqual(3, meta["camera_frames_skipped_est_total"])
            self.assertEqual(2, len(meta["markers"]))
            capture = cv2.VideoCapture(str(path))
            decoded = 0
            while capture.read()[0]:
                decoded += 1
            capture.release()
            self.assertEqual(20, decoded)

    def test_duration_and_user_stop(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            _, result = self._record(tmp, [i / 30 for i in range(100)], duration_s=1.0)
            self.assertEqual("duration", result.stopped_by)
            self.assertEqual(31, result.frames_captured)
        with tempfile.TemporaryDirectory() as tmp:
            _, result = self._record(tmp, [i / 30 for i in range(100)],
                                     preview=lambda f, e: "q" if e > 0.2 else None)
            self.assertEqual("user", result.stopped_by)

    def test_writer_backlog_is_counted_not_hidden(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path, result = self._record(
                tmp, [i / 30 for i in range(10)], writer_factory=_SlowWriter, max_queue=1,
            )
            self.assertGreater(result.recorder_dropped, 0)
            self.assertEqual(10, result.frames_written + result.recorder_dropped)
            with sidecar_paths(path)[0].open() as handle:
                rows = list(csv.DictReader(handle))
            self.assertEqual(result.recorder_dropped, sum(r["video_frame"] == "-1" for r in rows))
            self.assertEqual(result.frames_written, len(read_timestamps(path)))

    def test_refuses_overwrite_and_bad_codec(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path, _ = self._record(tmp, [0.0, 0.1])
            with self.assertRaises(FileExistsError):
                self._record(tmp, [0.0, 0.1])
            with self.assertRaises(ValueError):
                self._record(tmp, [0.0], codec="mjpg")  # .mp4 name with an .avi codec

    def test_camera_without_frames_fails_cleanly(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(RuntimeError):
                self._record(tmp, [], max_consecutive_failures=3)


class ReplaySidecarTests(unittest.TestCase):
    def _video(self, tmp: str, frames: int) -> Path:
        path = Path(tmp) / "clip.mp4"
        writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), 30, (64, 48))
        for i in range(frames):
            writer.write(np.full((48, 64, 3), i, dtype=np.uint8))
        writer.release()
        return path

    def test_sidecar_timestamps_drive_replay(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = self._video(tmp, 5)
            stamps = [100.0, 100.04, 100.30, 100.33, 100.37]
            with sidecar_paths(path)[0].open("w", newline="") as handle:
                writer = csv.writer(handle)
                writer.writerow(["capture_index", "video_frame", "capture_monotonic"])
                writer.writerow([0, 0, stamps[0]])
                writer.writerow([1, -1, 100.02])  # dropped by recorder: not in video
                for i, t in enumerate(stamps[1:], start=1):
                    writer.writerow([i + 1, i, t])
            source = VideoSource(path)
            seen = [source.read()[2] for _ in range(5)]
            source.release()
        self.assertEqual("sidecar", source.timestamp_source)
        np.testing.assert_allclose([t - 100.0 for t in stamps], seen, atol=1e-9)

    def test_clip_without_sidecar_uses_container_time(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            source = VideoSource(self._video(tmp, 3))
            ok, _, t = source.read()
            source.release()
        self.assertTrue(ok)
        self.assertEqual("container", source.timestamp_source)


class ToolTests(unittest.TestCase):
    def test_scene_catalogue(self) -> None:
        self.assertEqual([f"S{i}" for i in range(1, 11)], list(SCENES))
        for scene in SCENES.values():
            self.assertTrue(scene.steps)
            self.assertTrue(all(key.isdigit() for key in scene.markers))
            self.assertGreaterEqual(scene.seconds, 30)

    def test_record_session_cli_lists_and_validates(self) -> None:
        import tools.record_session as tool

        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(0, tool.main(["--list"]))
        self.assertIn("S10", out.getvalue())
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            tool.main(["--scene", "S1"])

    def test_detect_trace_records_all_detections(self) -> None:
        import tools.detect_trace as tool

        class Boxes:
            cls = np.array([0.0, 0.0])
            conf = np.array([0.12, 0.61])
            xyxy = np.array([[1, 2, 3, 4], [5, 6, 7, 8]], dtype=float)

        class Model:
            names = {0: "person"}

            def predict(self, frame, **kwargs):
                self.kwargs = kwargs
                return [type("R", (), {"boxes": Boxes()})()]

        with tempfile.TemporaryDirectory() as tmp:
            path = ReplaySidecarTests()._video(tmp, 4)
            writer = TraceWriter(Path(tmp) / "d.jsonl")
            model = Model()
            frames = tool.run(path, model, writer, 0.05, 640, 50)
            writer.close()
            lines = read_trace(Path(tmp) / "d.jsonl")
        self.assertEqual(4, frames)
        self.assertEqual(0.05, model.kwargs["conf"])
        self.assertEqual([0.12, 0.61], [d["conf"] for d in lines[0]["detections"]])
        self.assertIsNone(lines[0]["timestamp"])


if __name__ == "__main__":
    unittest.main()
