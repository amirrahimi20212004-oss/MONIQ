"""SS-SPATIAL-001 (B): coordinate frames, calibration and pixel-to-angle conversion (synthetic)."""

from __future__ import annotations

import math
import unittest

from second_sight_world import (AngularPosition, CalibrationError, StreamTransform, CalibrationUncertainty, CameraCalibration,
                                CoordinateFrameError, Frame, FrameSize, ImageBox, Interval, ValidationError)
from second_sight_world.coords import to_normalised

from tests.world_support import H, W, calibration

SIZE = FrameSize(W, H)


class NormalisedTests(unittest.TestCase):
    def test_image_to_normalised(self) -> None:
        self.assertEqual(to_normalised(0, 0, SIZE), (0.0, 0.0))
        self.assertEqual(to_normalised(320, 240, SIZE), (0.5, 0.5))
        self.assertEqual(to_normalised(640, 480, SIZE), (1.0, 1.0))
        box = ImageBox(64, 48, 128, 96, SIZE).normalised()
        self.assertEqual((box.u1, box.v1, box.u2, box.v2), (0.1, 0.1, 0.2, 0.2))
        self.assertIs(box.frame, Frame.NORMALISED)

    def test_points_outside_frame_are_refused(self) -> None:
        for x, y in ((-1, 0), (641, 0), (0, 481), (float("nan"), 0)):
            with self.assertRaises(ValidationError):
                to_normalised(x, y, SIZE)

    def test_marginal_detector_overshoot_is_clipped_and_flagged_large_is_refused(self) -> None:
        box = ImageBox.from_detector((-0.6, 10, 50, 480.8), SIZE)
        self.assertTrue(box.clipped)
        self.assertEqual((box.x1, box.y2), (0.0, 480.0))
        self.assertFalse(ImageBox.from_detector((1, 1, 50, 50), SIZE).clipped)
        # SS-SPATIAL-002: the core accepts boxes past the edge, so they are clipped AND flagged with the overshoot;
        # only a box with no overlap with the frame is refused.
        far = ImageBox.from_detector((-5, 10, 50, 50), SIZE)
        self.assertTrue(far.clipped)
        self.assertEqual(far.overshoot_px, 5.0)
        with self.assertRaises(ValidationError):
            ImageBox.from_detector((700, 10, 750, 50), SIZE)
        with self.assertRaises(ValidationError):
            ImageBox(10, 10, 10, 20, SIZE)  # zero width

    def test_frames_cannot_be_mixed(self) -> None:
        with self.assertRaises(CoordinateFrameError):
            ImageBox(1, 1, 5, 5, SIZE, frame=Frame.NORMALISED)


class CalibrationTests(unittest.TestCase):
    def test_centre_maps_to_zero_and_edges_to_half_fov(self) -> None:
        cal = calibration(hfov=60.0, vfov=45.0)
        centre = cal.pixel_to_angle(320, 240, SIZE)
        self.assertAlmostEqual(centre.azimuth_deg, 0.0)
        self.assertAlmostEqual(centre.elevation_deg, 0.0)
        self.assertAlmostEqual(cal.pixel_to_angle(640, 240, SIZE).azimuth_deg, 30.0, places=9)
        self.assertAlmostEqual(cal.pixel_to_angle(0, 240, SIZE).azimuth_deg, -30.0, places=9)
        self.assertAlmostEqual(cal.pixel_to_angle(320, 0, SIZE).elevation_deg, 22.5, places=9)   # top = up
        self.assertAlmostEqual(cal.pixel_to_angle(320, 480, SIZE).elevation_deg, -22.5, places=9)
        self.assertAlmostEqual(cal.hfov_deg, 60.0, places=9)
        self.assertAlmostEqual(cal.vfov_deg, 45.0, places=9)

    def test_sign_conventions_right_is_positive_up_is_positive(self) -> None:
        cal = calibration()
        a = cal.pixel_to_angle(500, 100, SIZE)
        self.assertGreater(a.azimuth_deg, 0)
        self.assertGreater(a.elevation_deg, 0)
        b = cal.pixel_to_angle(100, 400, SIZE)
        self.assertLess(b.azimuth_deg, 0)
        self.assertLess(b.elevation_deg, 0)

    def test_matches_closed_form_pinhole(self) -> None:
        cal = calibration(hfov=70.0)
        for x in (0, 100, 319, 320, 321, 600, 640):
            expected = math.degrees(math.atan((x - cal.cx) / cal.fx))
            self.assertAlmostEqual(cal.pixel_to_angle(x, 240, SIZE).azimuth_deg, expected, places=9)

    def test_different_resolutions_and_fields_of_view(self) -> None:
        for width, height, hfov in ((640, 480, 60), (1920, 1080, 78), (320, 240, 100), (1280, 720, 120)):
            cal = calibration(width, height, hfov)
            size = FrameSize(width, height)
            self.assertAlmostEqual(cal.pixel_to_angle(width, height / 2, size).azimuth_deg, hfov / 2, places=9)
            self.assertAlmostEqual(cal.pixel_to_angle(width * 0.75, height / 2, size).azimuth_deg,
                                   math.degrees(math.atan(0.5 * math.tan(math.radians(hfov / 2)))), places=9)

    def test_square_pixel_assumption_is_recorded(self) -> None:
        self.assertIn("square pixels assumed (vfov derived from hfov)", calibration().notes)
        self.assertNotIn("square pixels assumed (vfov derived from hfov)", calibration(vfov=45).notes)

    def test_resolution_mismatch_is_refused_and_scaling_is_explicit(self) -> None:
        cal = calibration()
        with self.assertRaises(CalibrationError):
            cal.pixel_to_angle(10, 10, FrameSize(1280, 960))
        scaled = cal.transformed(StreamTransform("resize", 1280, 960, evidence="test: uniform 2x resize"))
        self.assertAlmostEqual(scaled.pixel_to_angle(1280, 480, FrameSize(1280, 960)).azimuth_deg, 30.0, places=9)
        with self.assertRaises(CalibrationError):
            cal.transformed(StreamTransform("resize", 1280, 720, evidence="x"))  # aspect change is not a resize

    def test_invalid_calibrations_are_refused(self) -> None:
        bad = [dict(hfov_deg=0), dict(hfov_deg=180), dict(hfov_deg=float("nan")), dict(width=0),
               dict(source="guessed"), dict(provenance=" "), dict(version=0)]
        for override in bad:
            kwargs = dict(calibration_id="c", version=1, width=640, height=480, hfov_deg=60, source="synthetic",
                          provenance="p")
            kwargs.update(override)
            with self.subTest(override=override), self.assertRaises(CalibrationError):
                CameraCalibration.from_fov(**kwargs)
        with self.assertRaises(CalibrationError):
            CameraCalibration(calibration_id="c", version=1, width=640, height=480, fx=500, fy=500, cx=700, cy=240,
                              source="synthetic", provenance="p")
        with self.assertRaises(CalibrationError):
            CameraCalibration(calibration_id="c", version=1, width=640, height=480, fx=500, fy=500, cx=320, cy=240,
                              source="synthetic", provenance="p", distortion=(0.1, 0, 0, 0))

    def test_round_trip_and_digest(self) -> None:
        cal = calibration()
        again = CameraCalibration.from_dict(cal.as_dict())
        self.assertEqual(again, cal)
        self.assertEqual(again.digest, cal.digest)
        self.assertNotEqual(calibration(hfov=61).digest, cal.digest)


class UncertaintyTests(unittest.TestCase):
    def test_unknown_calibration_uncertainty_gives_unknown_angle_uncertainty(self) -> None:
        a = calibration(bounded=False).pixel_to_angle(100, 100, SIZE, pixel_bound_px=2.0)
        self.assertIsNone(a.azimuth_interval)
        self.assertFalse(a.uncertainty_known)
        self.assertEqual(a.as_dict()["uncertainty"], "unknown")
        b = calibration().pixel_to_angle(100, 100, SIZE)  # no pixel bound given
        self.assertFalse(b.uncertainty_known)

    def test_bounded_interval_contains_every_parameter_combination(self) -> None:
        cal = calibration()
        x, y, p = 480.0, 120.0, 2.0
        a = cal.pixel_to_angle(x, y, SIZE, pixel_bound_px=p)
        f, c = cal.uncertainty.focal_px, cal.uncertainty.principal_point_px
        for fx in (cal.fx - f, cal.fx, cal.fx + f):
            for cx in (cal.cx - c, cal.cx + c):
                for cy in (cal.cy - c, cal.cy + c):
                    for px in (x - p, x, x + p):
                        for py in (y - p, y + p):
                            alt = CameraCalibration(calibration_id="alt", version=1, width=W, height=H, fx=fx,
                                                    fy=fx, cx=cx, cy=cy, source="synthetic", provenance="alt")
                            o = alt.pixel_to_angle(px, py, SIZE)
                            self.assertTrue(a.azimuth_interval.low - 1e-9 <= o.azimuth_deg
                                            <= a.azimuth_interval.high + 1e-9)
                            self.assertTrue(a.elevation_interval.low - 1e-9 <= o.elevation_deg
                                            <= a.elevation_interval.high + 1e-9)

    def test_interval_grows_with_calibration_uncertainty(self) -> None:
        def width(focal):
            cal = CameraCalibration.from_fov(calibration_id="u", version=1, width=W, height=H, hfov_deg=60,
                                             source="synthetic", provenance="p",
                                             uncertainty=CalibrationUncertainty(focal, 0.0, "synthetic"))
            return cal.pixel_to_angle(600, 240, SIZE, pixel_bound_px=0.0).azimuth_interval.width
        self.assertEqual(width(0.0), 0.0)
        self.assertLess(width(2.0), width(10.0))

    def test_distortion_model_undistorts(self) -> None:
        base = calibration(bounded=False)
        barrel = CameraCalibration(calibration_id="d", version=1, width=W, height=H, fx=base.fx, fy=base.fy,
                                   cx=base.cx, cy=base.cy, source="synthetic", provenance="p",
                                   distortion=(-0.2, 0.0, 0.0, 0.0, 0.0))
        self.assertAlmostEqual(barrel.pixel_to_angle(320, 240, SIZE).azimuth_deg, 0.0)
        # barrel distortion compresses the edges, so undistorting pushes edge pixels outwards
        self.assertGreater(barrel.pixel_to_angle(600, 240, SIZE).azimuth_deg,
                           base.pixel_to_angle(600, 240, SIZE).azimuth_deg)

    def test_angle_is_never_a_distance(self) -> None:
        a = calibration().pixel_to_angle(100, 100, SIZE)
        self.assertNotIn("distance", a.as_dict())
        self.assertNotIn("depth", a.as_dict())

    def test_angular_position_validation(self) -> None:
        with self.assertRaises(ValidationError):
            AngularPosition(95.0, 0.0, None, None, "c")
        with self.assertRaises(ValidationError):
            AngularPosition(10.0, 0.0, Interval(11, 12), None, "c")
        with self.assertRaises(ValidationError):
            Interval(2, 1)


if __name__ == "__main__":
    unittest.main()
