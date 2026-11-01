"""T13, T14, ID swaps, ambiguity, timestamp discontinuities, config validation."""

from __future__ import annotations

import unittest
from dataclasses import replace

from second_sight_core import EventType, TemporalConfig, TrackState
from second_sight_core.motion import MotionLabel
from second_sight_core.records import region_for

from .helpers import WIDTH, Sim, det

DT = 0.125


class IdentityTests(unittest.TestCase):
    def test_T13_class_flicker_on_one_id_keeps_one_record(self) -> None:
        sim = Sim()
        labels = ["cup", "cup", "bowl", "cup", "bowl", "cup", "cup", "bowl", "cup", "cup"]
        for i, label in enumerate(labels):
            sim.step([det(320, label=label)], i * DT)
        self.assertEqual(["bt:1"], list(sim.memory.records))
        self.assertEqual("cup", sim.memory.records["bt:1"].label)
        self.assertEqual(1, len(sim.of(EventType.APPEARED)))

    def test_T14_fallback_record_is_adopted_by_new_tracker_id(self) -> None:
        sim = Sim()
        sim.step([det(320, tid=None)], 0.0)
        sim.step([det(322, tid=None)], DT)
        for i in range(2, 8):
            sim.step([det(324, tid=5)], i * DT)
        self.assertEqual(["bt:5"], list(sim.memory.records))
        record = sim.memory.records["bt:5"]
        self.assertEqual(["fb:1"], record.aliases)
        self.assertEqual(1, len(sim.of(EventType.APPEARED)))
        adopted = sim.of(EventType.IDENTITY_ADOPTED)
        self.assertEqual(1, len(adopted))
        self.assertEqual(["fb:1"], adopted[0].details["related_ids"])

    def test_ambiguous_adoption_is_not_merged_and_is_logged(self) -> None:
        sim = Sim()
        # Two untracked boxes, equally overlapping where the tracked box lands.
        sim.step([det(300, tid=None), det(340, tid=None)], 0.0)
        sim.step([det(320, tid=9)], DT)
        self.assertIn("bt:9", sim.memory.records)
        self.assertIn("fb:1", sim.memory.records)
        self.assertIn("fb:2", sim.memory.records)
        uncertain = sim.of(EventType.IDENTITY_UNCERTAIN)
        self.assertEqual("ambiguous_adoption", uncertain[0].details["reason"])

    def test_label_mismatch_prevents_adoption(self) -> None:
        sim = Sim()
        sim.step([det(320, tid=None, label="cup")], 0.0)
        sim.step([det(320, tid=3, label="person")], DT)
        self.assertEqual({"fb:1", "bt:3"}, set(sim.memory.records))

    def test_stale_fallback_is_not_adopted(self) -> None:
        sim = Sim(TemporalConfig(adopt_within_seconds=0.2))
        sim.step([det(320, tid=None)], 0.0)
        sim.step([det(320, tid=None)], DT)
        sim.step([det(320, tid=None)], 2 * DT)  # ACTIVE fallback
        for k in range(3, 6):
            sim.step([], k * DT)
        sim.step([det(320, tid=4)], 6 * DT)
        self.assertIn("bt:4", sim.memory.records)
        self.assertIn("fb:1", sim.memory.records)

    def test_id_swap_between_nearby_objects_is_flagged_not_merged(self) -> None:
        sim = Sim()
        for i in range(6):
            sim.step([det(250, tid=1, label="cup"), det(330, tid=2, label="cup")], i * DT)
        # ByteTrack swaps the IDs of two adjacent cups.
        sim.step([det(330, tid=1, label="cup"), det(250, tid=2, label="cup")], 6 * DT)
        self.assertEqual({"bt:1", "bt:2"}, set(sim.memory.records))
        self.assertTrue(sim.memory.records["bt:1"].identity_uncertain)
        self.assertTrue(sim.memory.records["bt:2"].identity_uncertain)
        swaps = [e for e in sim.of(EventType.IDENTITY_UNCERTAIN) if e.details["reason"] == "possible_id_swap"]
        self.assertEqual({"bt:1", "bt:2"}, {e.track_id for e in swaps})
        self.assertEqual(2, len(sim.of(EventType.APPEARED)))

    def test_ambiguous_untracked_match_creates_separate_record(self) -> None:
        sim = Sim()
        for i in range(3):
            sim.step([det(300, tid=1), det(340, tid=2)], i * DT)
        sim.step([det(320, tid=None)], 3 * DT)
        notes = [n for r in sim.results for n in r.identity_notes]
        self.assertEqual("ambiguous_match", notes[-1].kind)
        self.assertEqual(3, len(sim.memory.records))

    def test_untracked_detection_continues_existing_track(self) -> None:
        sim = Sim()
        for i in range(4):
            sim.step([det(320, tid=1)], i * DT)
        sim.step([det(322, tid=None)], 4 * DT)
        self.assertEqual(["bt:1"], list(sim.memory.records))
        self.assertTrue(sim.memory.records["bt:1"].observed_in_frame(4))

    def test_duplicate_tracker_id_in_one_frame_is_logged(self) -> None:
        sim = Sim()
        result, _ = sim.step([det(100, tid=1), det(500, tid=1)], 0.0)
        self.assertEqual("duplicate_tracker_id", result.identity_notes[0].kind)
        self.assertEqual(1, len(sim.memory.records))

    def test_tracker_id_reused_after_expiry_starts_new_record(self) -> None:
        sim = Sim(TemporalConfig(memory_ttl_seconds=1.0, expired_retention_seconds=5.0))
        for i in range(4):
            sim.step([det(320)], i * DT)
        k = 4
        while sim.memory.records["bt:1"].state is not TrackState.EXPIRED:
            sim.step([], k * DT)
            k += 1
        old = sim.memory.records["bt:1"]
        sim.step([det(100)], k * DT)
        self.assertIsNot(old, sim.memory.records["bt:1"])
        self.assertIs(TrackState.TENTATIVE, sim.memory.records["bt:1"].state)


class TimestampTests(unittest.TestCase):
    def test_backwards_timestamp_is_rejected_without_state_change(self) -> None:
        sim = Sim()
        for i in range(4):
            sim.step([det(320)], i * DT)
        before = len(sim.memory.records["bt:1"].history)
        result, events = sim.step([det(400)], 0.1)
        self.assertTrue(result.rejected)
        self.assertEqual([EventType.FRAME_REJECTED], [e.type for e in events])
        self.assertEqual(before, len(sim.memory.records["bt:1"].history))

    def test_repeated_frame_index_is_rejected(self) -> None:
        sim = Sim()
        sim.step([det(320)], 0.0, frame=5)
        result, _ = sim.step([det(320)], 0.1, frame=5)
        self.assertTrue(result.rejected)
        self.assertIn("frame index", result.rejection_reason)

    def test_equal_timestamps_are_accepted(self) -> None:
        sim = Sim()
        sim.step([det(320)], 1.0)
        result, _ = sim.step([det(320)], 1.0)
        self.assertFalse(result.rejected)

    def test_large_gap_resets_motion_and_is_reported(self) -> None:
        sim = Sim()
        for i in range(8):
            sim.step([det(100), det(500, tid=2, cy=100)], i * DT)
        # 3 s stall; the object is somewhere else afterwards.
        result, _ = sim.step([det(400), det(500, tid=2, cy=100)], 7 * DT + 3.0)
        self.assertTrue(result.discontinuity)
        self.assertEqual(1, len(sim.of(EventType.TIMESTAMP_DISCONTINUITY)))
        self.assertFalse(sim.memory.records["bt:1"].motion.label.is_moving)
        self.assertEqual([], sim.of(EventType.STARTED_MOVING))

    def test_gap_shorter_than_motion_window_still_resets_motion(self) -> None:
        # With a gap threshold below the motion window, pre-gap samples would
        # otherwise remain in the window and fake a fast movement.
        sim = Sim(TemporalConfig(max_frame_gap_seconds=0.3))
        for i in range(8):
            sim.step([det(100)], i * DT)
        sim.step([det(400)], 7 * DT + 0.6)
        self.assertFalse(sim.memory.records["bt:1"].motion.label.is_moving)

    def test_gap_at_threshold_is_not_a_discontinuity(self) -> None:
        sim = Sim(TemporalConfig(max_frame_gap_seconds=1.0))
        sim.step([], 0.0)
        result, _ = sim.step([], 1.0)
        self.assertFalse(result.discontinuity)
        result, _ = sim.step([], 2.0 + 1e-6)
        self.assertTrue(result.discontinuity)

    def test_invalid_frame_size_is_rejected(self) -> None:
        sim = Sim()
        result = sim.memory.update([det(10)], 0.0, 0, 0, 480)
        self.assertTrue(result.rejected)


class BoundaryTests(unittest.TestCase):
    def test_lost_exactly_at_both_limits(self) -> None:
        config = TemporalConfig(lost_after_missed_frames=2, lost_after_seconds=0.5)
        sim = Sim(config)
        for i in range(3):
            sim.step([det(320)], i * 0.25)
        sim.step([], 0.75)
        self.assertIs(TrackState.ACTIVE, sim.memory.records["bt:1"].state)
        sim.step([], 1.0)  # 2 missed frames, 0.5 s
        self.assertIs(TrackState.LOST, sim.memory.records["bt:1"].state)

        slower = Sim(replace(config, lost_after_seconds=0.5 + 1e-6))
        for i in range(3):
            slower.step([det(320)], i * 0.25)
        slower.step([], 0.75)
        slower.step([], 1.0)
        self.assertIs(TrackState.ACTIVE, slower.memory.records["bt:1"].state)

    def test_confirmation_count_is_configurable(self) -> None:
        sim = Sim(TemporalConfig(min_confirmations=1))
        sim.step([det(320)], 0.0)
        self.assertEqual(1, len(sim.of(EventType.APPEARED)))

    def test_region_boundaries_belong_to_centre(self) -> None:
        self.assertEqual("left", region_for(WIDTH / 3 - 0.01, WIDTH))
        self.assertEqual("centre", region_for(WIDTH / 3, WIDTH))
        self.assertEqual("centre", region_for(WIDTH * 2 / 3, WIDTH))
        self.assertEqual("right", region_for(WIDTH * 2 / 3 + 0.01, WIDTH))

    def test_region_change_needs_consecutive_confirmations(self) -> None:
        sim = Sim()
        for i in range(4):
            sim.step([det(100)], i * DT)
        sim.step([det(320)], 4 * DT)  # one-frame excursion
        sim.step([det(100)], 5 * DT)
        self.assertEqual([], sim.of(EventType.REGION_CHANGED))
        for i in range(6, 9):
            sim.step([det(320)], i * DT)
        changes = sim.of(EventType.REGION_CHANGED)
        self.assertEqual(1, len(changes))
        self.assertEqual("left", changes[0].details["previous_region"])
        self.assertEqual("centre", changes[0].region)

    def test_invalid_configurations_are_rejected(self) -> None:
        bad = [
            dict(min_confirmations=0),
            dict(motion_enter_speed=0.05, motion_exit_speed=0.07),
            dict(memory_ttl_seconds=0.1, lost_after_seconds=0.4),
            dict(match_iou=0.0),
            dict(identity_jump_iou=0.5, match_iou=0.3),
            dict(camera_min_tracks=1),
            dict(history_length=2, min_motion_samples=3),
            dict(max_tracks=0),
        ]
        for kwargs in bad:
            with self.subTest(**kwargs):
                with self.assertRaises(ValueError):
                    TemporalConfig(**kwargs)

    def test_label_unknown_while_lost(self) -> None:
        sim = Sim()
        for i in range(8):
            sim.step([det(100 + i * 30)], i * DT)
        for k in range(8, 14):
            sim.step([], k * DT)
        self.assertIs(MotionLabel.UNKNOWN, sim.memory.records["bt:1"].motion.label)


if __name__ == "__main__":
    unittest.main()
