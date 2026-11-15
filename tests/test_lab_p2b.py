"""SS-PERCEPTION-002 P2-B tool and scorer: synthetic fixtures only (no image, download, model or annotation)."""

from __future__ import annotations

import copy
import unittest
from pathlib import Path

import numpy as np

from second_sight_lab import p2a, p2b
from second_sight_lab import p2b_synthetic as syn
from second_sight_lab.errors import ScoringError
from tests.test_lab_x4_stages import Forbidden


def obj(oid, box, amb=False, kind="coco", value="cup"):
    return {"oid": oid, "box": list(map(float, box)), "type": {"kind": kind, "value": value},
            "flags": {"occluded": False, "truncated": False, "ambiguous": amb, "group": False}}


def doc(who, images):
    return {"schema": p2b.SCHEMAS["phase1"], "annotator": who,
            "images": [{"image_id": i, "sha256": f"{i:064x}", "scene": "indoor", "exhaustive": True, "note": "", "objects": o}
                       for i, o in images.items()]}


MAN = {"schema": p2b.SCHEMAS["manifest"],
       "images": [{"image_id": i, "file_name": f"{i:012d}.jpg", "sha256": f"{i:064x}", "width": 640, "height": 480} for i in (1, 2)]}


class SelectionTests(unittest.TestCase):
    def info(self, n=200):
        return {"images": [{"id": 10_000 + k, "file_name": f"{10_000 + k:012d}.jpg", "license": 1} for k in range(n)]}

    def test_deterministic_partition(self):
        a, b = p2b.select_images(self.info()), p2b.select_images(self.info())
        self.assertEqual(a, b)
        self.assertEqual([len(a[k]) for k in ("pilot", "study", "reserve")], [5, 80, 10])
        ids = [im["image_id"] for part in a.values() for im in part]
        self.assertEqual(len(set(ids)), 95)
        shuffled = {"images": list(reversed(self.info()["images"]))}
        self.assertEqual(p2b.select_images(shuffled), a)            # order of the input does not matter

    def test_independence_detects_reuse_by_id_and_content(self):
        sel = p2b.select_images(self.info())
        used_id = sel["study"][3]["image_id"]
        sha = {im["image_id"]: f"{im['image_id']:064x}" for part in sel.values() for im in part}
        self.assertEqual(p2b.independence_problems(sel, set(), set(), sha), [])
        p = p2b.independence_problems(sel, {used_id}, {sha[sel["pilot"][0]["image_id"]]}, sha)
        self.assertEqual(len(p), 2)

    def test_previous_sets_cover_all_val2017(self):
        ids, shas = p2b.previous_image_sets()
        self.assertEqual((len(ids), len(shas)), (5000, 5000))
        self.assertIn(139, ids)
        self.assertIn("ffe0f0cec3b2e27aab1967229cdf0a0d7751dcdd5800322f0b8ac0dffb3b8a8d", shas)

    def test_too_few_images_refused(self):
        with self.assertRaises(ScoringError):
            p2b.select_images(self.info(50))


class SchemaTests(unittest.TestCase):
    def test_phase1_valid_and_invalid(self):
        good = doc("A", {1: [obj("o1", (10, 10, 50, 50))]})
        self.assertEqual(p2b.validate_phase1(good, MAN), [])
        bad = doc("A", {1: [obj("o1", (10, 10, 15, 50)), obj("o1", (0, 0, 700, 50))], 9: []})
        bad["images"][0]["sha256"] = "0" * 64
        bad["images"][0]["objects"][0]["type"] = {"kind": "household", "value": "lamp"}
        probs = " ".join(p2b.validate_phase1(bad, MAN))
        for needle in ("not in manifest", "SHA-256", "duplicate oid", "invalid box", "type"):
            self.assertIn(needle, probs)
        noflags = doc("A", {1: [obj("o1", (10, 10, 50, 50))]})
        del noflags["images"][0]["objects"][0]["flags"]["group"]
        self.assertTrue(p2b.validate_phase1(noflags, MAN))

    def test_review_and_phase2_carry_no_model_information(self):
        rev = {"schema": p2b.SCHEMAS["review"], "items": [{"review_id": "r1", "image_id": 1, "box": [0, 0, 20, 20]}]}
        self.assertEqual(p2b.validate_review(rev), [])
        leak = copy.deepcopy(rev); leak["items"][0]["arm"] = "C1"
        self.assertTrue(p2b.validate_review(leak))
        lab = {"schema": p2b.SCHEMAS["phase2"], "annotator": "A", "labels": [{"review_id": "r1", "category": "part", "score": 0.3}]}
        self.assertTrue(any("model information" in x for x in p2b.validate_phase2(lab, rev)))
        lab["labels"][0] = {"review_id": "r1", "category": "missed_object"}
        self.assertTrue(any("needs a valid box" in x for x in p2b.validate_phase2(lab, rev)))


class LockTests(unittest.TestCase):
    def test_order_and_tamper(self):
        recs = [p2b.lock_record(s, {f"{s}.json": s.encode()}) for s in ("L0", "L-sel", "L1", "L2")]
        present = {f"{s}.json": s.encode() for s in ("L0", "L-sel", "L1", "L2")}
        p2b.check_locks(recs, "L2", present)
        with self.assertRaises(ScoringError):
            p2b.check_locks(recs, "L-inf", present)                 # inference refused before L-inf exists
        with self.assertRaises(ScoringError):
            p2b.check_locks([recs[0], recs[2]], "L1", present)       # out of order
        with self.assertRaises(ScoringError):
            p2b.check_locks(recs, "L2", {**present, "L1.json": b"edited"})
        with self.assertRaises(ScoringError):
            p2b.lock_record("L9", {})


class Phase1Tests(unittest.TestCase):
    def test_f1_and_class_agreement_by_hand(self):
        A = doc("A", {1: [obj("a1", (0, 0, 40, 40)), obj("a2", (100, 100, 140, 140)), obj("a3", (200, 0, 240, 40))]})
        B = doc("B", {1: [obj("b1", (1, 1, 41, 41)), obj("b2", (100, 100, 140, 140), value="bowl")]})
        r = p2b.phase1_agreement(A, B)
        self.assertEqual((r["matched"], r["nA"], r["nB"]), (2, 3, 2))
        self.assertAlmostEqual(r["f1"], 4 / 5)
        self.assertAlmostEqual(r["class_agreement"], 0.5)

    def test_one_to_one_pairs(self):
        a = [obj("a1", (0, 0, 40, 40))]
        b = [obj("b1", (0, 0, 40, 40)), obj("b2", (1, 1, 41, 41))]
        self.assertEqual(len(p2b.match_pairs(a, b)), 1)

    def test_disputes_and_consensus(self):
        A = doc("A", {1: [obj("a1", (0, 0, 40, 40)), obj("a2", (100, 100, 140, 140), amb=True), obj("a3", (300, 300, 340, 340)),
                          obj("a4", (400, 0, 480, 80))]})
        B = doc("B", {1: [obj("b1", (0, 0, 40, 40)), obj("b2", (100, 100, 140, 140)), obj("b4", (400, 0, 460, 70)),
                          obj("b5", (500, 400, 540, 440))]})
        d = p2b.phase1_disputes(A, B)[1]
        self.assertEqual(len(d["agreed"]), 1)
        reasons = {it["item_id"]: it["reasons"] for it in d["disputes"]}
        self.assertIn(["ambiguity"], reasons.values())
        self.assertIn(["box_extent"], reasons.values())
        self.assertIn(["only_A"], reasons.values()); self.assertIn(["only_B"], reasons.values())
        with self.assertRaises(ScoringError):
            p2b.build_gt_p1({1: d}, {"schema": p2b.SCHEMAS["adj1"], "adjudicator": "J", "decisions": []})
        with self.assertRaises(ScoringError):
            p2b.build_gt_p1({1: d}, {"schema": p2b.SCHEMAS["adj1"], "adjudicator": "A", "decisions": []})
        decs = []
        for it in d["disputes"]:
            dec = {"ambiguity": "ambiguous", "box_extent": "object", "only_A": "not_object", "only_B": "object"}[it["reasons"][0]]
            decs.append({"item_id": it["item_id"], "decision": dec})
        gt = p2b.build_gt_p1({1: d}, {"schema": p2b.SCHEMAS["adj1"], "adjudicator": "J", "decisions": decs})
        objs = gt["images"]["1"]
        self.assertEqual(len(objs), 4)                               # a3 rejected
        self.assertEqual(sum(o["ambiguous"] for o in objs), 1)


class Phase2Tests(unittest.TestCase):
    def test_kappa_values(self):
        self.assertEqual(p2b.cohen_kappa(["part", "group"], ["part", "group"]), 1.0)
        la = ["part"] * 5 + ["group"] * 5
        lb = ["part"] * 4 + ["group"] * 6
        # po = 0.9; pe = 0.5*0.4 + 0.5*0.6 = 0.5 -> kappa 0.8
        self.assertAlmostEqual(p2b.cohen_kappa(la, lb), 0.8)
        self.assertEqual(p2b.cohen_kappa(["part"], ["part"]), 1.0)
        self.assertIsNone(p2b.cohen_kappa([], []))

    def test_adjudication_rules(self):
        A = {"schema": p2b.SCHEMAS["phase2"], "annotator": "A", "labels": [
            {"review_id": "r1", "category": "part"}, {"review_id": "r2", "category": "missed_object", "box": [0, 0, 40, 40]},
            {"review_id": "r3", "category": "texture"}, {"review_id": "r4", "category": "missed_object", "box": [0, 0, 40, 40]}]}
        B = {"schema": p2b.SCHEMAS["phase2"], "annotator": "B", "labels": [
            {"review_id": "r1", "category": "part"}, {"review_id": "r2", "category": "missed_object", "box": [1, 1, 41, 41]},
            {"review_id": "r3", "category": "background_stuff"}, {"review_id": "r4", "category": "missed_object", "box": [200, 200, 240, 240]}]}
        with self.assertRaises(ScoringError):
            p2b.adjudicate_phase2(A, B, {"schema": p2b.SCHEMAS["adj2"], "adjudicator": "J", "decisions": []})
        f = p2b.adjudicate_phase2(A, B, {"schema": p2b.SCHEMAS["adj2"], "adjudicator": "J", "decisions": [
            {"review_id": "r3", "category": "texture"}, {"review_id": "r4", "category": "unresolvable"}]})
        self.assertEqual({k: v["category"] for k, v in f.items()},
                         {"r1": "part", "r2": "missed_object", "r3": "texture", "r4": "unresolvable"})
        self.assertEqual(f["r2"]["by"], "agreement")
        self.assertEqual(p2b.phase2_agreement(A, B)["items_both"], 4)

    def test_gt_adj_merges_repeated_missed_objects(self):
        gt = {"schema": p2b.SCHEMAS["gt"], "images": {"1": []}}
        rev = {"items": [{"review_id": "r1", "image_id": 1, "box": [0, 0, 1, 1]}, {"review_id": "r2", "image_id": 1, "box": [0, 0, 1, 1]}]}
        final = {"r1": {"category": "missed_object", "box": [0, 0, 40, 40]}, "r2": {"category": "missed_object", "box": [1, 1, 41, 41]}}
        self.assertEqual(len(p2b.build_gt_adj(gt, rev, final)["images"]["1"]), 1)


class StatusTests(unittest.TestCase):
    def test_every_rule(self):
        objs = [{"box": [0, 0, 40, 40], "ambiguous": False}, {"box": [100, 100, 140, 140], "ambiguous": True}]
        rows = np.array([[0, 0, 40, 40, .9], [1, 1, 41, 41, .8], [100, 100, 140, 140, .7], [300, 300, 340, 340, .6], [400, 0, 440, 40, .5]])
        cats = {3: "reflection_shadow"}
        st = [s for s, _ in p2b.region_statuses(rows, objs, lambda r: cats.get(r))]
        self.assertEqual(st, ["genuine", "duplicate", "ambiguous_object", "reflection_shadow", "unresolvable"])

    def test_union_ranks_match_p2a_union(self):
        rng = np.random.default_rng(3)
        for _ in range(200):
            b0 = p2a.ranked(np.c_[rng.uniform(0, 300, (3, 2)), rng.uniform(0, 300, (3, 2)) + 60, rng.uniform(.55, 1, 3)])
            rows = p2a.ranked(np.c_[rng.uniform(0, 300, (30, 2)), rng.uniform(0, 300, (30, 2)) + 60, rng.uniform(0, 1, 30)])
            u, added = p2a.union_rows(b0, rows, 10)
            ranks = p2b.union_ranks(b0, rows, 10)
            self.assertEqual(len(ranks), added)
            np.testing.assert_allclose(u[len(b0):], rows[ranks, :5])


class PoolingTests(unittest.TestCase):
    def test_blinding_and_coverage(self):
        w = syn.world(6, seed=4)
        gt = {"schema": p2b.SCHEMAS["gt"], "images": {str(i): [] for i in range(1, 7)}}
        rev, key = p2b.pool_regions(w["proposals"], gt)
        self.assertEqual(p2b.validate_review(rev), [])
        self.assertEqual(set(key["items"]), {it["review_id"] for it in rev["items"]})
        members = sum(len(v) for v in key["items"].values())
        b0 = sum(len(w["proposals"]["B0"][i]) for i in range(1, 7))
        self.assertGreaterEqual(members, b0 + 4 * 6 * 10)            # every top-10 region (and B0) is in the key
        rev2, key2 = p2b.pool_regions(w["proposals"], gt)
        self.assertEqual((rev, key), (rev2, key2))                   # deterministic (seed 0)
        import json
        self.assertNotIn('"arm"', json.dumps(rev))


class ScoreTests(unittest.TestCase):
    def test_full_synthetic_pipeline_accounts_for_every_region(self):
        with Forbidden():
            out = syn.run_pipeline(syn.world(80, seed=0))
        r = out["result"]
        for a in p2b.ARMS:
            self.assertEqual(sum(r["region_counts"][a].values()), r["precision"][a]["regions"])
        for c in p2b.CANDIDATES:
            self.assertEqual(r["precision"][c]["regions"], 800)
        self.assertAlmostEqual(r["precision"]["C3"]["conservative"], 0.58, delta=0.04)   # planted 0.58
        self.assertAlmostEqual(r["precision"]["C1"]["conservative"], 0.40, delta=0.04)   # planted 0.40
        self.assertEqual(r["decision"], "PASS")
        self.assertEqual(r["passing"], ["C2", "C3"])
        self.assertIsNone(r["preferred"]["preferred"])               # C2 and C3 are planted close: tied
        self.assertIn("C1", r["PB3"]); self.assertIn("C3", r["PB3"]) # PB3 per candidate, not pooled

    def test_unresolvable_sensitivity_and_validity_gate(self):
        w = syn.world(80, seed=1)
        out = syn.run_pipeline(w)
        final = {k: dict(v) for k, v in out["final"].items()}
        rids = sorted(final)
        for r in rids[: len(rids) // 2]:                             # make half of the reviewed regions unresolvable
            final[r] = {"category": "unresolvable", "box": None, "by": "J"}
        gt_adj = p2b.build_gt_adj(out["gt_p1"], out["review"], final)
        res = p2b.score(w["proposals"], out["gt_p1"], gt_adj, out["review"], out["key"], final,
                        sorted(int(k) for k in out["gt_p1"]["images"]), {"f1": 0.9, "kappa": 0.8})
        for c in p2b.CANDIDATES:
            p = res["precision"][c]
            self.assertLessEqual(p["conservative"], p["excluding_unresolvable"])
            self.assertLessEqual(p["conservative"], p["unresolvable_as_genuine"])
        self.assertFalse(res["pb0"]["unresolvable"])
        self.assertEqual(res["decision"], "INCONCLUSIVE")

    def test_low_agreement_or_too_few_images_is_inconclusive(self):
        w = syn.world(30, seed=2)
        out = syn.run_pipeline(w)
        self.assertFalse(out["result"]["pb0"]["completion"])
        self.assertEqual(out["result"]["decision"], "INCONCLUSIVE")

    def test_all_candidates_poor_is_fail(self):
        bad = {"genuine": 0.15, "duplicate": 0.25, "part": 0.3, "background": 0.3, "n": (10, 10)}
        mix = {"B0": {"genuine": 0.95, "duplicate": 0, "part": 0.02, "background": 0.03, "n": (1, 5)},
               "B1": {"genuine": 0.45, "duplicate": 0.3, "part": 0.1, "background": 0.15, "n": (10, 10)},
               "C1": bad, "C2": bad, "C3": bad}
        r = syn.run_pipeline(syn.world(80, seed=5, arm_mix=mix))["result"]
        self.assertTrue(all(r["pb0"].values()))
        self.assertEqual(r["decision"], "FAIL")


class GuardTests(unittest.TestCase):
    def test_execution_refused(self):
        with self.assertRaises(ScoringError):
            p2b.require_execution()

    def test_module_has_no_network_download_or_subprocess(self):
        for f in ("p2b.py", "p2b_synthetic.py"):
            src = (Path(p2b.__file__).parent / f).read_text()
            for bad in ("urllib", "urlopen", "requests", "subprocess", "socket", "download(", "ultralytics", "torch"):
                self.assertNotIn(bad, src, f"{f} contains {bad}")

    def test_tool_vocabularies_match_the_frozen_taxonomy(self):
        import json, re
        from second_sight_lab.x2a_taxonomy import EXACT_SYNSET
        html = (Path(p2b.__file__).parent.parent / "tools" / "p2b_annotator.html").read_text()
        grab = lambda name: json.loads(re.search(rf"const {name} = (\[.*?\]);", html).group(1))
        self.assertEqual(grab("COCO"), list(EXACT_SYNSET))
        self.assertEqual(tuple(grab("HOUSEHOLD")), p2b.HOUSEHOLD)
        self.assertEqual(tuple(grab("CATS")), p2b.PHASE2_CATEGORIES)

    def test_tool_is_offline(self):
        html = (Path(p2b.__file__).parent.parent / "tools" / "p2b_annotator.html").read_text()
        self.assertIn("default-src 'none'", html)                     # CSP blocks every network request
        for bad in ("fetch(", "XMLHttpRequest", "WebSocket", "http://", "https://", "sendBeacon", "<script src"):
            self.assertNotIn(bad, html, bad)


if __name__ == "__main__":
    unittest.main()
