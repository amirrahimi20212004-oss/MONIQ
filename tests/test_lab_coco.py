"""SS-003 Phase 1 helpers: archive integrity, safe extraction, class map, exact conversion."""

from __future__ import annotations

import hashlib
import tempfile
import unittest
import zipfile
from pathlib import Path

import numpy as np

from second_sight_lab import coco
from second_sight_lab.errors import ScoringError

PROJECT = Path(__file__).resolve().parent.parent
ANNOTATIONS = coco.DATA_DIR / "raw" / "annotations" / "instances_val2017.json"


class IntegrityTests(unittest.TestCase):
    def test_s3_etag_single_and_multipart(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "f"
            data = bytes(range(256)) * 40  # 10,240 bytes
            path.write_bytes(data)
            self.assertEqual(hashlib.md5(data).hexdigest(), coco.s3_etag(path, part_size=1 << 20))
            parts = [hashlib.md5(data[i:i + 4096]).digest() for i in range(0, len(data), 4096)]
            self.assertEqual(hashlib.md5(b"".join(parts)).hexdigest() + "-3", coco.s3_etag(path, part_size=4096))

    def test_extraction_refuses_traversal_and_overwrite(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            bad = tmp / "bad.zip"
            with zipfile.ZipFile(bad, "w") as z:
                z.writestr("val2017/../../escape.jpg", b"x")
            with self.assertRaises(ScoringError):
                coco._safe_extract(bad, ("val2017/",), tmp / "out")
            good = tmp / "good.zip"
            with zipfile.ZipFile(good, "w") as z:
                z.writestr("val2017/a.jpg", b"x")
                z.writestr("other/b.jpg", b"y")
            out = coco._safe_extract(good, ("val2017/",), tmp / "out2")
            self.assertEqual(["a.jpg"], [p.name for p in out])
            self.assertFalse(out[0].stat().st_mode & 0o222)  # read-only
            with self.assertRaises(ScoringError):
                coco._safe_extract(good, ("val2017/",), tmp / "out2")


class ConversionTests(unittest.TestCase):
    def test_class_map_verifies_names(self) -> None:
        names = {0: "person", 1: "bicycle"}
        self.assertEqual([1, 2], coco.class_map(names, [{"id": 2, "name": "bicycle"}, {"id": 1, "name": "person"}]))
        with self.assertRaises(ScoringError):
            coco.class_map(names, [{"id": 1, "name": "person"}, {"id": 2, "name": "bike"}])

    def test_float32_corners_round_trip_exactly_through_xywh(self) -> None:
        rng = np.random.default_rng(0)
        rows = rng.uniform(0, 640, size=(500, 6)).astype(np.float32)
        rows[:, 2:4] = rows[:, 0:2] + rng.uniform(0, 300, size=(500, 2)).astype(np.float32)
        rows[:, 4], rows[:, 5] = 0.5, 0
        for det, row in zip(coco.to_coco_results([rows], [1], [1]), rows.astype(np.float64)):
            x, y, w, h = det["bbox"]
            self.assertEqual((x + w, y + h), (row[2], row[3]))

    def test_bootstrap_and_calibration_tables(self) -> None:
        ci = coco.bootstrap_pr([(1, 0, 1), (0, 1, 1), (2, 0, 2)], n_images=10, seed=3, resamples=500)
        self.assertEqual(ci, coco.bootstrap_pr([(1, 0, 1), (0, 1, 1), (2, 0, 2)], n_images=10, seed=3, resamples=500))
        self.assertTrue(0 <= ci["recall"][0] <= ci["recall"][1] <= 1)
        rows = coco.calibration_table([(0.55, True), (0.6, False), (0.99, True)])
        self.assertEqual([2, 0, 0, 0, 1], [r["detections"] for r in rows])

    @unittest.skipUnless(ANNOTATIONS.exists() and (PROJECT / "yolo11n.pt").exists(), "needs COCO annotations and model")
    def test_model_classes_match_coco_categories(self) -> None:
        import json

        from ultralytics import YOLO
        categories = json.loads(ANNOTATIONS.read_text())["categories"]
        mapping = coco.class_map(YOLO(str(PROJECT / "yolo11n.pt")).names, categories)
        self.assertEqual(80, len(set(mapping)))
        self.assertEqual((1, 90), (mapping[0], mapping[-1]))


if __name__ == "__main__":
    unittest.main()
