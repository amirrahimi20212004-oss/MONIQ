"""SS-PERCEPTION-001 X4: the frozen design data cannot drift silently (no model, image or LVIS file needed)."""

from __future__ import annotations

import unittest

from second_sight_lab import x4_design as d
from second_sight_lab.x2a_taxonomy import AMBIGUOUS, HOUSEHOLD_OOV, SUBTYPE



class DesignTests(unittest.TestCase):
    def test_prompt_rule(self):
        self.assertEqual(d.lvis_prompt("sandal_(type_of_shoe)"), "sandal")
        self.assertEqual(d.lvis_prompt("flip-flop_(sandal)"), "flip-flop")
        self.assertEqual(d.lvis_prompt("toilet_tissue"), "toilet tissue")

    def test_prompt_list_is_frozen(self):
        self.assertEqual(len(d.COCO_PROMPTS), 80)
        self.assertEqual(list(d.UNFAMILIAR_PROMPTS), [
            "toilet tissue", "key", "wallet", "spectacles", "sunglasses", "medicine", "shoe", "boot", "sandal",
            "slipper", "flip-flop", "coat", "pen", "plate", "paper plate", "salad plate"])
        self.assertEqual(len(d.PROMPTS), 96)
        self.assertEqual(len(set(d.PROMPTS)), 96)
        self.assertFalse(set(d.COCO_PROMPTS) & set(d.UNFAMILIAR_PROMPTS))

    def test_unfamiliar_groups_follow_x2a(self):
        self.assertEqual(d.UNFAMILIAR_GROUPS, {k: tuple(v) for k, v in HOUSEHOLD_OOV.items()})
        self.assertEqual(set(d.UNFAMILIAR_AMBIGUOUS), set(HOUSEHOLD_OOV))
        for item, amb in d.UNFAMILIAR_AMBIGUOUS.items():
            self.assertFalse(set(amb) & set(HOUSEHOLD_OOV[item]), item)

    def test_x2a_taxonomy_is_reused_unchanged(self):
        # spot checks that X4 did not edit the frozen X2a relations
        self.assertIn("mug", SUBTYPE["cup"])
        self.assertIn("table", AMBIGUOUS["dining table"])
        self.assertIn("coat", AMBIGUOUS["person"])

    def test_split_is_deterministic_and_frozen(self):
        self.assertEqual(d.split_of(139), d.split_of(139))
        s = d.split(range(1, 2001))
        self.assertEqual(len(s["dev"]) + len(s["holdout"]), 2000)
        self.assertFalse(set(s["dev"]) & set(s["holdout"]))
        self.assertTrue(0.2 < len(s["dev"]) / 2000 < 0.3)

    def test_operating_rules(self):
        self.assertEqual(d.THRESHOLD_GRID[0], 0.05)
        self.assertEqual(d.THRESHOLD_GRID[-1], 0.95)
        self.assertEqual(len(d.THRESHOLD_GRID), 91)
        self.assertLess(d.ABSTAIN_MIN_SCORE, d.B0_NAME_THRESHOLD)
        self.assertEqual(d.CANDIDATE["sha256"], "48f24206bc8680d60cbbfa296b0140da849669b9515058b72f5a945142df0654")
        self.assertEqual(d.TEXT_ENCODER["sha256"], "35d7f213e4d75f38514e4656ad3cb91158bd33e3805d8ac349f23b186f66982f")
        self.assertEqual((d.CANDIDATE["bytes"], d.TEXT_ENCODER["bytes"]), (31072171, 253794476))
        self.assertEqual(d.LIVE_MAX_DET, 10)


if __name__ == "__main__":
    unittest.main()
