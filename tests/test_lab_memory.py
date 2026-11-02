"""SYN-MEM-v1: V0.3 memory engineering tests (synthetic; not real-world evidence)."""

from __future__ import annotations

import unittest

from second_sight_lab import memory_bench as mb
from second_sight_lab.splits import load_split

DEV_SEEDS = [int(u.split("-")[1]) for u in load_split("syn_mem_v1")["development"]]


class ScenarioTests(unittest.TestCase):
    def test_every_scenario_meets_expectations_on_development_seeds(self) -> None:
        for scenario in mb.SCENARIOS:
            for seed in DEV_SEEDS[:5]:
                with self.subTest(scenario=scenario.name, seed=seed):
                    self.assertEqual([], mb.check_expectations(mb.run_scenario(scenario, seed)))

    def test_results_are_labelled_synthetic(self) -> None:
        r = mb.run_scenario(mb.SCENARIOS[0], DEV_SEEDS[0])
        self.assertIn("not real-world", r["evidence_type"])

    def test_deterministic_per_seed_and_distinct_across_seeds(self) -> None:
        sc = next(s for s in mb.SCENARIOS if s.name == "confidence_flicker")
        a, b = mb.run_scenario(sc, DEV_SEEDS[0]), mb.run_scenario(sc, DEV_SEEDS[0])
        c = mb.run_scenario(sc, DEV_SEEDS[1])
        self.assertEqual(a, b)
        self.assertNotEqual(a["dataset_sha256"], c["dataset_sha256"])


class MeasurementTests(unittest.TestCase):
    def by_name(self, name):
        return next(s for s in mb.SCENARIOS if s.name == name)

    def test_old_record_expiring_while_object_visible_is_reported(self) -> None:
        # Known V0.3 behaviour: after a tracker-id change the old record
        # expires while the same physical object is still visible.
        r = mb.run_scenario(self.by_name("id_change_short"), DEV_SEEDS[0])
        self.assertEqual(1, r["objects"]["phone"]["false_expired"])

    def test_expiry_timing_is_exact_for_clean_disappearance(self) -> None:
        r = mb.run_scenario(self.by_name("disappears"), DEV_SEEDS[0])
        self.assertEqual([0.0], r["objects"]["phone"]["expiry_timing_error_s"])

    def test_late_id_change_is_a_reannouncement_not_a_duplicate(self) -> None:
        # Scorer v2: after 12 s absence (memory expired) a second announcement
        # is legitimate; V0.3 does the same with an unchanged tracker id.
        r = mb.run_scenario(self.by_name("id_change_late"), DEV_SEEDS[0])
        phone = r["objects"]["phone"]
        self.assertEqual((2, 0, 1), (phone["announcements"], phone["duplicate_announcements"],
                                     phone["reannouncements_after_absence"]))
        same_id = mb.Scenario("same_id", "test", 20.0, (mb.ObjectSpec(
            "phone", "cell phone", (320, 240), visible=((0, 3.0), (15.0, 99))),))
        self.assertEqual(1, mb.run_scenario(same_id, DEV_SEEDS[0])["objects"]["phone"]["reannouncements_after_absence"])

    def test_id_swap_is_flagged_and_records_span_objects(self) -> None:
        r = mb.run_scenario(self.by_name("id_swap"), DEV_SEEDS[0])
        self.assertEqual(["bt:1", "bt:2"], r["_scenario"]["records_spanning_multiple_objects"])
        self.assertGreaterEqual(r["_scenario"]["identity_uncertain_total"], 2)
        # Scorer v2 attributes each event to the object feeding the record at
        # that moment, so the swap no longer double-counts announcements.
        for obj in ("phone", "roll"):
            self.assertEqual((1, 0), (r["objects"][obj]["announcements"],
                                      r["objects"][obj]["duplicate_announcements"]))

    def test_scorer_detects_false_lost_when_v03_reports_visible_object_lost(self) -> None:
        # Heavy dropout guarantees runs of missing frames while ground truth
        # says the object is visible: the scorer must count them as false LOST.
        sc = mb.Scenario("heavy_flicker", "test", 20.0,
                         (mb.ObjectSpec("phone", "cell phone", (320, 240), dropout=0.85),))
        r = mb.run_scenario(sc, 1)
        self.assertGreater(r["objects"]["phone"]["false_lost"], 0)
        self.assertEqual(r["objects"]["phone"]["lost"], r["objects"]["phone"]["false_lost"])

    def test_missed_lost_counted_when_disappearance_unreported(self) -> None:
        from second_sight_core import TemporalConfig
        # Ground truth is fixed by the benchmark, not by the config under test:
        # a V0.3 configured to report LOST only after 5 s misses the 1 s gap.
        for config in (TemporalConfig(lost_after_seconds=5.0, memory_ttl_seconds=6.0),
                       TemporalConfig(lost_after_missed_frames=20, lost_after_seconds=0.4)):
            r = mb.run_scenario(self.by_name("occlusion_1s"), DEV_SEEDS[0], config)
            self.assertEqual((0, 1), (r["objects"]["phone"]["lost"], r["objects"]["phone"]["missed_lost"]))
        # A 0.2 s gap is below the benchmark rule and is never a missed LOST.
        r = mb.run_scenario(self.by_name("occlusion_short"), DEV_SEEDS[0])
        self.assertEqual(0, r["objects"]["phone"]["missed_lost"])

    def test_failed_expectation_is_reported(self) -> None:
        sc = mb.Scenario("wrong", "deliberately wrong expectation", 3.0,
                         (mb.ObjectSpec("phone", "cell phone", (320, 240)),),
                         expectations={"phone.appeared": 5})
        self.assertEqual(1, len(mb.check_expectations(mb.run_scenario(sc, 0))))


if __name__ == "__main__":
    unittest.main()
