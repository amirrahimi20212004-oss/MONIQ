"""Cached-detection equivalence: post-hoc rule and an end-to-end real-model check."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import cv2
import numpy as np

from second_sight_lab.detcache import CacheSpec, load_cache, posthoc_filter, save_cache
from second_sight_lab.errors import ScoringError

PROJECT = Path(__file__).resolve().parent.parent
MODEL, IMAGE = PROJECT / "yolo11n.pt", PROJECT / "camera1.jpg"


def rows(*scores, cls=0):
    return np.array([[i, 0, i + 10, 10, s, cls] for i, s in enumerate(scores)], dtype=np.float32)


class PosthocRuleTests(unittest.TestCase):
    def test_strict_threshold_and_top_k(self) -> None:
        out, exact, reasons = posthoc_filter(rows(0.9, 0.8, 0.55, 0.3), CacheSpec(), live_conf=0.55, live_max_det=1)
        np.testing.assert_allclose([0.9], out[:, 4], rtol=1e-6)
        self.assertTrue(exact, reasons)

    def test_floor_above_live_threshold_is_not_exact(self) -> None:
        _, exact, reasons = posthoc_filter(rows(0.9), CacheSpec(conf_floor=0.6), live_conf=0.55, live_max_det=10)
        self.assertFalse(exact)
        self.assertIn("floor", reasons[0])

    def test_truncated_cache_only_inexact_when_truncation_is_above_threshold(self) -> None:
        spec = CacheSpec(max_det=3)
        self.assertFalse(posthoc_filter(rows(0.9, 0.8, 0.7), spec, live_conf=0.55, live_max_det=10)[1])
        self.assertTrue(posthoc_filter(rows(0.9, 0.8, 0.1), spec, live_conf=0.55, live_max_det=10)[1])

    def test_tie_at_cut_and_agnostic_nms_are_flagged(self) -> None:
        self.assertFalse(posthoc_filter(rows(0.9, 0.8, 0.8), CacheSpec(), live_conf=0.5, live_max_det=2)[1])
        self.assertFalse(posthoc_filter(rows(0.9), CacheSpec(agnostic=True), live_conf=0.5, live_max_det=2)[1])
        self.assertFalse(posthoc_filter(rows(0.9), CacheSpec(), live_conf=0.5, live_max_det=2,
                                        nms_time_limit_hit=True)[1])

    def test_class_filter_and_order_check(self) -> None:
        mixed = np.vstack([rows(0.9, cls=1), rows(0.8, cls=2)])
        out, _, _ = posthoc_filter(mixed, CacheSpec(), live_conf=0.5, live_max_det=10, live_classes=[2])
        self.assertEqual([2.0], out[:, 5].tolist())
        with self.assertRaises(ScoringError):
            posthoc_filter(rows(0.5, 0.9), CacheSpec(), live_conf=0.1, live_max_det=10)

    def test_cache_round_trip_is_lossless(self) -> None:
        data = [np.random.default_rng(0).random((5, 6)).astype(np.float32), np.zeros((0, 6), np.float32)]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "c.npz"
            save_cache(path, data, {"model": "x"})
            back = load_cache(path)
            with self.assertRaises(ScoringError):
                save_cache(path, data, {})
        self.assertTrue(all(np.array_equal(a, b) for a, b in zip(data, back)))


@unittest.skipUnless(MODEL.exists() and IMAGE.exists(), "needs local yolo11n.pt and camera1.jpg")
class EndToEndEquivalenceTests(unittest.TestCase):
    def test_cached_pipeline_reproduces_live_tracking(self) -> None:
        from second_sight_lab.detcache import compare_live_and_cached
        image = cv2.imread(str(IMAGE))
        with tempfile.TemporaryDirectory() as tmp:
            video = Path(tmp) / "shifted.mp4"
            writer = cv2.VideoWriter(str(video), cv2.VideoWriter_fourcc(*"mp4v"), 15, image.shape[1::-1])
            for i in range(24):
                frame = np.zeros_like(image)
                shift = (i * 15) % 300
                frame[:, shift:] = image[:, : image.shape[1] - shift]
                if 10 <= i < 13:
                    frame[:] = 0  # empty frames exercise track loss and passthrough
                writer.write(frame)
            writer.release()
            stats = compare_live_and_cached(video, MODEL, 24, live_conf=0.25)
        self.assertGreater(stats["boxes_compared"], 0)
        self.assertEqual(stats["frames"], stats["detector_exact"])
        self.assertEqual(stats["frames"], stats["pipeline_exact"], stats["first_mismatches"])


if __name__ == "__main__":
    unittest.main()
