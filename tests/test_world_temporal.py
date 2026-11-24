"""SS-SPATIAL-001 (D): freshness, staleness, ordering, duplicates, lifecycle (synthetic)."""

from __future__ import annotations

import unittest

from second_sight_core import TrackMemory

from second_sight_world import FrameSize, WorldConfig, WorldModelBuilder

from tests.world_support import record, records, rel, unassessed, calibration, det, perception, run

SIZE = FrameSize(640, 480)


class FreshnessTests(unittest.TestCase):
    def test_fresh_frame_is_current(self) -> None:
        snap = run(perception(), [[det(320)]] * 4)[-1]
        self.assertEqual(snap.health.validity, "current")
        self.assertEqual(record(snap, "bt:1").freshness.observation, "observed_in_frame")
        self.assertEqual(len(snap.view(snap.snapshot_time).objects), 1)

    def test_old_frame_makes_snapshot_stale_and_hides_objects(self) -> None:
        sp = perception()
        run(sp, [[det(320)]] * 3)
        snap, _ = sp.step([det(320)], frame_time=0.3, frame_index=3, width=640, height=480, now=0.9)
        self.assertEqual(snap.health.validity, "stale")
        self.assertIn("old", snap.health.reasons[0])
        self.assertEqual(snap.view(0.9).validity, "stale")  # SS-SPATIAL-002: staleness is a view property
        self.assertEqual(snap.view(0.9).objects, ())

    def test_consumer_reading_late_sees_stale(self) -> None:
        snap = run(perception(), [[det(320)]] * 4)[-1]
        self.assertEqual(snap.validity_at(snap.snapshot_time + 0.1), "current")
        self.assertEqual(snap.validity_at(snap.valid_until + 0.001), "stale")
        self.assertEqual(snap.view(snap.valid_until + 0.001).objects, ())
        self.assertEqual(snap.validity_at(snap.snapshot_time - 1.0), "invalid")  # consumer clock behind

    def test_thresholds_are_configurable(self) -> None:
        sp = perception(max_frame_age_s=1.0, validity_window_s=2.0)
        run(sp, [[det(320)]] * 3)
        snap, _ = sp.step([det(320)], frame_time=0.3, frame_index=3, width=640, height=480, now=0.9)
        self.assertEqual(snap.health.validity, "current")
        self.assertAlmostEqual(snap.valid_until, 2.3)


class OrderingTests(unittest.TestCase):
    def test_out_of_order_frame_is_refused_without_reserving_old_data(self) -> None:
        sp = perception()
        good = run(sp, [[det(320)]] * 4)[-1]
        snap, _ = sp.step([det(100)], frame_time=0.15, frame_index=9, width=640, height=480)
        self.assertEqual(snap.health.validity, "invalid")
        self.assertIn("rejected", snap.health.reasons[0])
        self.assertEqual(records(snap), ())
        self.assertNotEqual(snap.digest, good.digest)

    def test_duplicate_update_is_refused(self) -> None:
        memory = TrackMemory()
        builder = WorldModelBuilder(calibration=calibration())
        result = memory.update([det(320)], 0.0, 0, 640, 480)
        first = builder.build(memory, result, now=0.0, frame_size=SIZE)
        again = builder.build(memory, result, now=0.01, frame_size=SIZE)
        self.assertEqual(first.health.validity, "current")
        self.assertEqual(again.health.validity, "invalid")
        self.assertIn("duplicate or out-of-order", again.health.reasons[0])
        self.assertEqual(records(again), ())

    def test_memory_and_update_must_describe_the_same_frame(self) -> None:
        memory = TrackMemory()
        builder = WorldModelBuilder()
        old = memory.update([det(320)], 0.0, 0, 640, 480)
        memory.update([det(330)], 0.1, 1, 640, 480)
        snap = builder.build(memory, old, now=0.1, frame_size=SIZE)
        self.assertEqual(snap.health.validity, "invalid")
        self.assertIn("same moment", snap.health.reasons[0])

    def test_missing_timestamp_is_refused(self) -> None:
        memory = TrackMemory()
        result = memory.update([det(320)], 0.0, 0, 640, 480)
        result.timestamp = None
        snap = WorldModelBuilder().build(memory, result, now=0.0, frame_size=SIZE)
        self.assertEqual(snap.health.validity, "invalid")
        self.assertIn("timestamp", snap.health.reasons[0])
        snap = WorldModelBuilder().build(memory, None, now=0.0, frame_size=SIZE)
        self.assertEqual(snap.health.validity, "invalid")

    def test_exact_duplicate_detections_are_reported(self) -> None:
        snap = run(perception(), [[det(320), det(320)]])[-1]
        self.assertEqual(len(records(snap)), 1)
        # SS-SPATIAL-002: duplicates are passed to TrackMemory (as the original pipeline does) and reported
        self.assertEqual([(d.kind, d.subject) for d in snap.diagnostics if d.kind.startswith("input")],
                         [("input_duplicate", "input[1]")])


class LifecycleTests(unittest.TestCase):
    def test_tentative_active_lost_expired(self) -> None:
        sp = perception()
        snaps = run(sp, [[det(320)]] * 4 + [[]] * 80)
        self.assertEqual(record(snaps[0], "bt:1").lifecycle, "tentative")
        self.assertEqual(record(snaps[3], "bt:1").lifecycle, "active")
        lost = next(s for s in snaps if records(s) and records(s)[0].lifecycle == "lost")
        obj = records(lost)[0]
        self.assertFalse(obj.observed_in_frame)
        self.assertEqual(obj.freshness.observation, "last_known")
        self.assertIn("last_known_position", obj.flags)
        self.assertEqual(lost.view(lost.snapshot_time).objects, ())
        self.assertTrue(any("bt:1" in s.expired_ids for s in snaps))  # reported while retained as EXPIRED
        self.assertTrue(all(o.object_id != "bt:1" for s in snaps for o in records(s) if s.expired_ids))
        self.assertEqual(records(snaps[-1]), ())  # then removed from memory altogether

    def test_tentative_can_be_excluded(self) -> None:
        snap = run(perception(include_tentative=False), [[det(320)]])[-1]
        self.assertEqual(records(snap), ())

    def test_age_grows_while_lost_and_position_is_last_observed(self) -> None:
        snaps = run(perception(), [[det(320)]] * 4 + [[]] * 5)
        lost = [record(s, "bt:1") for s in snaps[4:] if records(s)]
        ages = [o.freshness.age_at_build_s for o in lost]
        self.assertEqual(ages, sorted(ages))
        self.assertTrue(all(o.box.centre == (320.0, 240.0) for o in lost))

    def test_tracking_id_change_is_recorded(self) -> None:
        sp = perception()
        run(sp, [[det(320, tid=None)]] * 3)
        snap = run(sp, [[det(322, tid=7)]], start=3)[-1]
        self.assertIn("identity_renamed", [d.kind for d in snap.diagnostics])
        obj = records(snap)[0]
        self.assertEqual(obj.tracking_id, "bt:7")
        self.assertEqual(obj.entity_id, "fb:1")  # SS-SPATIAL-002: entity continues across adoption
        self.assertIn("fb:1", obj.provenance.aliases)


if __name__ == "__main__":
    unittest.main()
