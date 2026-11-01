"""T1, T2, T3, T7-T10, T15, empty scenes, noisy detections, variable FPS."""

from __future__ import annotations

import random
import unittest

from second_sight_core import EventType, RawDetection, TemporalConfig, TrackState
from second_sight_core.motion import MotionLabel

from .helpers import Sim, det

DT = 0.125  # exactly representable, 8 fps


class ConfirmationTests(unittest.TestCase):
    def test_T1_three_observations_confirm_and_appear_once(self) -> None:
        sim = Sim()
        states = []
        for i in range(23):
            sim.step([det(320)], i * DT)
            states.append(sim.memory.records["bt:1"].state)
        self.assertEqual(
            [TrackState.TENTATIVE, TrackState.TENTATIVE, TrackState.ACTIVE],
            states[:3],
        )
        self.assertEqual(1, len(sim.of(EventType.APPEARED)))
        self.assertEqual(2, sim.of(EventType.APPEARED)[0].frame_index)

    def test_T2_single_detection_never_confirms(self) -> None:
        sim = Sim()
        sim.step([det(320)], 0.0)
        for i in range(1, 20):
            sim.step([], i * DT)
        self.assertEqual([], sim.events)
        self.assertEqual({}, sim.memory.records)
        self.assertIn("bt:1", [d for r in sim.results for d in r.dropped_tentative])

    def test_T3_stationary_with_jitter_produces_no_repeat_events(self) -> None:
        rng = random.Random(7)
        sim = Sim()
        for i in range(100):
            jitter = rng.uniform(-0.01, 0.01) * 640
            sim.step([det(320 + jitter, cy=240 + rng.uniform(-4.8, 4.8))], i * 0.1)
        self.assertEqual([EventType.APPEARED], [e.type for e in sim.events])
        self.assertEqual(1, len(sim.speech))
        self.assertIs(MotionLabel.STATIONARY, sim.memory.records["bt:1"].motion.label)


class LossAndExpiryTests(unittest.TestCase):
    def _confirmed(self, config: TemporalConfig | None = None) -> tuple[Sim, float]:
        sim = Sim(config)
        t = 0.0
        for i in range(8):
            t = i * DT
            sim.step([det(320)], t)
        return sim, t

    def test_T7_single_missed_frame_does_not_lose(self) -> None:
        sim, t = self._confirmed()
        sim.step([], t + DT)
        sim.step([det(320)], t + 2 * DT)
        self.assertEqual([], sim.of(EventType.LOST))
        self.assertIs(TrackState.ACTIVE, sim.memory.records["bt:1"].state)

    def test_T8_short_gap_gives_lost_then_reappeared_same_record(self) -> None:
        sim, t = self._confirmed()
        record = sim.memory.records["bt:1"]
        for k in range(1, 9):  # 1.0 s unobserved
            sim.step([], t + k * DT)
        sim.step([det(320)], t + 9 * DT)
        self.assertEqual(1, len(sim.of(EventType.LOST)))
        reappeared = sim.of(EventType.REAPPEARED)
        self.assertEqual(1, len(reappeared))
        self.assertAlmostEqual(9 * DT, reappeared[0].details["unobserved_seconds"])
        self.assertIs(record, sim.memory.records["bt:1"])
        self.assertEqual(1, len(sim.speech))  # only the original appearance

    def test_T9_long_gap_expires_at_ttl_then_removes(self) -> None:
        sim, t = self._confirmed()
        last_seen = t
        k = 0
        while sim.memory.records:
            k += 1
            sim.step([], last_seen + k * DT)
            self.assertLess(k, 200)
        expired = sim.of(EventType.EXPIRED)
        self.assertEqual(1, len(expired))
        self.assertAlmostEqual(5.0, expired[0].timestamp - last_seen, delta=DT)
        removed_at = sim.results[-1].timestamp - last_seen
        self.assertLessEqual(removed_at, 7.0 + DT)
        self.assertGreaterEqual(removed_at, 7.0)

    def test_T10_lost_track_reports_last_observed_position_only(self) -> None:
        sim, t = self._confirmed()
        original = sim.memory.records["bt:1"].last_observation.bbox
        ages = []
        for k in range(1, 10):
            sim.step([], t + k * DT)
            view = sim.memory.records["bt:1"].describe(t + k * DT, sim.frame)
            ages.append(view["seconds_since_observed"])
            self.assertFalse(view["observed_now"])
            self.assertIsNone(view["current_position"])
            self.assertEqual([round(v, 1) for v in original], view["last_observed"]["bbox"])
        self.assertEqual(sorted(ages), ages)
        self.assertIs(TrackState.LOST, sim.memory.records["bt:1"].state)
        lost = sim.of(EventType.LOST)[0]
        self.assertFalse(lost.details["position_is_current"])
        self.assertEqual("unknown", sim.memory.records["bt:1"].motion.label.value)

    def test_tracking_and_detection_confidence_are_separate(self) -> None:
        sim, t = self._confirmed()
        sim.step([], t + DT)
        sim.step([], t + 2 * DT)
        record = sim.memory.records["bt:1"]
        self.assertAlmostEqual(0.8, record.detection_confidence)
        self.assertAlmostEqual(8 / 10, record.tracking_confidence)


class VariableFrameRateTests(unittest.TestCase):
    def _frames_until_lost(self, dt: float) -> float:
        sim = Sim()
        for i in range(5):
            sim.step([det(320)], i * dt)
        last = 4 * dt
        k = 0
        while sim.memory.records["bt:1"].state is not TrackState.LOST:
            k += 1
            sim.step([], last + k * dt)
        return k * dt

    def test_lost_needs_time_at_high_fps(self) -> None:
        elapsed = self._frames_until_lost(1 / 32)
        self.assertGreaterEqual(elapsed, 0.4)
        self.assertLess(elapsed, 0.4 + 1 / 32 + 1e-9)

    def test_lost_needs_frames_at_low_fps(self) -> None:
        # At 2 fps the 2-missed-frame rule dominates the 0.4 s rule.
        self.assertAlmostEqual(1.0, self._frames_until_lost(0.5))

    def test_irregular_frame_intervals_still_classify_motion(self) -> None:
        rng = random.Random(3)
        sim = Sim()
        t = 0.0
        for _ in range(30):
            t += rng.uniform(0.05, 0.25)
            sim.step([det(100 + t * 0.3 * 640)], t)
        self.assertIs(MotionLabel.MOVING_RIGHT, sim.memory.records["bt:1"].motion.label)


class CapacityTests(unittest.TestCase):
    def test_T15_capacity_is_never_exceeded(self) -> None:
        sim = Sim(TemporalConfig(max_tracks=32))
        detections = [det(10 + i * 15, tid=i, w=8, h=8) for i in range(40)]
        for i in range(5):
            result, _ = sim.step(detections, i * DT)
            self.assertLessEqual(len(sim.memory.records), 32)
        self.assertEqual(8, result.dropped_detections)

    def test_lost_records_are_evicted_before_active_ones(self) -> None:
        sim = Sim(TemporalConfig(max_tracks=4))
        for i in range(4):
            sim.step([det(80, tid=1), det(240, tid=2)], i * DT)
        for i in range(4, 12):  # tid 1 lost; tid 2 still seen
            sim.step([det(240, tid=2)], i * DT)
        self.assertIs(TrackState.LOST, sim.memory.records["bt:1"].state)
        sim.step([det(240, tid=2), det(400, tid=3), det(560, tid=4)], 12 * DT)
        sim.step([det(240, tid=2), det(400, tid=3), det(560, tid=4), det(600, tid=5, cy=50)], 13 * DT)
        self.assertNotIn("bt:1", sim.memory.records)
        self.assertIn("bt:2", sim.memory.records)
        evicted = [e for e in sim.of(EventType.EXPIRED) if e.track_id == "bt:1"]
        self.assertEqual(1, len(evicted))
        self.assertIn("evicted", evicted[0].details["reason"])


class EmptyAndNoisyTests(unittest.TestCase):
    def test_empty_scene(self) -> None:
        sim = Sim()
        for i in range(100):
            sim.step([], i * DT)
        self.assertEqual([], sim.events)
        self.assertEqual({}, sim.memory.records)
        self.assertEqual("unavailable", sim.memory.camera_status.value)

    def test_random_one_frame_false_positives_never_appear(self) -> None:
        rng = random.Random(11)
        sim = Sim()
        for i in range(200):
            noise = [
                RawDetection(
                    "person", rng.uniform(0.5, 0.9),
                    (x := rng.uniform(0, 560), y := rng.uniform(0, 400), x + 40, y + 40),
                    None,
                )
                for _ in range(rng.randint(0, 3))
            ]
            sim.step(noise, i * DT)
            self.assertLessEqual(len(sim.memory.records), 32)
        self.assertEqual([], sim.of(EventType.APPEARED))
        self.assertEqual([], sim.speech)

    def test_malformed_detections_are_ignored(self) -> None:
        sim = Sim()
        bad = [
            RawDetection("cup", 0.9, (float("nan"), 0, 10, 10), 1),
            RawDetection("cup", 0.9, (10, 10, 10, 50), 2),  # zero width
            RawDetection("cup", 1.5, (0, 0, 10, 10), 3),  # impossible confidence
            RawDetection("cup", 0.9, (0, 0, float("inf"), 10), 4),
        ]
        for i in range(5):
            sim.step(bad, i * DT)
        self.assertEqual({}, sim.memory.records)


if __name__ == "__main__":
    unittest.main()
