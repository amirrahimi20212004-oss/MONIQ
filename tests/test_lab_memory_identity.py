"""SS-003A: V0.3 tracker-identity changes (SYN-MEM-ID-v1).

Characterisation tests pin CURRENT V0.3 behaviour. Target tests encode the
proposed acceptance criteria for an identity-handoff fix; they are expected
failures until that fix is approved and implemented, after which unittest
reports an unexpected success and the marker must be removed.
Synthetic engineering tests, not real-world evidence.
"""

from __future__ import annotations

import unittest

from second_sight_lab import memory_bench as mb
from second_sight_lab.splits import load_split

DEV_SEEDS = [int(u.split("-")[1]) for u in load_split("syn_mem_v1")["development"]][:5]


def scenario(name):
    return next(s for s in mb.ID_SCENARIOS if s.name == name)


class CurrentBehaviourTests(unittest.TestCase):
    def test_characterisation_holds_on_development_seeds(self) -> None:
        for sc in mb.ID_SCENARIOS:
            for seed in DEV_SEEDS:
                with self.subTest(scenario=sc.name, seed=seed):
                    self.assertEqual([], mb.check_expectations(mb.run_scenario(sc, seed)))

    def test_switch_while_visible_reports_visible_object_lost_and_expired(self) -> None:
        phone = mb.run_scenario(scenario("id_switch_visible_early"), DEV_SEEDS[0])["objects"]["phone"]
        self.assertEqual((1, 1), (phone["false_lost"], phone["false_expired"]))
        self.assertGreater(phone["duplicate_record_frames"], 0)

    def test_late_switch_while_visible_is_spoken_twice(self) -> None:
        # Speech suppression lasts 10 s from the last announcement, not from
        # the last sighting, so a switch at 12 s is announced again.
        phone = mb.run_scenario(scenario("id_switch_visible_late"), DEV_SEEDS[0])["objects"]["phone"]
        self.assertEqual(1, phone["duplicate_announcements"])

    def test_new_object_in_same_place_is_not_announced(self) -> None:
        r = mb.run_scenario(scenario("replaced_same_place"), DEV_SEEDS[0])
        self.assertEqual(0, r["objects"]["second"]["announcements"])

    def test_scorer_attributes_merges_to_both_objects(self) -> None:
        # Renamed records inherit coverage, so a wrong merge is visible.
        self.assertEqual([], mb.run_scenario(scenario("two_phones_one_switch"), DEV_SEEDS[0])
                         ["_scenario"]["records_spanning_multiple_objects"])


class ProposedTargetTests(unittest.TestCase):
    def check(self, name):
        for seed in DEV_SEEDS:
            self.assertEqual([], mb.check_targets(mb.run_scenario(scenario(name), seed)))

    @unittest.expectedFailure
    def test_target_switch_while_visible_early(self) -> None:
        self.check("id_switch_visible_early")

    @unittest.expectedFailure
    def test_target_switch_while_visible_late(self) -> None:
        self.check("id_switch_visible_late")

    @unittest.expectedFailure
    def test_target_new_id_after_gap_is_reappearance(self) -> None:
        self.check("id_change_after_gap")

    @unittest.expectedFailure
    def test_target_two_phones_no_wrong_merge(self) -> None:
        self.check("two_phones_one_switch")

    def test_targets_cover_every_identity_scenario_except_documented_risk(self) -> None:
        self.assertEqual({s.name for s in mb.ID_SCENARIOS} - {"replaced_same_place"}, set(mb.IDENTITY_TARGETS))


class ScorerRuleTests(unittest.TestCase):
    def test_absence_helpers(self) -> None:
        vis = [True, True, False, False, False, True, True]
        self.assertEqual(5, mb._run_start(vis, 6))
        self.assertEqual(3, mb._absent_before(vis, 5))
        self.assertEqual(0, mb._absent_before([False, False, True], 2))  # never seen before

    def test_short_absence_repeat_is_a_duplicate(self) -> None:
        # Absent 2 s (< 5 s rule) then announced again: duplicate, not re-announcement.
        sc = mb.Scenario("t", "test", 20.0, (mb.ObjectSpec(
            "phone", "cell phone", (320, 240), visible=((0, 11.0), (13.0, 99)), tracker_ids=((0, 1), (13.0, 2))),))
        phone = mb.run_scenario(sc, DEV_SEEDS[0])["objects"]["phone"]
        self.assertEqual((2, 1, 0), (phone["announcements"], phone["duplicate_announcements"],
                                     phone["reannouncements_after_absence"]))


if __name__ == "__main__":
    unittest.main()
