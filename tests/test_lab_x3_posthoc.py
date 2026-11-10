"""SS-PERCEPTION-001 X3 post hoc per-class breakdown: counting, paired resampling and refusals.

No weights, images or datasets: detections and ground truth are synthetic.
"""

from __future__ import annotations

import os
import unittest
from unittest import mock

import numpy as np

from second_sight_lab import x1, x3, x3_posthoc as ph
from second_sight_lab.errors import ScoringError
from second_sight_lab.schema import GroundTruth

NAMES = {0: "cup", 1: "bowl", 2: "cell phone", 3: "chair", 4: "tie"}


class CountingTests(unittest.TestCase):
    def image(self):
        gts = (GroundTruth("cup", (0, 0, 100, 100)), GroundTruth("bowl", (200, 0, 300, 100)),
               GroundTruth("cell phone", (400, 0, 450, 100)), GroundTruth("chair", (0, 300, 100, 400), ignore=True))
        rows = np.array([[0, 0, 100, 100, 0.9, 0],        # cup TP, confident
                         [200, 0, 300, 100, 0.8, 0],      # cup claimed on a bowl: confusion, confident
                         [400, 0, 450, 100, 0.6, 2],      # cell phone TP, not confident
                         [600, 600, 700, 700, 0.7, 3],    # chair on background
                         [10, 310, 90, 390, 0.95, 3],     # chair inside a crowd region: ignored
                         [500, 500, 550, 550, 0.9, 4]],   # tie: neither a reported nor a primary class
                        dtype=np.float32)
        return gts, rows

    def test_per_class_and_pooled_counts(self):
        per_class, pooled = ph.image_breakdown(*self.image(), NAMES)
        table = {label: dict(zip(ph.FIELDS, per_class[k])) for k, label in enumerate(ph.CLASSES)}
        self.assertEqual({"tp": 1, "fp": 1, "confusion": 1, "gt": 1}, table["cup"])
        self.assertEqual({"tp": 1, "fp": 0, "confusion": 0, "gt": 1}, table["cell phone"])
        self.assertEqual({"tp": 0, "fp": 1, "confusion": 0, "gt": 0}, table["chair"])  # crowd GT and claim ignored
        self.assertEqual({"tp": 0, "fp": 0, "confusion": 0, "gt": 0}, table["bottle"])
        # pooled primary classes: cup TP, cup confusion, phone TP, chair background = 4 claims, 1 confusion;
        # score >= 0.75: cup TP and cup confusion
        self.assertEqual([4, 1, 2, 1], pooled.tolist())

    def test_summarise(self):
        per_class, _ = ph.image_breakdown(*self.image(), NAMES)
        s = ph.summarise(np.stack([per_class, per_class]))
        self.assertEqual((2, 2, 2, 2), (s["cup"]["tp"], s["cup"]["fp"], s["cup"]["confusion"], s["cup"]["gt"]))
        self.assertEqual((0.5, 1.0), (s["cup"]["precision"], s["cup"]["recall"]))
        self.assertIsNone(s["bottle"]["recall"])


class ResamplingTests(unittest.TestCase):
    def test_resampled_sums_match_the_registered_index_draw(self):
        rng = np.random.default_rng(1)
        m = rng.integers(0, 5, size=(250, 3)).astype(float)
        idx = np.random.default_rng(x3.BOOTSTRAP["seed"]).integers(0, 250, size=(x3.BOOTSTRAP["resamples"], 250))
        self.assertTrue(np.array_equal(m[idx].sum(axis=1), ph.resampled_sums(m)))

    def test_recall_gain_interval(self):
        base = np.zeros((300, len(ph.CLASSES), len(ph.FIELDS)))
        base[:, :, 3] = 4
        base[:, :, 0] = 1
        self.assertEqual([0.0, 0.0], ph.recall_gain_ci(base, base.copy())["cup"])
        better = base.copy()
        better[:, 1, 0] = 2  # cup: recall 25% -> 50%
        out = ph.recall_gain_ci(base, better)
        self.assertEqual([25.0, 25.0], out["cup"])
        self.assertEqual([0.0, 0.0], out["chair"])

    def test_confusion_summary(self):
        pooled = np.tile(np.array([10.0, 1.0, 5.0, 0.0]), (400, 1))
        s = ph.confusion_summary(pooled)
        self.assertEqual((4000, 400), (s["all_live_claims"]["claims"], s["all_live_claims"]["confusion"]))
        self.assertAlmostEqual(10.0, s["all_live_claims"]["share_percent"])
        self.assertEqual([10.0, 10.0], [round(v, 9) for v in s["all_live_claims"]["share_percent_ci95"]])
        self.assertAlmostEqual(1000.0, s["all_live_claims"]["per_1000_images"])
        self.assertEqual(0.0, s["confident_claims"]["share_percent"])
        worse = pooled.copy()
        worse[:, 1] = 2.0
        rise = ph.confusion_summary(worse, pooled)["all_live_claims"]["share_rise_points_vs_A0_ci95"]
        self.assertEqual([10.0, 10.0], [round(v, 9) for v in rise])


class RefusalTests(unittest.TestCase):
    def test_refuses_without_supervisor(self):
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop(x1.SUPERVISOR_ENV, None)
            with self.assertRaises(ScoringError):
                ph.stage_per_class("nowhere")

    def test_refuses_when_x3_is_not_approved(self):
        with mock.patch.dict(os.environ, {x1.SUPERVISOR_ENV: "test"}), mock.patch.object(x3, "X3_RULE_APPROVED", False):
            with self.assertRaises(ScoringError):
                ph.stage_per_class("nowhere")


if __name__ == "__main__":
    unittest.main()
