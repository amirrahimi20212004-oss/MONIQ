"""T4-T6, T11, T12 and motion threshold boundaries."""

from __future__ import annotations

import unittest

from second_sight_core import EventType, TemporalConfig
from second_sight_core.motion import (
    CameraStatus,
    MotionCertainty,
    MotionLabel,
    classify_velocity,
)

from .helpers import HEIGHT, WIDTH, Sim, det

DT = 0.125


def run_motion(axis: str, speed: float, sim: Sim | None = None, still_first: float = 1.0):
    """Hold still for `still_first` seconds, then move at `speed` frame/s."""
    sim = sim or Sim()
    moving_from = None
    for i in range(40):
        t = i * DT
        offset = max(0.0, t - still_first) * speed
        if axis == "x":
            sim.step([det(320 + offset * WIDTH)], t)
        else:
            sim.step([det(320, cy=240 + offset * HEIGHT)], t)
        label = sim.memory.records["bt:1"].motion.label
        if moving_from is None and label.is_moving:
            moving_from = t
    return sim, moving_from


class DirectionTests(unittest.TestCase):
    def test_T4_rightward_motion_detected_within_one_second(self) -> None:
        sim, moving_from = run_motion("x", 0.3)
        self.assertIsNotNone(moving_from)
        self.assertLessEqual(moving_from - 1.0, 1.0)
        self.assertIs(MotionLabel.MOVING_RIGHT, sim.memory.records["bt:1"].motion.label)
        started = sim.of(EventType.STARTED_MOVING)
        self.assertEqual(1, len(started))
        self.assertEqual("moving_right", started[0].details["direction"])
        self.assertEqual("image", started[0].details["frame_of_reference"])

    def test_T5_left_up_down(self) -> None:
        for axis, speed, expected in (
            ("x", -0.3, MotionLabel.MOVING_LEFT),
            ("y", -0.3, MotionLabel.MOVING_UP),
            ("y", 0.3, MotionLabel.MOVING_DOWN),
        ):
            with self.subTest(expected=expected):
                sim, _ = run_motion(axis, speed, still_first=0.5)
                self.assertIs(expected, sim.memory.records["bt:1"].motion.label)


class HysteresisTests(unittest.TestCase):
    def test_T6_speed_between_thresholds_keeps_current_label(self) -> None:
        sim = Sim()
        x, t = 100.0, 0.0
        labels = []
        for i in range(60):
            t = i * DT
            speed = 0.3 if i < 20 else 0.10  # 0.10 is between exit and enter
            x += speed * WIDTH * DT
            sim.step([det(x)], t)
            if i >= 20:
                labels.append(sim.memory.records["bt:1"].motion.label)
        self.assertTrue(all(label is MotionLabel.MOVING_RIGHT for label in labels))
        self.assertEqual([], sim.of(EventType.BECAME_STATIONARY))

        for i in range(60, 90):  # slow to 0.03: below exit
            x += 0.03 * WIDTH * DT
            sim.step([det(x)], i * DT)
        self.assertIs(MotionLabel.STATIONARY, sim.memory.records["bt:1"].motion.label)
        self.assertEqual(1, len(sim.of(EventType.BECAME_STATIONARY)))

    def test_T6_slow_drift_below_enter_never_starts(self) -> None:
        sim = Sim()
        for i in range(60):
            sim.step([det(100 + 0.12 * WIDTH * i * DT)], i * DT)
        self.assertEqual([], sim.of(EventType.STARTED_MOVING))

    def test_threshold_boundaries_are_strict(self) -> None:
        config = TemporalConfig()
        enter, exit_ = config.motion_enter_speed, config.motion_exit_speed
        still, moving = MotionLabel.STATIONARY, MotionLabel.MOVING_RIGHT
        self.assertIs(still, classify_velocity(enter, 0.0, still, config))
        self.assertIs(moving, classify_velocity(enter + 1e-9, 0.0, still, config))
        self.assertIs(still, classify_velocity(exit_, 0.0, moving, config))
        self.assertIs(moving, classify_velocity(exit_ + 1e-9, 0.0, moving, config))
        self.assertIs(MotionLabel.MOVING_DOWN, classify_velocity(0.1, 0.2, still, config))
        # A tie between axes resolves horizontally.
        self.assertIs(MotionLabel.MOVING_LEFT, classify_velocity(-0.2, 0.2, still, config))

    def test_custom_thresholds_are_respected(self) -> None:
        config = TemporalConfig(motion_enter_speed=0.5, motion_exit_speed=0.2)
        sim, moving_from = run_motion("x", 0.3, Sim(config))
        self.assertIsNone(moving_from)

    def test_too_few_samples_is_new_then_unknown(self) -> None:
        config = TemporalConfig(min_motion_span_seconds=0.3)
        sim = Sim(config)
        sim.step([det(320)], 0.0)
        sim.step([det(320)], 0.1)
        self.assertIs(MotionLabel.NEW, sim.memory.records["bt:1"].motion.label)
        # Sparse observations: too few within the window once the track is old.
        for t in (2.0, 2.05, 2.1):
            sim.step([det(320)], t)
        self.assertIs(MotionLabel.UNKNOWN, sim.memory.records["bt:1"].motion.label)


class CameraEvidenceTests(unittest.TestCase):
    def test_T11_common_motion_is_flagged_and_motion_speech_suppressed(self) -> None:
        sim = Sim()
        for i in range(30):
            t = i * DT
            shift = max(0.0, t - 1.0) * 0.3 * WIDTH
            sim.step(
                [
                    det(100 + shift, tid=1, label="cup"),
                    det(300 + shift, tid=2, label="book"),
                    det(450 + shift, tid=3, label="bottle", cy=100),
                ],
                t,
            )
        self.assertEqual(1, len(sim.of(EventType.CAMERA_MOTION_SUSPECTED)))
        self.assertEqual("uncertain", sim.of(EventType.CAMERA_MOTION_SUSPECTED)[0].certainty)
        for event in sim.of(EventType.STARTED_MOVING):
            self.assertEqual("uncertain", event.certainty)
        self.assertEqual([], [s for s in sim.speech if s.kind == "motion"])

    def test_T12_single_object_motion_is_uncertain(self) -> None:
        sim, _ = run_motion("x", 0.3)
        self.assertIs(CameraStatus.UNAVAILABLE, sim.memory.camera_status)
        motion = sim.memory.records["bt:1"].motion
        self.assertIs(MotionCertainty.UNCERTAIN, motion.certainty)
        self.assertEqual("uncertain", sim.of(EventType.STARTED_MOVING)[0].certainty)
        self.assertEqual([], [s for s in sim.speech if s.kind == "motion"])

    def test_motion_against_still_reference_is_supported_and_spoken(self) -> None:
        sim = Sim()
        for i in range(30):
            t = i * DT
            shift = max(0.0, t - 1.0) * 0.3 * WIDTH
            sim.step([det(100 + shift, tid=1, label="cup"), det(500, tid=2, label="book", cy=100)], t)
        self.assertIs(CameraStatus.NO_COMMON_MOTION, sim.memory.camera_status)
        self.assertIs(MotionCertainty.SUPPORTED, sim.memory.records["bt:1"].motion.certainty)
        motion_speech = [s.message for s in sim.speech if s.kind == "motion"]
        self.assertEqual(["cup moving right in view"], motion_speech)

    def test_two_objects_moving_differently_is_not_camera_motion(self) -> None:
        sim = Sim()
        for i in range(30):
            t = i * DT
            shift = max(0.0, t - 1.0) * 0.3 * WIDTH
            sim.step([det(100 + shift, tid=1), det(500 - shift, tid=2, cy=100)], t)
        self.assertIs(CameraStatus.NO_COMMON_MOTION, sim.memory.camera_status)
        self.assertEqual([], sim.of(EventType.CAMERA_MOTION_SUSPECTED))
        # Neither has a still reference, so neither is SUPPORTED.
        for record in sim.memory.records.values():
            self.assertIs(MotionCertainty.UNCERTAIN, record.motion.certainty)


if __name__ == "__main__":
    unittest.main()
