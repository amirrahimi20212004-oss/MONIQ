"""Detection scoring: one-to-one matching, AP, operating point, confusion, calibration."""

from __future__ import annotations

import random
import unittest

import numpy as np

from second_sight_lab import fixtures
from second_sight_lab.assignment import brute_force_maximise, maximise
from second_sight_lab.detection import (
    FP, IGNORED, TP, average_precision, calibration, evaluate_detection, match_frame,
)
from second_sight_lab.errors import ScoringError
from second_sight_lab.schema import Frame, GroundTruth as G, Prediction as P


def outcomes(frame, thr=0.5):
    return [(m.index, m.outcome, m.gt_index) for m in match_frame(frame, thr)]


class MatchingTests(unittest.TestCase):
    def test_duplicate_predictions_only_one_matches(self) -> None:
        f = Frame("f", (G("cup", (0, 0, 10, 10)),),
                  (P("cup", (0, 0, 10, 10), 0.6), P("cup", (0, 0, 10, 10), 0.9)))
        # The higher score claims the object; the duplicate is a false positive.
        self.assertEqual([(0, FP, None), (1, TP, 0)], outcomes(f))

    def test_confidence_order_not_list_order_decides(self) -> None:
        f = Frame("f", (G("cup", (0, 0, 10, 10)),),
                  (P("cup", (0, 0, 10, 8), 0.3), P("cup", (0, 0, 10, 6), 0.8)))
        # The lower-IoU box (0.6) wins because it has the higher score.
        self.assertEqual([(0, FP, None), (1, TP, 0)], outcomes(f))

    def test_equal_scores_break_ties_by_list_order(self) -> None:
        f = Frame("f", (G("cup", (0, 0, 10, 10)),),
                  (P("cup", (0, 0, 10, 10), 0.5), P("cup", (0, 0, 10, 10), 0.5)))
        self.assertEqual([(0, TP, 0), (1, FP, None)], outcomes(f))

    def test_prediction_takes_highest_iou_object(self) -> None:
        f = Frame("f", (G("cup", (0, 0, 10, 10)), G("cup", (2, 0, 12, 10))),
                  (P("cup", (2, 0, 12, 10), 0.9),))
        self.assertEqual([(0, TP, 1)], outcomes(f))

    def test_class_must_match(self) -> None:
        f = Frame("f", (G("cup", (0, 0, 10, 10)),), (P("bowl", (0, 0, 10, 10), 0.9),))
        self.assertEqual([(0, FP, None)], outcomes(f))

    def test_iou_threshold_is_inclusive(self) -> None:
        f = Frame("f", (G("cup", (0, 0, 10, 10)),), (P("cup", (0, 0, 10, 5), 0.9),))  # IoU exactly 0.5
        self.assertEqual([(0, TP, 0)], outcomes(f))
        self.assertEqual([(0, FP, None)], outcomes(f, 0.51))

    def test_unmatched_prediction_and_missed_object(self) -> None:
        f = Frame("f", (G("cup", (0, 0, 10, 10)),), (P("cup", (50, 50, 60, 60), 0.9),))
        self.assertEqual([(0, FP, None)], outcomes(f))
        r = evaluate_detection([f], operating_threshold=0.5)
        self.assertEqual((0, 1, 1), tuple(r["per_class"]["cup"]["operating_point"][k] for k in ("tp", "fp", "fn")))

    def test_ignore_region_absorbs_any_number_of_predictions(self) -> None:
        f = Frame("f", (G("cup", (0, 0, 100, 100), ignore=True),),
                  (P("cup", (10, 10, 20, 20), 0.9), P("cup", (30, 30, 40, 40), 0.8), P("bowl", (10, 10, 20, 20), 0.7)))
        self.assertEqual([(0, IGNORED, None), (1, IGNORED, None), (2, FP, None)], outcomes(f))
        r = evaluate_detection([f], operating_threshold=0.5)
        self.assertEqual(0, r["per_class"]["cup"]["ground_truth"])  # ignored GT is not a miss
        self.assertIsNone(r["per_class"]["cup"]["ap50"])

    def test_wildcard_ignore_region_applies_to_all_classes(self) -> None:
        f = Frame("f", (G("*", (0, 0, 100, 100), ignore=True),), (P("bowl", (10, 10, 20, 20), 0.7),))
        self.assertEqual([(0, IGNORED, None)], outcomes(f))

    def test_real_object_preferred_over_ignore_region(self) -> None:
        f = Frame("f", (G("cup", (0, 0, 100, 100), ignore=True), G("cup", (10, 10, 20, 20))),
                  (P("cup", (10, 10, 20, 20), 0.9),))
        self.assertEqual([(0, TP, 1)], outcomes(f))

    def test_empty_annotated_frame_makes_all_predictions_false(self) -> None:
        f = Frame("f", (), (P("cup", (0, 0, 10, 10), 0.9),))
        self.assertEqual([(0, FP, None)], outcomes(f))

    def test_unannotated_frames_are_skipped_not_scored(self) -> None:
        frames = [Frame("a", (G("cup", (0, 0, 10, 10)),), (P("cup", (0, 0, 10, 10), 0.9),)),
                  Frame("b", (), (P("cup", (0, 0, 10, 10), 0.99),), annotated=False)]
        r = evaluate_detection(frames, operating_threshold=0.5)
        self.assertEqual(1, r["summary"]["frames_skipped_unannotated"])
        self.assertEqual(0, r["per_class"]["cup"]["operating_point"]["fp"])
        self.assertEqual(1.0, r["per_class"]["cup"]["ap50"])

    def test_operating_threshold_is_strict(self) -> None:
        f = Frame("f", (G("cup", (0, 0, 10, 10)),), (P("cup", (0, 0, 10, 10), 0.55),))
        self.assertEqual(0, evaluate_detection([f], operating_threshold=0.55)["per_class"]["cup"]["operating_point"]["tp"])
        self.assertEqual(1, evaluate_detection([f], operating_threshold=0.549)["per_class"]["cup"]["operating_point"]["tp"])

    def test_lower_scored_predictions_cannot_change_higher_matches(self) -> None:
        rng = random.Random(4)
        for _ in range(200):
            gts = tuple(G("c", (x, 0, x + 10, 10)) for x in rng.sample(range(0, 60, 3), 4))
            preds = tuple(P("c", (x, 0, x + 10, 10), round(rng.random(), 2)) for x in rng.sample(range(0, 60, 2), 6))
            full = {m.index: m.outcome for m in match_frame(Frame("f", gts, preds))}
            top = [i for i, p in enumerate(preds) if p.score > 0.5]
            reduced = Frame("f", gts, tuple(preds[i] for i in top))
            sub = {top[m.index]: m.outcome for m in match_frame(reduced)}
            self.assertEqual({i: full[i] for i in top}, sub)


class APTests(unittest.TestCase):
    def test_hand_calculated_curve(self) -> None:
        # FP, TP, FP, TP over 2 positives -> envelope 0.5 everywhere
        self.assertAlmostEqual(0.5, average_precision([(0.95, False), (0.9, True), (0.8, False), (0.7, True)], 2))

    def test_perfect_and_zero(self) -> None:
        self.assertAlmostEqual(1.0, average_precision([(0.9, True), (0.8, True)], 2))
        self.assertAlmostEqual(0.0, average_precision([(0.9, False)], 3))
        self.assertAlmostEqual(0.0, average_precision([], 3))
        self.assertIsNone(average_precision([(0.9, False)], 0))

    def test_partial_recall_hand_calculated(self) -> None:
        # TP then FP, 2 positives: recall .5 at precision 1, never reaches 1.
        # 101 points: r=0..0.5 inclusive -> 51 points of precision 1 -> 51/101.
        self.assertAlmostEqual(51 / 101, average_precision([(0.9, True), (0.8, False)], 2))

    def test_more_true_positives_than_objects_is_an_error(self) -> None:
        with self.assertRaises(ScoringError):
            average_precision([(0.9, True), (0.8, True)], 1)


class FixtureTests(unittest.TestCase):
    def test_toy_fixture_matches_every_hand_calculated_value(self) -> None:
        r = evaluate_detection(fixtures.TOY_DETECTION_V1, operating_threshold=0.55)
        for key, expected in fixtures.TOY_DETECTION_V1_EXPECTED.items():
            with self.subTest(key=key):
                actual = fixtures.lookup(r, key)
                if isinstance(expected, float):
                    self.assertAlmostEqual(expected, actual, places=9)
                else:
                    self.assertEqual(expected, actual)

    def test_calibration_bins_and_empty(self) -> None:
        self.assertIsNone(calibration([], 10)["ece"])
        with self.assertRaises(ScoringError):
            calibration([], 0)


class ValidationTests(unittest.TestCase):
    def test_invalid_inputs_fail_loudly(self) -> None:
        for build in (
            lambda: G("cup", (0, 0, 0, 10)),
            lambda: G("cup", (0, 0, float("nan"), 10)),
            lambda: P("cup", (0, 0, 10, 10), 1.2),
            lambda: P("cup", (0, 0, 10, 10), float("nan")),
            lambda: G("", (0, 0, 10, 10)),
            lambda: Frame("x", (G("cup", (0, 0, 1, 1)),), annotated=False),
        ):
            with self.assertRaises(ScoringError):
                build()
        with self.assertRaises(ScoringError):
            evaluate_detection([], operating_threshold=0.5)
        with self.assertRaises(ScoringError):
            evaluate_detection([Frame("a"), Frame("a")], operating_threshold=0.5)
        with self.assertRaises(ScoringError):
            match_frame(Frame("a"), 0.0)


class AssignmentTests(unittest.TestCase):
    def test_lap_matches_exhaustive_oracle(self) -> None:
        rng = np.random.default_rng(7)
        for _ in range(300):
            r, c = rng.integers(1, 6, size=2)
            score = rng.random((r, c)) * (rng.random((r, c)) > 0.4)
            pairs, total = maximise(score)
            self.assertAlmostEqual(brute_force_maximise(score), total, places=9)
            self.assertEqual(len({a for a, _ in pairs}), len(pairs))
            self.assertEqual(len({b for _, b in pairs}), len(pairs))
            self.assertTrue(all(score[a, b] > 0 for a, b in pairs))

    def test_edge_cases(self) -> None:
        self.assertEqual(([], 0.0), maximise(np.zeros((0, 3))))
        self.assertEqual(([], 0.0), maximise(np.zeros((2, 2))))
        with self.assertRaises(ScoringError):
            maximise(np.array([[np.inf]]))


if __name__ == "__main__":
    unittest.main()
