"""SS-PERCEPTION-002 P2-A: synthetic tests only. No download, model load or inference is reachable."""

from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

from second_sight_lab import p2a
from second_sight_lab import x4
from second_sight_lab import x4_design as d
from second_sight_lab.errors import ScoringError
from tests.test_lab_x4_stages import Forbidden


def obj(box, **groups):
    g = {k: False for k in ("F", "OOV", "OOV_strict", "OOV_coco_ambiguous", "OOV_o365", "OOV_not_o365", "H")}
    g.update(groups)
    area = (box[2] - box[0]) * (box[3] - box[1])
    return {"xyxy": list(box), "groups": g, "size": p2a.size_group(area), "area": area}


class SplitTests(unittest.TestCase):
    def test_frozen_constants(self):
        self.assertEqual(p2a.SIZES, {"p2dev": 614, "p2test": 631})
        self.assertEqual(p2a.DIGESTS["p2dev"][:8], "ea0c91a5")
        self.assertEqual((p2a.TIME_CAP_S, p2a.DOWNLOAD_CAP, p2a.RSS_CAP_MB, p2a.LATENCY_CAP_S), (3600, 150_000_000, 3000, 0.5))
        self.assertEqual((p2a.A1_MARGIN, p2a.A2_MARGIN, p2a.ALPHA, p2a.PRIMARY_K, p2a.MATCH_IOU), (0.10, 0.0, 0.025, 10, 0.5))
        self.assertEqual(p2a.PREDICT, {"imgsz": 640, "conf": 0.001, "iou": 0.7, "max_det": 300, "agnostic_nms": True,
                                       "retina_masks": False})
        self.assertEqual(sum(m["bytes"] for m in p2a.MODELS.values()), 93_470_867)
        self.assertLess(sum(m["bytes"] for m in p2a.MODELS.values()), p2a.DOWNLOAD_CAP)

    def test_require_p2dev_refuses_p2test_and_x4_holdout(self):
        dev = [i for i in range(1, 3000) if d.split_of(i) == "dev"]
        p2t = next(i for i in dev if p2a.p2_part(i) == "p2test")
        p2d = next(i for i in dev if p2a.p2_part(i) == "p2dev")
        hold = next(i for i in range(1, 3000) if d.split_of(i) == "holdout")
        p2a.require_p2dev([p2d])
        for bad in (p2t, hold):
            with self.assertRaises(ScoringError):
                p2a.require_p2dev([p2d, bad])


class MatchingTests(unittest.TestCase):
    def test_one_to_one_counts_each_object_once(self):
        iou = np.array([[0.9, 0.0], [0.8, 0.0], [0.7, 0.0]])          # three proposals on one object
        self.assertEqual(p2a.match_one_to_one(iou).tolist(), [True, False])
        self.assertEqual(p2a.match_any(iou).tolist(), [True, False])

    def test_one_proposal_cannot_recall_two_objects(self):
        iou = np.array([[0.6, 0.55]])
        self.assertEqual(int(p2a.match_one_to_one(iou).sum()), 1)
        self.assertEqual(int(p2a.match_any(iou).sum()), 2)               # the sensitivity rule differs

    def test_rank_order_matters_greedily(self):
        iou = np.array([[0.6, 0.9], [0.0, 0.7]])                         # proposal 0 takes object 1 (highest IoU)
        self.assertEqual(p2a.match_one_to_one(iou).tolist(), [False, True])

    def test_threshold_is_inclusive(self):
        self.assertTrue(p2a.match_one_to_one(np.array([[0.5]]))[0])
        self.assertFalse(p2a.match_one_to_one(np.array([[0.4999]]))[0])

    def test_box_iou(self):
        m = p2a.box_iou_matrix(np.array([[0, 0, 10, 10]], float), np.array([[0, 0, 10, 10], [5, 0, 15, 10], [20, 20, 30, 30]], float))
        np.testing.assert_allclose(m, [[1.0, 50 / 150, 0.0]])


class BudgetTests(unittest.TestCase):
    def test_top_k_and_recall_by_group(self):
        gt = [obj((0, 0, 10, 10), F=True), obj((20, 0, 30, 10), OOV=True, OOV_strict=True), obj((40, 0, 50, 10), OOV=True, H=True)]
        rows = p2a.ranked(np.array([[40, 0, 50, 10, 0.2], [0, 0, 10, 10, 0.9], [20, 0, 30, 10, 0.5]]))
        self.assertEqual(rows[:, 4].tolist(), [0.9, 0.5, 0.2])
        r1 = p2a.image_recall(rows, gt, 1)
        self.assertEqual((r1["all"], r1["F"], r1["OOV"]), ((1, 3), (1, 1), (0, 2)))
        r3 = p2a.image_recall(rows, gt, 3)
        self.assertEqual((r3["OOV"], r3["H"], r3["OOV_strict"], r3["small"]), ((2, 2), (1, 1), (1, 1), (3, 3)))

    def test_ranked_drops_invalid(self):
        r = p2a.ranked(np.array([[5, 5, 1, 1, 0.9], [0, 0, 2, 2, np.nan], [0, 0, 2, 2, 0.4]]))
        self.assertEqual(len(r), 1)
        self.assertEqual(p2a.ranked(np.zeros((0, 5))).shape, (0, 5))

    def test_agnostic_nms(self):
        rows = np.array([[0, 0, 10, 10, 0.9], [0, 0, 10, 9.5, 0.8], [20, 20, 30, 30, 0.7]])
        kept = p2a.agnostic_nms(rows)
        self.assertEqual(kept[:, 4].tolist(), [0.9, 0.7])


class UnionTests(unittest.TestCase):
    def test_union_keeps_b0_first_and_adds_only_non_overlapping(self):
        b0 = np.array([[0, 0, 10, 10, 0.6]])
        cand = np.array([[0, 0, 10, 10, 0.99], [20, 0, 30, 10, 0.5], [40, 0, 50, 10, 0.4], [60, 0, 70, 10, 0.3]])
        rows, added = p2a.union_rows(b0, cand, k_add=2)
        self.assertEqual(added, 2)
        self.assertEqual(rows[0].tolist(), b0[0].tolist())
        self.assertEqual(rows[1:, 0].tolist(), [20, 40])

    def test_union_never_loses_a_b0_match(self):
        rng = np.random.default_rng(1)
        for _ in range(200):
            gt = [obj(tuple(np.r_[xy, xy + rng.uniform(5, 30, 2)]), F=True) for xy in rng.uniform(0, 100, (5, 2))]
            b0 = p2a.ranked(np.c_[rng.uniform(0, 100, (4, 2)), rng.uniform(0, 100, (4, 2)) + 120, rng.uniform(0.55, 1, 4)])
            b0 = np.r_[b0, [[*g["xyxy"], 0.7] for g in gt[:2]]]
            b0 = p2a.ranked(b0)
            cand = p2a.ranked(np.c_[rng.uniform(0, 100, (30, 2)), rng.uniform(0, 100, (30, 2)) + 130, rng.uniform(0, 1, 30)])
            u, _ = p2a.union_rows(b0, cand, 10)
            self.assertGreaterEqual(p2a.image_recall(u, gt, 20)["F"][0], p2a.image_recall(b0, gt, 10)["F"][0])


class StatsTests(unittest.TestCase):
    def test_holm_step_down(self):
        rng = np.random.default_rng(0)
        dists = {"C1": rng.normal(0.20, 0.02, 2000), "C2": rng.normal(0.11, 0.02, 2000), "C3": rng.normal(0.30, 0.02, 2000)}
        h = p2a.holm(dists, 0.10, strict=False)
        self.assertTrue(h["C3"]["pass"]); self.assertTrue(h["C1"]["pass"]); self.assertFalse(h["C2"]["pass"])
        # C1 and C3 tie at the minimum bootstrap p (1/2001); the frozen tie-break is the arm name
        self.assertAlmostEqual(h["C1"]["holm_level"], 0.025 / 3)
        self.assertAlmostEqual(h["C3"]["holm_level"], 0.025 / 2)
        self.assertAlmostEqual(h["C2"]["holm_level"], 0.025 / 1)
        dists["C3"] = rng.normal(0.0, 0.02, 2000)                        # smallest p fails -> everything fails after it
        h2 = p2a.holm({"C1": rng.normal(0.09, 0.001, 2000), "C2": rng.normal(0.5, 0.01, 2000)}, 0.10, strict=False)
        self.assertTrue(h2["C2"]["pass"]); self.assertFalse(h2["C1"]["pass"])

    def test_a2_is_strict(self):
        h = p2a.holm({"C1": np.zeros(2000)}, 0.0, strict=True)
        self.assertFalse(h["C1"]["pass"])
        h = p2a.holm({"C1": np.zeros(2000)}, 0.0, strict=False)
        self.assertTrue(h["C1"]["pass"])

    def test_recall_diff_and_weights(self):
        W = p2a.boot_weights(5)
        self.assertTrue(np.array_equal(W, p2a.boot_weights(5)))
        p, dd = p2a.recall_diff(W, np.array([1, 1, 1, 0, 0.]), np.zeros(5), np.ones(5))
        self.assertAlmostEqual(p, 0.6)
        self.assertEqual(dd.shape, (2000,))

    def test_gate_decision_and_best(self):
        ok = {"pass": True}
        a1 = {"C1": {"pass": True, "point": 0.12}, "C2": {"pass": True, "point": 0.20}, "C3": {"pass": False, "point": 0.3}}
        a2 = {c: ok for c in p2a.CANDIDATES}; a3 = {c: ok for c in p2a.CANDIDATES}
        a4 = {"C1": {"level": "PASS"}, "C2": {"level": "FAIL"}, "C3": {"level": "PASS"}}
        r = p2a.gate_decision(a1, a2, a3, a4)
        self.assertEqual((r["passing"], r["best"]), (["C1"], "C1"))
        a4["C2"]["level"] = "PASS"
        self.assertEqual(p2a.gate_decision(a1, a2, a3, a4)["best"], "C2")
        r = p2a.gate_decision({c: {"pass": False, "point": 0} for c in p2a.CANDIDATES}, a2, a3, a4)
        self.assertIsNone(r["best"])
        self.assertTrue(r["decision"].startswith("STOP"))


class GroupTests(unittest.TestCase):
    def test_object_groups_and_o365_normalisation(self):
        from tests.test_lab_x4 import CATS, CID
        cats = [dict(c, synonyms=[c["name"]]) for c in CATS]
        g = p2a.object_groups(cats, {"lamp", "toilet tissue"})
        self.assertTrue(g[CID["mug"]]["F"]); self.assertFalse(g[CID["mug"]]["OOV"])
        self.assertTrue(g[CID["lamp"]]["OOV_strict"]); self.assertTrue(g[CID["lamp"]]["OOV_o365"])
        self.assertTrue(g[CID["toilet_tissue"]]["H"]); self.assertTrue(g[CID["toilet_tissue"]]["OOV_o365"])
        self.assertTrue(g[CID["table"]]["OOV_coco_ambiguous"]); self.assertFalse(g[CID["table"]]["OOV_strict"])
        self.assertEqual(p2a.normalise("Flip-flop_(sandal)"), "flip flop")

    @unittest.skipUnless(__import__("importlib").util.find_spec("cv2"), "OpenCV is installed only in .venv-x4")
    def test_mask_iou(self):
        gt = [{"segmentation": [[0, 0, 10, 0, 10, 10, 0, 10]]}]
        m = p2a.mask_iou_matrix([np.array([[0, 0], [10, 0], [10, 10], [0, 10]], float)], gt, 20, 20)
        self.assertGreater(m[0, 0], 0.95)


class B2Tests(unittest.TestCase):
    def test_b2_reads_only_p2dev_keys(self):
        dev = [i for i in range(1, 4000) if d.split_of(i) == "dev"]
        p2d = [i for i in dev if p2a.p2_part(i) == "p2dev"][:3]
        p2t = [i for i in dev if p2a.p2_part(i) == "p2test"][:2]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "lab_results" / "20990101T000000Z-x4-infer-ab").mkdir(parents=True)
            cdir = root / "c"; cdir.mkdir()
            np.savez_compressed(cdir / "chunk000.npz", **{str(i): np.array([[0, 0, 5, 5, 0.9, 3]], float) for i in p2d + p2t})
            run = root / "lab_results" / "20990101T000000Z-x4-infer-ab"
            from second_sight_lab.manifest import sha256_file
            (run / "infer.json").write_text(json.dumps({"split": "dev", "cache_dir": str(cdir),
                                                        "chunks": {"0": sha256_file(cdir / "chunk000.npz")}}))
            read = []
            real_load = np.load

            class Spy:
                def __init__(self, z): self.z = z; self.files = z.files
                def __getitem__(self, k): read.append(k); return self.z[k]
                def __enter__(self): return self
                def __exit__(self, *a): self.z.close()

            with mock.patch.object(x4, "PROJECT_DIR", root), mock.patch.object(p2a, "verify_run", return_value={}), \
                    mock.patch.object(p2a.np, "load", side_effect=lambda *a, **k: Spy(real_load(*a, **k))), Forbidden():
                out = p2a.load_b2(sorted(p2d))
            self.assertEqual(sorted(out), sorted(p2d))
            self.assertFalse({str(i) for i in p2t} & set(read))          # P2-TEST rows never read


class GuardTests(unittest.TestCase):
    def test_stages_refuse_unsupervised_and_unapproved(self):
        with mock.patch.dict(os.environ, {}, clear=False), Forbidden():
            os.environ.pop(x4.SUPERVISOR_ENV, None)
            for call in (p2a.stage_setup, lambda: p2a.stage_infer("C1"), p2a.stage_score):
                with self.assertRaises(ScoringError):
                    call()
            with mock.patch.object(p2a, "P2A_APPROVED", False), mock.patch.dict(os.environ, {x4.SUPERVISOR_ENV: "s"}):
                with self.assertRaises(ScoringError):
                    p2a.require()

    def test_routing_calls_exactly_one_stage_never_e3_or_x4(self):
        from second_sight_lab import __main__ as cli, ss005_e3, x4_stages
        stages = {"p2a-setup": ("stage_setup", []), "p2a-infer": ("stage_infer", ["C2"]), "p2a-score": ("stage_score", [])}
        with tempfile.TemporaryDirectory() as tmp, Forbidden(), \
                mock.patch.object(ss005_e3, "stage_e3", side_effect=AssertionError("E3")), \
                mock.patch.multiple(x4_stages, **{n: mock.Mock(side_effect=AssertionError("X4")) for n in
                                                  ("stage_fetch", "stage_embed", "stage_infer", "stage_calibrate", "stage_score")}), \
                mock.patch.object(cli, "verify_run", return_value={}), mock.patch.object(p2a, "RESULTS", Path(tmp)), \
                mock.patch.object(p2a, "remaining_time_s", return_value=3000.0):
            for stage, (fn, extra) in stages.items():
                cap = {}
                def fake_sup(command, **kw):
                    cap["c"], cap["kw"] = command, kw
                    return Path(tmp), {"exit_code": 0, "aborted": False, "abort_reason": None, "child_run": None,
                                       "duration_s": 0.0, "min_free_percent": 90, "max_child_peak_rss_mb": 1.0}
                with mock.patch.object(x4, "supervise", side_effect=fake_sup):
                    self.assertEqual(cli.main(["p2a-run", stage, *extra]), 0)
                self.assertEqual(cap["c"][1:], ["-m", "second_sight_lab", stage, *extra])
                self.assertEqual((cap["kw"]["kind"], cap["kw"]["time_limit_s"], cap["kw"]["results_dir"]), ("p2a", 3000.0, Path(tmp)))
                mocks = {n: mock.MagicMock(return_value=Path(tmp)) for n, _ in stages.values()}
                with mock.patch.multiple(p2a, **mocks):
                    self.assertEqual(cli.main(cap["c"][3:]), 0)
                for n, m in mocks.items():
                    self.assertEqual(m.call_count, 1 if n == fn else 0, f"{stage}->{n}")

    def test_time_ledger(self):
        from tests.test_lab_x4_stages import fake_run
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(p2a, "RESULTS", Path(tmp)):
            fake_run(Path(tmp), "x4-supervisor", {"k": 1}, {"supervisor.json": {"duration_s": 600.0, "exit_code": 0,
                                                                                "label": "p2a-infer C1", "max_child_peak_rss_mb": 900.0}})
            self.assertEqual(p2a.remaining_time_s(), 3000.0)
            self.assertEqual(p2a.supervisor_rss(), {"p2a-infer C1": 900.0})   # A4 reads the real supervisor records
            fake_run(Path(tmp), "x4-supervisor", {"k": 2}, {"supervisor.json": {"duration_s": 3000.0, "exit_code": 0,
                                                                                "label": "p2a-setup"}})
            with self.assertRaises(ScoringError):
                p2a.remaining_time_s()


if __name__ == "__main__":
    unittest.main()
