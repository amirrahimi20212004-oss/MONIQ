"""SS-PERCEPTION-001 X3: arm registry, split, prefix precision curve, bootstrap and gates.

No weights, images or datasets: detections and ground truth are synthetic.
"""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

from second_sight_lab import coco, x1, x3
from second_sight_lab.detcache import CacheSpec, posthoc_filter
from second_sight_lab.errors import ScoringError
from second_sight_lab.schema import GroundTruth

NAMES = {0: "cup", 1: "bowl", 2: "person", 3: "chair", 4: "tie"}  # "tie" is not a primary class


def synthetic_image(rng, n_gt=4, n_pred=14):
    gts, areas = [], []
    for _ in range(n_gt):
        x, y, w, h = rng.uniform(0, 400), rng.uniform(0, 400), rng.uniform(5, 150), rng.uniform(5, 150)
        gts.append(GroundTruth(NAMES[int(rng.integers(0, 5))], (x, y, x + w, y + h), ignore=bool(rng.random() < 0.1)))
        areas.append(w * h)
    rows = []
    for _ in range(n_pred):
        if gts and rng.random() < 0.7:
            g = gts[int(rng.integers(0, len(gts)))].box
            jitter = rng.normal(0, 8, 4)
            box = [g[0] + jitter[0], g[1] + jitter[1], max(g[0] + jitter[0] + 1, g[2] + jitter[2]),
                   max(g[1] + jitter[1] + 1, g[3] + jitter[3])]
        else:
            x, y = rng.uniform(0, 400), rng.uniform(0, 400)
            box = [x, y, x + rng.uniform(5, 100), y + rng.uniform(5, 100)]
        rows.append(box + [float(rng.uniform(0.01, 0.99)), float(rng.integers(0, 5))])
    rows = np.array(rows, dtype=np.float32)
    rows = rows[np.argsort(-rows[:, 4], kind="stable")]
    return tuple(gts), areas, rows


class RegistryTests(unittest.TestCase):
    def test_arms(self):
        self.assertEqual(("A0", "A1", "A2", "A3"), tuple(x3.ARMS))
        self.assertEqual("0ebbc80d4a7680d14987a577cd21342b65ecfd94632bd9a8da63ae6417644ee1", x3.ARMS["A0"]["sha256"])
        self.assertTrue(all(a["imgsz"] == 640 for a in x3.ARMS.values()))
        self.assertEqual(91, len(x3.THRESHOLD_GRID))
        self.assertIn(0.55, x3.THRESHOLD_GRID)

    def test_weights_check(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "yolo11s.pt"
            with self.assertRaises(ScoringError):
                x3.verify_weights("A1", path)
            path.write_bytes(b"x" * 10)
            with self.assertRaises(ScoringError):
                x3.verify_weights("A1", path)

    def test_stages_refuse_without_supervisor(self):
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop(x1.SUPERVISOR_ENV, None)
            with self.assertRaises(ScoringError):
                x3.stage_infer("A1")
            with self.assertRaises(ScoringError):
                x3.stage_evaluate([])

    def test_not_approved_refuses(self):
        with mock.patch.dict(os.environ, {x1.SUPERVISOR_ENV: "test"}), mock.patch.object(x3, "X3_RULE_APPROVED", False):
            with self.assertRaises(ScoringError):
                x3.stage_infer("A1")
            with self.assertRaises(ScoringError):
                x3.stage_evaluate([])

    def test_a0_needs_reference(self):
        with mock.patch.dict(os.environ, {x1.SUPERVISOR_ENV: "test"}), mock.patch.object(x3, "X3_RULE_APPROVED", True):
            with self.assertRaises(ScoringError):
                x3.stage_infer("A0")


class SplitTests(unittest.TestCase):
    def test_halves_are_deterministic_disjoint_and_complete(self):
        ids = list(range(1, 5001))
        a, b = x3.split_halves(ids)
        self.assertEqual((2500, 2500), (len(a), len(b)))
        self.assertFalse(set(a) & set(b))
        self.assertEqual(set(ids), set(a) | set(b))
        self.assertEqual((a, b), x3.split_halves(list(reversed(ids))))


class ScoringTests(unittest.TestCase):
    def test_prefix_precision_curve_equals_direct_scoring(self):
        rng = np.random.default_rng(7)
        images = [synthetic_image(rng) for _ in range(60)]
        curve = x3.precision_curve([g for g, _, _ in images], [r for _, _, r in images], NAMES)
        spec = CacheSpec()
        for t in (0.05, 0.2, 0.55, 0.8, 0.95):
            per = [x3.image_counts(g, a, posthoc_filter(r, spec, live_conf=t, live_max_det=10)[0], NAMES)
                   for g, a, r in images]
            direct = x3.pooled(x3.count_matrix(per))["precision"]
            if direct is None:
                self.assertIsNone(curve[t])
            else:
                self.assertAlmostEqual(direct, curve[t], places=12)

    def test_image_counts_by_size(self):
        gts = (GroundTruth("cup", (0, 0, 20, 20)), GroundTruth("cup", (100, 100, 300, 300)),
               GroundTruth("tie", (400, 400, 450, 450)))
        rows = np.array([[100, 100, 300, 300, 0.9, 0], [0, 0, 20, 20, 0.8, 1], [400, 400, 450, 450, 0.7, 4]],
                        dtype=np.float32)
        c = x3.image_counts(gts, [400.0, 40000.0, 2500.0], rows, NAMES)
        self.assertEqual((1, 1, 1, 2), (c["tp"], c["fp"], c["confusion"], c["gt"]))  # tie excluded
        self.assertEqual((1, 0, 1, 1), (c["gt_small"], c["tp_small"], c["gt_large"], c["tp_large"]))

    def test_choose_threshold(self):
        curve = {t: 0.5 + 0.4 * t for t in x3.THRESHOLD_GRID}
        self.assertEqual(0.5, x3.choose_threshold(curve, 0.7))
        self.assertIsNone(x3.choose_threshold(curve, 0.99))

    def test_paired_bootstrap(self):
        k = {key: i for i, key in enumerate(x3.KEYS)}
        base = np.zeros((200, len(x3.KEYS)))
        base[:, k["gt"]] = 10
        base[:, k["tp"]] = 5
        base[:, k["claims"]] = 6
        same = x3.paired_bootstrap(base, base.copy())
        self.assertEqual([0.0, 0.0], same["recall_gain_points_ci95"])
        better = base.copy()
        better[:, k["tp"]] = 6
        self.assertAlmostEqual(10.0, x3.paired_bootstrap(base, better)["recall_gain_points_ci95"][0])


class GateTests(unittest.TestCase):
    def arm(self, gain=4.0, ci=(1.0, 7.0), rise=(-0.3, 0.4), latency=60.0, rss=900.0, eq="EXACT", window=True):
        return {"weights_verified": True, "live_equivalence": eq, "map_in_window": window,
                "latency_live_median_ms": latency, "peak_rss_mb": rss,
                "matched": {"recall_gain_points": gain, "bootstrap": {"recall_gain_points_ci95": list(ci),
                                                                      "confusion_share_rise_points_ci95": list(rise)}}}

    def test_all_pass(self):
        g = x3.gate_arm(self.arm(), {"latency_live_median_ms": 30.0}, True)
        self.assertTrue(g["shortlisted"])
        self.assertEqual(2.0, g["latency_ratio"])

    def test_each_gate_can_fail(self):
        base = {"latency_live_median_ms": 30.0}
        self.assertFalse(x3.gate_arm(self.arm(), base, False)["G0"])
        self.assertFalse(x3.gate_arm(self.arm(eq="NOT EQUIVALENT"), base, True)["G0"])
        self.assertFalse(x3.gate_arm(self.arm(window=False), base, True)["G0"])
        self.assertFalse(x3.gate_arm(self.arm(gain=2.9), base, True)["G1"])
        self.assertFalse(x3.gate_arm(self.arm(ci=(-0.1, 6.0)), base, True)["G1"])
        self.assertFalse(x3.gate_arm(self.arm(rise=(0.0, 0.51)), base, True)["G2"])
        self.assertFalse(x3.gate_arm(self.arm(latency=90.1), base, True)["G3"])
        self.assertFalse(x3.gate_arm(self.arm(rss=3001.0), base, True)["G3"])
        self.assertTrue(x3.gate_arm(self.arm(latency=90.0, rise=(0.0, 0.5)), base, True)["shortlisted"])

    def test_no_matched_threshold_fails_g1_and_g2(self):
        a = self.arm()
        a["matched"] = {"threshold": None}
        g = x3.gate_arm(a, {"latency_live_median_ms": 30.0}, True)
        self.assertFalse(g["G1"] or g["G2"] or g["shortlisted"])


if __name__ == "__main__":
    unittest.main()


class EndToEndEvaluateTests(unittest.TestCase):
    """x3-evaluate on a synthetic 20-image COCO-format dataset with fake infer runs (no real data or weights)."""

    def test_evaluate_runs_and_gates(self):
        import json

        from second_sight_lab import manifest
        from second_sight_lab.detcache import save_cache

        rng = np.random.default_rng(3)
        cat_names = [NAMES.get(i, f"x{i}") for i in range(80)]
        images, anns, frames = [], [], []
        for i in range(1, 21):
            images.append({"id": i, "file_name": f"{i}.jpg", "width": 640, "height": 480, "license": 1})
            gts, areas, rows = synthetic_image(rng)
            for g, area in zip(gts, areas):
                x1_, y1_, x2_, y2_ = g.box
                anns.append({"id": len(anns) + 1, "image_id": i, "category_id": cat_names.index(g.label) + 1,
                             "bbox": [x1_, y1_, x2_ - x1_, y2_ - y1_], "area": (x2_ - x1_) * (y2_ - y1_),
                             "iscrowd": int(g.ignore)})
            frames.append(rows)
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            (tmp / "data" / "raw" / "annotations").mkdir(parents=True)
            (tmp / "data" / "raw" / "annotations" / "instances_val2017.json").write_text(json.dumps(
                {"images": images, "annotations": anns, "licenses": [{"id": 1, "name": "x"}],
                 "categories": [{"id": k + 1, "name": n} for k, n in enumerate(cat_names)]}))
            runs = {}
            for j, arm in enumerate(("A0", "A1", "A2", "A3")):
                d = tmp / f"infer-{arm}"
                d.mkdir()
                rows = [r + np.array([0, 0, 0, 0, 0, 0], np.float32) for r in frames]
                for r in rows:
                    r[:, 4] = np.minimum(r[:, 4] + 0.02 * j, 1.0)
                rows = [r[np.argsort(-r[:, 4], kind="stable")] for r in rows]
                live = [posthoc_filter(r, CacheSpec(), live_conf=0.55, live_max_det=10)[0] for r in rows]
                save_cache(d / "c.npz", rows, {})
                save_cache(d / "l.npz", live, {})
                lat = {"total": {"median_ms": 30.0 * (1 + j)}}
                (d / "inference.json").write_text(json.dumps({
                    "weights": {"sha256": x3.ARMS[arm]["sha256"]}, "head": {"type": "Detect", "end2end": False},
                    "cache": {"path": str(d / "c.npz"), "sha256": manifest.sha256_file(d / "c.npz")},
                    "live": {"path": str(d / "l.npz"), "sha256": manifest.sha256_file(d / "l.npz")},
                    "live_equivalence": {"verdict": "EXACT"},
                    "class_map": {"model_index_to_coco_id": list(range(1, 81))},
                    "latency_live_settings": lat, "latency_cache_settings": lat, "peak_rss_mb": 500.0,
                    "reproduction": {"bitwise_identical": True} if arm == "A0" else None}))
                runs[arm] = d
            fake = lambda sup, arm: runs[arm]  # noqa: E731
            with mock.patch.object(x3, "_supervised_infer", fake), \
                    mock.patch.dict(os.environ, {x1.SUPERVISOR_ENV: "test"}), \
                    mock.patch.object(x3, "X3_RULE_APPROVED", True), \
                    mock.patch.object(x3, "MAP_WINDOW", (-100.0, 100.0)):
                path = x3.stage_evaluate([tmp] * 4, results_dir=tmp / "results", data_dir=tmp / "data")
            out = json.loads((path / "metrics.json").read_text())
            self.assertEqual(["A1", "A2", "A3"], sorted(out["gates"]))
            self.assertTrue(out["a0_reproduces_x1"])
            self.assertEqual(0.55, out["arms"]["A0"]["matched"]["threshold"])
            self.assertGreater(out["gates"]["A3"]["latency_ratio"], 3.0)  # 120 ms vs 30 ms
            self.assertFalse(out["gates"]["A3"]["G3"])
            self.assertIn("Shortlist", (path / "report.md").read_text())
            manifest.verify_run(path)
