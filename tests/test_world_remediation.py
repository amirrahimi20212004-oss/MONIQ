"""SS-SPATIAL-002: regression tests for every finding of IVP-SPATIAL-001 (synthetic only).

Expected values are derived independently in this file (pinhole geometry, an
independent forward distortion model, closed-form crops), never by calling the
implementation to produce its own expected output.
"""

from __future__ import annotations

import ast
import dataclasses
import json
import math
import unittest
from pathlib import Path

from second_sight_core import EventDetector, RawDetection, TemporalConfig, TrackMemory

from second_sight_world import (CalibrationError, CalibrationUncertainty, CameraCalibration, DistortionDomainError,
                                FrameSize, ImageBox, SnapshotView, SpatialPerception, StreamTransform,
                                ValidationError, WorldConfig, WorldModelBuilder, WorldSnapshot, derive_relations,
                                validate_snapshot_dict)
from second_sight_world.relations import RelationConfig, pair_relations

from tests.world_support import calibration, det, perception, record, records, run

S = FrameSize(640, 480)
PROJECT = Path(__file__).resolve().parent.parent


# ---------------------------------------------------------------- independent references
def ref_angles(x, y, fx, fy, cx, cy):
    """Spherical azimuth/elevation and separable elevation, derived from the pinhole ray."""
    dx, dy = (x - cx) / fx, -(y - cy) / fy
    return (math.degrees(math.atan(dx)), math.degrees(math.atan2(dy, math.hypot(dx, 1.0))),
            math.degrees(math.atan(dy)))


def ref_forward(x, y, k):
    """Independent Brown-Conrady forward model (OpenCV convention)."""
    k1, k2, p1, p2, k3 = k
    r2 = x * x + y * y
    rad = 1 + k1 * r2 + k2 * r2 ** 2 + k3 * r2 ** 3
    return x * rad + 2 * p1 * x * y + p2 * (r2 + 2 * x * x), y * rad + p1 * (r2 + 2 * y * y) + 2 * p2 * x * y


def distorted(k, fx=400.0, w=640, h=480):
    return CameraCalibration(calibration_id="d", version=1, width=w, height=h, fx=fx, fy=fx, cx=w / 2, cy=h / 2,
                             source="synthetic", provenance="audit case", distortion=k)


def scene(n=2, frames=4, **kw):
    return run(perception(**kw), [[det(100 + 200 * k, tid=k + 1) for k in range(n)]] * frames)


# ===================================================================== P0: stale data (T3, T4, T10)
class StaleAccessTests(unittest.TestCase):
    """IVP T3: every stale access path found by the audit."""

    def setUp(self) -> None:
        self.snap = scene()[-1]
        self.late = self.snap.valid_until + 10.0

    def test_view_is_empty_after_expiry(self) -> None:
        view = self.snap.view(self.late)
        self.assertEqual(view.validity, "stale")
        self.assertEqual(view.objects, ())
        self.assertEqual(view.unconfirmed, ())
        self.assertEqual(view.relations(), ())
        with self.assertRaises(KeyError):
            view.get("bt:1")

    def test_removed_bypass_accessors_do_not_exist(self) -> None:
        for name in ("objects", "object", "current_objects", "relations", "rejected_inputs"):
            self.assertFalse(hasattr(self.snap, name), name)
        record_ = records(self.snap)[0]
        self.assertFalse(hasattr(record_, "is_current"))
        self.assertFalse(hasattr(record_.freshness, "status"))

    def test_serialised_records_never_claim_currency(self) -> None:
        d = self.snap.as_dict()
        self.assertNotIn("objects", d)
        self.assertEqual(d["evaluation"]["validity"], None)
        for r in d["records"]:
            self.assertNotIn("current", json.dumps(r["freshness"]))
        self.assertEqual(self.snap.as_dict(now=self.late)["evaluation"]["validity"], "stale")
        self.assertEqual(d["validity_at_build"], "current")
        self.assertIn("valid_until", d)

    def test_latest_snapshot_reference_is_also_time_checked(self) -> None:
        sp = perception()
        run(sp, [[det(320)]] * 4)
        self.assertEqual(sp.builder.latest.view(self.late).objects, ())

    def test_view_is_read_only(self) -> None:
        view = self.snap.view(self.snap.snapshot_time)
        with self.assertRaises(AttributeError):
            view._objects = ()  # type: ignore[misc]
        with self.assertRaises(AttributeError):
            view.objects = ()  # type: ignore[misc]

    def test_validity_boundaries(self) -> None:
        vu = self.snap.valid_until
        self.assertEqual(self.snap.view(vu).validity, "current")
        self.assertEqual(self.snap.view(vu + 1e-9).validity, "stale")
        self.assertEqual(self.snap.view(self.snap.snapshot_time - 1.0).validity, "invalid")
        self.assertEqual(self.snap.view(self.snap.snapshot_time - 0.001).validity, "current")  # within tolerance

    def test_invalid_and_unavailable_snapshots_fail_closed(self) -> None:
        sp = perception()
        run(sp, [[det(320)]] * 4)
        bad, _ = sp.step([det(320)], frame_time=0.1, frame_index=9, width=640, height=480)  # time backwards
        gone, _ = sp.step([], frame_time=0.5, frame_index=10, width=640, height=480, camera="disconnected")
        for snap in (bad, gone):
            v = snap.view(snap.snapshot_time)
            self.assertNotEqual(v.validity, "current")
            self.assertEqual((v.objects, v.unconfirmed, records(snap)), ((), (), ()))
            self.assertIsNone(snap.valid_until)


class UnconfirmedTests(unittest.TestCase):
    """IVP T4: tentative tracks are never presented as confirmed current objects."""

    def test_tentative_is_separate(self) -> None:
        snap = run(perception(), [[det(320)]])[-1]
        view = snap.view(snap.snapshot_time)
        self.assertEqual(view.objects, ())
        self.assertEqual([(o.lifecycle, o.confirmed, "tentative" in o.flags) for o in view.unconfirmed],
                         [("tentative", False, True)])
        with self.assertRaises(KeyError):
            view.get("bt:1")

    def test_confirmation_follows_core_rule(self) -> None:
        snaps = run(perception(), [[det(320)]] * 3)
        self.assertEqual([len(s.view(s.snapshot_time).objects) for s in snaps], [0, 0, 1])  # min_confirmations=3

    def test_relations_exclude_unconfirmed_unless_asked(self) -> None:
        sp = perception()
        run(sp, [[det(100, tid=1)]] * 3)
        snap = run(sp, [[det(100, tid=1), det(500, tid=2)]], start=3)[-1]
        view = snap.view(snap.snapshot_time)
        self.assertEqual(view.relations(), ())
        self.assertTrue(view.relations(include_unconfirmed=True))


class DroppedObjectTests(unittest.TestCase):
    """IVP T10: an object that cannot be represented degrades the snapshot, with a structured diagnostic."""

    def test_box_with_no_overlap_degrades_and_view_is_empty(self) -> None:
        snaps = run(perception(), [[det(320, tid=1), RawDetection("cup", 0.9, (700, 10, 760, 60), 2)]] * 4)
        snap = snaps[-1]
        self.assertEqual(snap.health.validity, "degraded")
        self.assertEqual(snap.view(snap.snapshot_time).objects, ())
        excluded = [d for d in snap.diagnostics if d.kind == "object_excluded"]
        self.assertEqual([d.subject for d in excluded], ["bt:2"])

    def test_frame_size_shrink_with_old_track_degrades(self) -> None:
        sp = perception(cal=None)
        run(sp, [[RawDetection("cup", 0.8, (1000, 600, 1100, 700), 1)]] * 4, width=1280, height=960)
        snap, _ = sp.step([], frame_time=0.4, frame_index=4, width=640, height=480)
        self.assertEqual(snap.health.validity, "degraded")
        self.assertIn("object_excluded", [d.kind for d in snap.diagnostics])


# ===================================================================== P0: distortion (M8, M9, M10, U9)
class DistortionTests(unittest.TestCase):
    AUDIT_REFUSED = [(-0.2, 0, 0, 0, 0), (-0.3, 0, 0, 0, 0), (-0.9, 0, 0, 0, 0), (-2.0, 1.0, 0, 0, 0),
                     (-0.5, 0, 0, 0, 0)]

    def test_exact_audit_cases_are_refused_with_structured_errors(self) -> None:
        for k in self.AUDIT_REFUSED:
            with self.subTest(k=k), self.assertRaises(DistortionDomainError) as ctx:
                distorted(k)
            self.assertEqual(ctx.exception.reason, "outside_invertible_domain")
            self.assertIsNotNone(ctx.exception.pixel)

    def test_no_zero_division_escapes(self) -> None:
        for k in self.AUDIT_REFUSED + [(-1e3, 0, 0, 0, 0), (5, -9, 0, 0, 0)]:
            try:
                distorted(k)
            except CalibrationError:
                pass  # structured refusal (DistortionDomainError is a CalibrationError)

    def test_large_tangential_terms_are_refused(self) -> None:
        with self.assertRaises(DistortionDomainError) as ctx:
            distorted((0, 0, 0.2, 0, 0))
        self.assertEqual(ctx.exception.reason, "tangential_unsupported")

    def test_accepted_models_invert_exactly_with_no_reversal(self) -> None:
        cases = [((-0.1, 0, 0, 0, 0), 400.0), ((-0.2, 0, 0, 0, 0), 554.256), ((-0.2, 0.05, 0, 0, 0), 400.0),
                 ((0.3, 0.1, 0.001, 0.001, 0), 400.0), ((9.9, 0, 0, 0, 0), 400.0)]
        for k, fx in cases:
            cal = distorted(k, fx=fx)
            for x in range(0, 641, 40):
                for y in range(0, 481, 40):
                    a = cal.pixel_to_angle(x, y, S)
                    dx, dy = math.tan(math.radians(a.azimuth_deg)), None
                    # reconstruct the undistorted point from the reported angles and re-distort independently
                    el = math.radians(a.elevation_deg)
                    dy = math.tan(el) * math.hypot(dx, 1.0)
                    xd, yd = ref_forward(dx, -dy, k)
                    with self.subTest(k=k, px=(x, y)):
                        self.assertAlmostEqual(xd * fx + 320, x, places=6)
                        self.assertAlmostEqual(yd * fx + 240, y, places=6)
                        if x != 320:
                            self.assertEqual(math.copysign(1, a.azimuth_deg), math.copysign(1, x - 320))

    def test_distortion_uncertainty_is_unknown_not_fabricated(self) -> None:
        cal = CameraCalibration(calibration_id="d", version=1, width=640, height=480, fx=554.256, fy=554.256,
                                cx=320, cy=240, source="synthetic", provenance="p", distortion=(-0.1, 0, 0, 0, 0),
                                uncertainty=CalibrationUncertainty(5, 3, "synthetic"))
        a = cal.pixel_to_angle(100, 100, S, pixel_bound_px=2.0)
        self.assertFalse(a.uncertainty_known)
        self.assertIn("distortion", a.uncertainty_method)

    def test_builder_never_silently_uses_a_bad_distortion(self) -> None:
        with self.assertRaises(CalibrationError):
            WorldModelBuilder(calibration=distorted((-0.3, 0, 0, 0, 0)))


# ===================================================================== P1: calibration integrity (C4, P5, M7, M5)
class CalibrationIntegrityTests(unittest.TestCase):
    def test_snapshot_calibration_record_is_immutable(self) -> None:
        snap = scene()[-1]
        with self.assertRaises(dataclasses.FrozenInstanceError):
            snap.calibration.ref = "tampered"  # type: ignore[misc]
        with self.assertRaises(TypeError):
            snap.calibration["ref"] = "tampered"  # type: ignore[index]

    def test_calibration_attribute_cannot_be_swapped(self) -> None:
        builder = WorldModelBuilder(calibration=calibration())
        with self.assertRaises(AttributeError):
            builder.calibration = calibration(hfov=90)  # type: ignore[misc]

    def test_explicit_change_is_recorded_in_the_next_snapshot(self) -> None:
        sp = perception()
        run(sp, [[det(320)]] * 3)
        new = calibration(hfov=90, cid="syn-cam-2")
        sp.builder.set_calibration(new, reason="lens changed")
        snap = run(sp, [[det(320)]], start=3)[-1]
        changes = [d for d in snap.diagnostics if d.kind == "calibration_changed"]
        self.assertEqual(len(changes), 1)
        self.assertIn("syn-cam@v1", changes[0].detail)
        self.assertIn("syn-cam-2@v1", changes[0].detail)
        self.assertEqual(snap.calibration.ref, "syn-cam-2@v1")
        later = run(sp, [[det(320)]], start=4)[-1]
        self.assertNotIn("calibration_changed", [d.kind for d in later.diagnostics])  # reported once
        with self.assertRaises(CalibrationError):
            sp.builder.set_calibration(new, reason=" ")

    def test_tampering_behind_the_api_is_detected(self) -> None:
        sp = perception()
        run(sp, [[det(320)]] * 3)
        sp.builder._calibration = calibration(hfov=90)  # bypass set_calibration
        snap = run(sp, [[det(320)]], start=3)[-1]
        self.assertEqual(snap.health.calibration, "invalid")
        self.assertTrue(all(o.direction is None for o in records(snap)))
        sp.builder._calibration = {"not": "a calibration"}
        snap = run(sp, [[det(320)]], start=4)[-1]
        self.assertEqual(snap.health.calibration, "invalid")

    def test_identity_collision_is_refused(self) -> None:
        builder = WorldModelBuilder(calibration=calibration(hfov=60))
        with self.assertRaises(CalibrationError):
            builder.set_calibration(calibration(hfov=61), reason="same id and version, different parameters")

    def test_crop_is_not_a_resize(self) -> None:
        full = calibration(1920, 1080, 78.0, bounded=False)
        crop = full.transformed(StreamTransform("crop", 960, 540, x0=480, y0=270, evidence="test: centre crop"))
        resize = full.transformed(StreamTransform("resize", 960, 540, evidence="test: half-size stream"))
        self.assertNotEqual(crop.ref, resize.ref)
        # independent: a crop keeps the focal length, so the crop's right edge is at atan(480 / fx)
        expected_crop_edge = math.degrees(math.atan(480 / full.fx))
        self.assertAlmostEqual(crop.pixel_to_angle(960, 270, FrameSize(960, 540)).azimuth_deg, expected_crop_edge)
        self.assertAlmostEqual(resize.pixel_to_angle(960, 270, FrameSize(960, 540)).azimuth_deg, 39.0)
        self.assertAlmostEqual(crop.hfov_deg, 2 * expected_crop_edge)
        with self.assertRaises(CalibrationError):
            full.transformed(StreamTransform("crop", 960, 540, x0=1500, y0=0, evidence="x"))  # exceeds image
        with self.assertRaises(CalibrationError):
            StreamTransform("resize", 960, 540, evidence=" ")  # evidence required
        self.assertFalse(hasattr(full, "scaled_to"))

    def test_undeclared_size_change_withholds_directions(self) -> None:
        snap = run(perception(cal=calibration(1920, 1080, 78.0)), [[det(320)]] * 4)[-1]
        self.assertEqual(snap.health.calibration, "mismatch")
        self.assertTrue(all(o.direction_status == "calibration_mismatch" for o in records(snap)))

    def test_opencv_principal_point_convention(self) -> None:
        cal = CameraCalibration.from_opencv(calibration_id="ocv", version=1, width=640, height=480,
                                            camera_matrix=[[554.0, 0, 319.5], [0, 554.0, 239.5], [0, 0, 1]],
                                            dist_coeffs=(0, 0, 0, 0), source="synthetic", provenance="p")
        self.assertEqual((cal.cx, cal.cy), (320.0, 240.0))
        self.assertAlmostEqual(cal.pixel_to_angle(320, 240, S).azimuth_deg, 0.0)

    def test_implausible_pixel_aspect_is_refused(self) -> None:
        with self.assertRaises(CalibrationError):
            CameraCalibration(calibration_id="v", version=1, width=640, height=480, fx=500, fy=500000, cx=320,
                              cy=240, source="synthetic", provenance="p")


# ===================================================================== P1: angle conventions (M2, U5, U6)
class ConventionTests(unittest.TestCase):
    def test_spherical_elevation_matches_independent_reference(self) -> None:
        for (w, h, hf, vf) in ((640, 480, 60, 45), (1920, 1080, 78, None), (4000, 10, 60, None), (320, 240, 100, 80)):
            cal = calibration(w, h, hf, vf, bounded=False)
            for x, y in ((0, 0), (w, 0), (w / 2, 0), (0, h / 2), (w * 0.3, h * 0.7)):
                a = cal.pixel_to_angle(x, y, FrameSize(w, h))
                az, el_s, _ = ref_angles(x, y, cal.fx, cal.fy, cal.cx, cal.cy)
                self.assertAlmostEqual(a.azimuth_deg, az, places=9)
                self.assertAlmostEqual(a.elevation_deg, el_s, places=9)

    def test_documented_difference_from_separable_convention(self) -> None:
        cal = calibration(640, 480, 60, 45, bounded=False)
        corner = cal.pixel_to_angle(0, 0, S)
        _, el_s, el_t = ref_angles(0, 0, cal.fx, cal.fy, cal.cx, cal.cy)
        self.assertAlmostEqual(el_t, 22.5)                       # separable: equals vfov / 2
        self.assertAlmostEqual(corner.elevation_deg, el_s)        # spherical: smaller off-centre
        self.assertAlmostEqual(corner.elevation_deg, 19.7339, places=3)
        top_centre = cal.pixel_to_angle(320, 0, S)
        self.assertAlmostEqual(top_centre.elevation_deg, 22.5)    # the conventions agree on the centre column
        self.assertIn("spherical", corner.as_dict()["convention"])

    def test_extent_uncertainty_is_stated(self) -> None:
        extent = calibration().box_extent(ImageBox(10, 10, 50, 50, S)).as_dict()
        self.assertEqual(extent["uncertainty"], "unknown")
        self.assertIn("convention", extent)

    def test_zero_width_bounds_say_they_exclude_quantisation(self) -> None:
        cal = CameraCalibration.from_fov(calibration_id="z", version=1, width=640, height=480, hfov_deg=60,
                                         source="synthetic", provenance="p",
                                         uncertainty=CalibrationUncertainty(0, 0, "exact"))
        self.assertIn("excludes pixel quantisation", cal.pixel_to_angle(100, 100, S, 0.0).uncertainty_method)
        self.assertNotIn("quantisation", cal.pixel_to_angle(100, 100, S, 0.5).uncertainty_method)

    def test_closed_form_bounds_cover_parameter_combinations(self) -> None:
        cal = calibration()
        x, y, p = 480.0, 120.0, 2.0
        a = cal.pixel_to_angle(x, y, S, pixel_bound_px=p)
        f, c = cal.uncertainty.focal_px, cal.uncertainty.principal_point_px
        for fx in (cal.fx - f, cal.fx + f):
            for fy in (cal.fy - f, cal.fy + f):
                for cx in (cal.cx - c, cal.cx + c):
                    for cy in (cal.cy - c, cal.cy + c):
                        for px in (x - p, x + p):
                            for py in (y - p, y + p):
                                az, el, _ = ref_angles(px, py, fx, fy, cx, cy)
                                self.assertTrue(a.azimuth_interval.low - 1e-9 <= az <= a.azimuth_interval.high + 1e-9)
                                self.assertTrue(a.elevation_interval.low - 1e-9 <= el
                                                <= a.elevation_interval.high + 1e-9)


# ===================================================================== P1: adapter parity (I3, I4)
def _core_trace(frames, width=640, height=480):
    memory, detector = TrackMemory(), EventDetector()
    out = []
    for i, dets in enumerate(frames):
        result = memory.update(dets, i * 0.1, i, width, height)
        out.append(([e.to_dict() for e in detector.process(memory, result)], memory.describe(i * 0.1)))
    return out


def _adapter_trace(frames, width=640, height=480):
    sp = perception()
    out = []
    for i, dets in enumerate(frames):
        _, events = sp.step(dets, frame_time=i * 0.1, frame_index=i, width=width, height=height)
        out.append(([e.to_dict() for e in events], sp.memory.describe(i * 0.1)))
    return out


class AdapterParityTests(unittest.TestCase):
    """Differential: identical synthetic sequences through the bare core and through the adapter."""

    CASES = {
        "out_of_frame": [[RawDetection("cup", 0.8, (600, 100, 645, 150), 1)]] * 6,
        "far_out_of_frame": [[RawDetection("cup", 0.8, (700, 100, 760, 150), 1)]] * 6,
        "exact_duplicate": [[RawDetection("cup", 0.8, (100, 100, 150, 150), 1)] * 2] * 6,
        "conflicting_ids": [[RawDetection("cup", 0.8, (0, 0, 50, 50), 3), RawDetection("dog", 0.7, (400, 300, 450, 350), 3)]] * 6,
        "nan_and_zero_area": [[RawDetection("cup", float("nan"), (0, 0, 9, 9), 1), RawDetection("cup", 0.5, (5, 5, 5, 9), 2),
                               RawDetection("cup", 0.9, (100, 100, 150, 150), 4)]] * 6,
        "no_identity": [[RawDetection("cup", 0.8, (100 + 3 * i, 100, 150 + 3 * i, 150), None)] for i in range(8)],
        "float_tracker_id": [[RawDetection("cup", 0.8, (100, 100, 150, 150), 1.0)]] * 6,
        "bool_confidence": [[RawDetection("cup", True, (100, 100, 150, 150), 1)]] * 6,
        "camera_motion": [[RawDetection("a", 0.8, (100 + 30 * i, 100, 150 + 30 * i, 150), 1),
                           RawDetection("b", 0.8, (300 + 30 * i, 300, 350 + 30 * i, 350), 2)] for i in range(8)],
        "appear_disappear": [[det(320)]] * 4 + [[]] * 12 + [[det(320)]] * 4,
        "empty": [[]] * 5,
    }

    def test_events_and_memory_identical_to_the_bare_core(self) -> None:
        for name, frames in self.CASES.items():
            with self.subTest(case=name):
                self.assertEqual(_adapter_trace(frames), _core_trace(frames))

    def test_differences_that_remain_are_documented_refusals(self) -> None:
        # non-detection objects would make TrackMemory raise; the adapter refuses them instead (reported)
        with self.assertRaises(AttributeError):
            TrackMemory().update(["not a detection"], 0.0, 0, 640, 480)
        snap, _ = perception().step(["not a detection"], frame_time=0.0, frame_index=0, width=640, height=480)
        self.assertEqual([d.kind for d in snap.diagnostics], ["input_rejected"])

    def test_every_input_issue_is_reported(self) -> None:
        frames = self.CASES["nan_and_zero_area"][:1] + [[RawDetection("cup", 0.8, (600, 1, 700, 9), 9)] * 2]
        snaps = run(perception(), frames)
        kinds = [(d.kind, d.subject) for s in snaps for d in s.diagnostics if d.kind.startswith("input")]
        self.assertIn(("input_dropped_by_core", "input[0]"), kinds)
        self.assertIn(("input_dropped_by_core", "input[1]"), kinds)
        self.assertIn(("input_out_of_frame", "input[0]"), kinds)
        self.assertIn(("input_duplicate", "input[1]"), kinds)


# ===================================================================== P2: identity (T11)
class IdentityTests(unittest.TestCase):
    def test_entity_survives_adoption(self) -> None:
        sp = perception()
        snaps = run(sp, [[det(320, tid=None)]] * 4 + [[det(322, tid=7)]] * 3)
        entities = {o.entity_id for s in snaps for o in records(s)}
        self.assertEqual(entities, {"fb:1"})
        final = records(snaps[-1])[0]
        self.assertEqual((final.object_id, final.tracking_id, final.entity_id), ("bt:7", "bt:7", "fb:1"))
        self.assertIn("identity_adopted", final.flags)
        self.assertEqual(snaps[-1].view(snaps[-1].snapshot_time).get("fb:1").object_id, "bt:7")

    def test_ambiguous_adoption_does_not_fabricate_continuity(self) -> None:
        a, b, c = (100, 100, 200, 200), (140, 100, 240, 200), (120, 100, 220, 200)
        frames = [[RawDetection("cup", 0.9, a, None), RawDetection("cup", 0.8, b, None)]] * 3
        frames += [[RawDetection("cup", 0.9, c, 5)]]
        snap = run(perception(), frames)[-1]
        self.assertIn("ambiguous_adoption", " ".join(d.detail for d in snap.diagnostics))
        new = record(snap, "bt:5")
        self.assertEqual(new.entity_id, "bt:5")
        self.assertNotIn("identity_adopted", new.flags)

    def test_entity_map_does_not_leak_after_removal(self) -> None:
        sp = perception()
        run(sp, [[det(320, tid=None)]] * 4 + [[det(322, tid=7)]] * 2 + [[]] * 80)
        self.assertEqual(sp.builder._entities, {})


# ===================================================================== P2: relations on demand (X1-X5)
class RelationOnDemandTests(unittest.TestCase):
    def test_build_computes_no_relations(self) -> None:
        snap = scene(n=3)[-1]
        self.assertNotIn("relations", snap.content_dict())

    def test_semantics_identical_to_exhaustive_pairwise(self) -> None:
        snap = run(perception(), [[det(30 + 55 * k, cy=60 + 70 * (k % 3), w=40, h=40, tid=k) for k in range(10)]] * 4)[-1]
        view = snap.view(snap.snapshot_time)
        objs = view.objects
        cfg = RelationConfig()
        expected = sorted((r.kind, r.subject_id, r.object_id) for a in objs for b in objs if a is not b
                          for r in pair_relations(a.entity_id, a.box, b.entity_id, b.box, cfg))
        got = sorted((r.kind, r.subject_id, r.object_id) for r in view.relations() if r.kind != "between")
        self.assertEqual(got, expected)

    def test_selective_and_per_object_queries_are_subsets(self) -> None:
        snap = run(perception(), [[det(30 + 60 * k, tid=k, w=40, h=40) for k in range(8)]] * 4)[-1]
        view = snap.view(snap.snapshot_time)
        everything = set(view.relations())
        target = view.objects[3].entity_id
        of_target = view.relations_of(target)
        self.assertTrue(set(of_target) <= everything)
        self.assertTrue(all(target in (r.subject_id, r.object_id) for r in of_target))
        among = [o.entity_id for o in view.objects[:3]]
        self.assertTrue(set(view.relations(among=among)) <= everything)
        self.assertEqual({r.kind for r in view.relations(kinds=["left_of"])}, {"left_of"})
        with self.assertRaises(ValidationError):
            view.relations(kinds=["in_front_of"])  # physical relations are never produced

    def test_relation_queries_are_cached_and_deterministic(self) -> None:
        snap = scene(n=4)[-1]
        view = snap.view(snap.snapshot_time)
        self.assertIs(view.relations(), view.relations())
        other = scene(n=4)[-1].view(snap.snapshot_time)
        self.assertEqual([r.as_dict() for r in view.relations()], [r.as_dict() for r in other.relations()])

    def test_benchmark_does_not_trace_memory_while_timing(self) -> None:
        tree = ast.parse((PROJECT / "benchmarks" / "bench_world.py").read_text())
        timed = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == "time_builds")
        calls = {ast.unparse(c.func) for c in ast.walk(timed) if isinstance(c, ast.Call)}
        self.assertFalse(any("tracemalloc" in c for c in calls), calls)


# ===================================================================== determinism, serialisation, schema
class SerialisationTests(unittest.TestCase):
    def test_round_trip_validates_and_digest_is_stable(self) -> None:
        snap = scene(n=3, centre_bound_px=2.0)[-1]
        d = snap.as_dict(now=snap.snapshot_time)
        validate_snapshot_dict(json.loads(json.dumps(d)))
        self.assertEqual(snap.digest, scene(n=3, centre_bound_px=2.0)[-1].digest)
        self.assertEqual(snap.as_dict()["snapshot_id"], d["snapshot_id"])  # evaluation time is not in the id

    def test_validator_refuses_currency_claims_and_bad_validity(self) -> None:
        snap = scene()[-1]
        d = snap.as_dict()
        d["records"][0]["freshness"]["status"] = "current"
        with self.assertRaises(ValidationError):
            validate_snapshot_dict(d)
        d = snap.as_dict()
        d["validity_at_build"] = "stale"
        with self.assertRaises(ValidationError):
            validate_snapshot_dict(d)

    def test_snapshot_view_type(self) -> None:
        snap = scene()[-1]
        self.assertIsInstance(snap.view(snap.snapshot_time), SnapshotView)
        self.assertIsInstance(snap, WorldSnapshot)


if __name__ == "__main__":
    unittest.main()
