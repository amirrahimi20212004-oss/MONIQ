"""SS-SPATIAL-001 (E, F, G): integrity, failure injection and compatibility with the existing core (synthetic)."""

from __future__ import annotations

import copy
import dataclasses
import unittest

from second_sight_core import EventType, RawDetection, SpeechPolicy, TrackMemory

from second_sight_world import (CalibrationError, FrameSize, SpatialPerception, ValidationError, WorldConfig,
                                WorldModelBuilder, inspect_detections)
from second_sight_world.builder import observation_digest

from tests.helpers import Sim
from tests.world_support import record, records, rel, unassessed, calibration, det, perception, run

SIZE = FrameSize(640, 480)
SCENE = [[det(100, tid=1), det(500, cy=120, tid=2, label="cup", conf=0.6)]] * 6


class IntegrityTests(unittest.TestCase):
    def test_deterministic_output(self) -> None:
        a = [s.as_dict() for s in run(perception(centre_bound_px=2.0), SCENE)]
        b = [s.as_dict() for s in run(perception(centre_bound_px=2.0), SCENE)]
        self.assertEqual(a, b)
        self.assertNotEqual(run(perception(max_frame_age_s=0.5), SCENE)[-1].digest,
                            run(perception(), SCENE)[-1].digest)  # config is part of the content

    def test_provenance_preserved_verbatim(self) -> None:
        sp = perception()
        snap = run(sp, SCENE)[-1]
        for obj in records(snap):
            record = sp.memory.records[obj.object_id]
            last = record.last_observation
            p = obj.provenance
            self.assertEqual(p.source, "second_sight_core.TrackMemory")
            self.assertEqual((p.raw_label, p.raw_confidence, p.raw_bbox, p.frame_index),
                             (last.label, last.confidence, tuple(last.bbox), last.frame_index))
            self.assertEqual(p.observation_digest, observation_digest(record.track_id, last))
            self.assertEqual(p.calibration_ref, "syn-cam@v1")

    def test_builder_does_not_modify_memory(self) -> None:
        memory = TrackMemory()
        for i in range(4):
            result = memory.update([det(100, tid=1), det(400, tid=2)], i * 0.1, i, 640, 480)
        before = copy.deepcopy(memory.describe(0.3))
        histories = {k: list(r.history) for k, r in memory.records.items()}
        WorldModelBuilder(calibration=calibration()).build(memory, result, now=0.3, frame_size=SIZE)
        self.assertEqual(memory.describe(0.3), before)
        self.assertEqual({k: list(r.history) for k, r in memory.records.items()}, histories)

    def test_snapshots_are_immutable(self) -> None:
        snap = run(perception(), SCENE)[-1]
        with self.assertRaises(dataclasses.FrozenInstanceError):
            records(snap)[0].category = "sofa"  # type: ignore[misc]
        with self.assertRaises(dataclasses.FrozenInstanceError):
            snap.health = None  # type: ignore[misc]
        self.assertIsInstance(records(snap), tuple)
        d = snap.as_dict()
        d["records"].clear()
        self.assertEqual(len(records(snap)), 2)  # serialised copies are independent

    def test_sequence_increases_and_is_outside_the_digest(self) -> None:
        snaps = run(perception(), SCENE)
        self.assertEqual([s.sequence for s in snaps], list(range(1, 7)))
        self.assertNotIn("sequence", snaps[0].content_dict())

    def test_multiple_objects_and_empty_scene(self) -> None:
        snap = run(perception(), [[det(20 + 40 * k, tid=k, w=20, h=20) for k in range(15)]] * 4)[-1]
        self.assertEqual(len(records(snap)), 15)
        empty = run(perception(), [[]] * 3)[-1]
        self.assertEqual(empty.health.validity, "current")
        self.assertEqual(records(empty), ())
        self.assertEqual(rel(empty), ())

    def test_depth_and_size_remain_unknown(self) -> None:
        for obj in records(run(perception(), SCENE)[-1]):
            d = obj.as_dict()
            self.assertEqual(d["depth"]["basis"], "unknown")
            self.assertIsNone(d["depth"]["value"])
            self.assertIsNone(d["position_3d"])
            self.assertTrue(all(x["basis"] == "unknown" for x in d["dimensions"]))
            self.assertEqual(d["motion_image"]["frame"], "image")

    def test_invalid_input_rejection(self) -> None:
        """SS-SPATIAL-002: RawDetections reach TrackMemory unchanged (as in the original pipeline) and are
        reported; malformed dicts and non-detections are refused and not passed on."""
        raw = [
            RawDetection("chair", 0.9, (10, 10, 50, 50), 1),
            {"label": "cup", "bbox": (1, 1, 5, 5)},                          # missing confidence
            {"label": "cup", "confidence": 1.4, "bbox": (1, 1, 5, 5)},       # out of range
            {"label": "", "confidence": 0.5, "bbox": (1, 1, 5, 5)},          # empty label
            {"label": "cup", "confidence": 0.5, "bbox": (1, 1, 5)},          # three numbers
            {"label": "cup", "confidence": 0.5, "bbox": (1, 1, float("inf"), 5)},
            {"label": "cup", "confidence": 0.5, "bbox": (1, 1, 5, 5), "tracker_id": "7"},
            {"label": "cup", "confidence": 0.5, "bbox": (1, 1, 5, 5), "score": 1},
            "not a detection",
            RawDetection("cup", 0.5, (5, 5, 5, 9), 2),                       # no area: core drops it
            RawDetection("cup", 0.5, (600, 1, 700, 9), 3),                   # past the edge: core keeps it
        ]
        passed, diags = inspect_detections(raw, SIZE)
        self.assertEqual(passed, [raw[0], raw[9], raw[10]])
        self.assertIs(passed[0], raw[0])  # passed on unchanged
        kinds = [(d.subject, d.kind) for d in diags]
        self.assertEqual(kinds[:8], [(f"input[{i}]", "input_rejected") for i in range(1, 9)])
        self.assertIn(("input[9]", "input_dropped_by_core"), kinds)
        self.assertIn(("input[10]", "input_out_of_frame"), kinds)
        self.assertIn("missing confidence", diags[0].detail)


class FailureInjectionTests(unittest.TestCase):
    def test_camera_loss(self) -> None:
        sp = perception()
        run(sp, SCENE)
        snap, events = sp.step([], frame_time=0.6, frame_index=6, width=640, height=480, camera="disconnected")
        self.assertEqual(snap.health.validity, "unavailable")
        self.assertEqual(records(snap), ())
        self.assertEqual(snap.view(0.6).objects, ())
        self.assertEqual(events, [])

    def test_unknown_camera_state_is_not_current(self) -> None:
        sp = perception()
        run(sp, SCENE[:3])
        snap, _ = sp.step(SCENE[0], frame_time=0.3, frame_index=3, width=640, height=480, camera="unknown")
        self.assertEqual(snap.health.validity, "stale")

    def test_calibration_failure_modes(self) -> None:
        with self.assertRaises(CalibrationError):
            WorldModelBuilder(calibration={"hfov": 60})  # not a calibration object
        snap = run(perception(cal=calibration(1280, 960)), SCENE)[-1]  # wrong resolution
        self.assertEqual(snap.health.calibration, "mismatch")
        self.assertTrue(all(o.direction is None and o.direction_status == "calibration_mismatch"
                            for o in records(snap)))
        snap = run(perception(cal=None), SCENE)[-1]
        self.assertEqual(snap.health.calibration, "none")
        self.assertTrue(all(o.direction_status == "no_calibration" for o in records(snap)))
        self.assertEqual(snap.health.validity, "current")  # image-frame information is still current

    def test_malformed_detector_output(self) -> None:
        snap = run(perception(), [None])[-1]
        self.assertEqual([(d.kind, d.detail) for d in snap.diagnostics],
                         [("input_rejected", "detector produced no output object (None)")])
        snap = run(perception(), [[{"garbage": True}, det(320)]])[-1]
        self.assertEqual(len(records(snap)), 1)
        self.assertEqual(snap.diagnostics[0].subject, "input[0]")

    def test_missing_object_identity(self) -> None:
        snap = run(perception(), [[det(320, tid=None)]] * 4)[-1]
        obj = records(snap)[0]
        self.assertTrue(obj.object_id.startswith("fb:"))
        self.assertIsNone(obj.tracking_id)
        self.assertIn("no_tracker_identity", obj.flags)

    def test_clock_inconsistency(self) -> None:
        sp = perception()
        run(sp, SCENE[:3])
        snap, _ = sp.step(SCENE[0], frame_time=0.3, frame_index=3, width=640, height=480, now=0.1)
        self.assertEqual(snap.health.validity, "invalid")
        self.assertIn("clock inconsistency", snap.health.reasons[0])
        snap, _ = sp.step(SCENE[0], frame_time=0.4, frame_index=4, width=640, height=480, now=float("nan"))
        self.assertEqual(snap.health.validity, "invalid")

    def test_invalid_frame_size_and_config(self) -> None:
        snap, _ = perception().step([], frame_time=0.0, frame_index=0, width=0, height=480)
        self.assertEqual(snap.health.validity, "unavailable")
        with self.assertRaises(ValidationError):
            WorldConfig(max_frame_age_s=-1)
        with self.assertRaises(ValidationError):
            WorldConfig(validity_window_s=0)


class CompatibilityTests(unittest.TestCase):
    def test_events_and_speech_unchanged_by_the_adapter(self) -> None:
        """The adapter runs TrackMemory and EventDetector exactly as the existing Sim/Pipeline order does."""
        frames = [[det(100 + 20 * i, tid=1)] for i in range(25)] + [[]] * 10
        sim = Sim()
        sp = perception()
        adapter_events = []
        for i, dets in enumerate(frames):
            sim.step(dets, i * 0.1)
            _, events = sp.step(dets, frame_time=i * 0.1, frame_index=i, width=640, height=480)
            adapter_events.extend(events)
        self.assertEqual([e.to_dict() for e in adapter_events], [e.to_dict() for e in sim.events])
        policy = SpeechPolicy()
        self.assertEqual([r.message for r in (policy.consider(e) for e in adapter_events) if r],
                         [r.message for r in sim.speech])
        self.assertIn(EventType.APPEARED, {e.type for e in adapter_events})

    def test_region_thirds_agree_with_azimuth_sign(self) -> None:
        snap = run(perception(), [[det(60, tid=1), det(320, tid=2), det(580, tid=3)]] * 4)[-1]
        memory_regions = {o.object_id: o.provenance for o in records(snap)}
        self.assertLess(record(snap, "bt:1").direction.azimuth_deg, -10)
        self.assertAlmostEqual(record(snap, "bt:2").direction.azimuth_deg, 0.0)
        self.assertGreater(record(snap, "bt:3").direction.azimuth_deg, 10)
        self.assertEqual(len(memory_regions), 3)

    def test_existing_integration_type(self) -> None:
        self.assertIsInstance(perception(), SpatialPerception)


if __name__ == "__main__":
    unittest.main()
