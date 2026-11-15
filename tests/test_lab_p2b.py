"""SS-PERCEPTION-002 P2-B tool and scorer: synthetic fixtures only (no image, download, model or annotation).

Includes the amendment P2-B.2 audit fixes: D1 locks, D2 below-top-10 union tracing, D3 malformed exports,
D4 three-pair no-winner rule, D6 identities, D7 empty cases.
"""

from __future__ import annotations

import copy
import json
import unittest
from pathlib import Path

import numpy as np

from second_sight_lab import p2a, p2b
from second_sight_lab import p2b_synthetic as syn
from second_sight_lab.errors import ScoringError
from tests.test_lab_x4_stages import Forbidden

PID = syn.PID
PARTS = syn.PARTICIPANTS


def obj(oid, box, amb=False, kind="coco", value="cup"):
    return {"oid": oid, "box": list(map(float, box)), "type": {"kind": kind, "value": value},
            "flags": {"occluded": False, "truncated": False, "ambiguous": amb, "group": False}}


def doc(who, images):
    return {"schema": p2b.SCHEMAS["phase1"], "annotator": who, "participant_id": PID[who],
            "images": [{"image_id": i, "sha256": f"{i:064x}", "scene": "indoor", "exhaustive": True, "note": "", "objects": o}
                       for i, o in images.items()]}


MAN = {"schema": p2b.SCHEMAS["manifest"],
       "images": [{"image_id": i, "file_name": f"{i:012d}.jpg", "sha256": f"{i:064x}", "width": 640, "height": 480, "part": "study"}
                  for i in (1, 2)]}


def world50(seed=3, n=40):
    """Every candidate arm extended to 50 ranked regions, as P2-A stores them (D2)."""
    w = syn.world(n, seed=seed)
    rng = np.random.default_rng(seed + 100)
    for arm in ("B1", "C1", "C2", "C3"):
        for i, rows in w["proposals"][arm].items():
            extra = np.c_[rng.uniform(0, 500, (40, 2)), rng.uniform(0, 500, (40, 2)) + 40, np.linspace(0.4, 0.01, 40)]
            w["proposals"][arm][i] = np.r_[rows, extra]
            w["hidden"][(arm, i)] = w["hidden"][(arm, i)] + ["background_stuff"] * 40
    return w


# ====================================================================== selection and independence
class SelectionTests(unittest.TestCase):
    def info(self, n=200):
        return {"images": [{"id": 10_000 + k, "file_name": f"{10_000 + k:012d}.jpg", "license": 1} for k in range(n)]}

    def test_deterministic_partition(self):
        a = p2b.select_images(self.info())
        self.assertEqual(a, p2b.select_images({"images": list(reversed(self.info()["images"]))}))
        self.assertEqual([len(a[k]) for k in ("pilot", "study", "reserve")], [5, 80, 10])
        self.assertEqual(len({im["image_id"] for part in a.values() for im in part}), 95)

    def test_independence_detects_reuse_by_id_and_content(self):
        sel = p2b.select_images(self.info())
        sha = {im["image_id"]: f"{im['image_id']:064x}" for part in sel.values() for im in part}
        self.assertEqual(p2b.independence_problems(sel, set(), set(), sha), [])
        p = p2b.independence_problems(sel, {sel["study"][3]["image_id"]}, {sha[sel["pilot"][0]["image_id"]]}, sha)
        self.assertEqual(len(p), 2)

    def test_previous_sets_cover_all_val2017(self):
        ids, shas = p2b.previous_image_sets()
        self.assertEqual((len(ids), len(shas)), (5000, 5000))
        self.assertIn("ffe0f0cec3b2e27aab1967229cdf0a0d7751dcdd5800322f0b8ac0dffb3b8a8d", shas)

    def test_too_few_images_refused(self):
        with self.assertRaises(ScoringError):
            p2b.select_images(self.info(50))


# ====================================================================== D3: schemas, fail closed
class SchemaTests(unittest.TestCase):
    def test_phase1_valid_and_field_errors(self):
        self.assertEqual(p2b.validate_phase1(doc("A", {1: [obj("o1", (10, 10, 50, 50))]}), MAN, PARTS), [])
        bad = doc("A", {1: [obj("o1", (10, 10, 15, 50)), obj("o1", (0, 0, 700, 50))], 9: []})
        bad["images"][0]["sha256"] = "0" * 64
        bad["images"][0]["objects"][0]["type"] = {"kind": "household", "value": "lamp"}
        probs = " ".join(p2b.validate_phase1(bad, MAN, PARTS))
        for needle in ("not in the manifest", "SHA-256", "duplicate oid", "invalid box", "invalid kind"):
            self.assertIn(needle, probs)

    def test_malformed_structures_fail_closed_with_structured_errors(self):
        good = doc("A", {1: [obj("o1", (10, 10, 50, 50))]})
        cases = {
            "not json": b"{not json",
            "top-level list": b"[1, 2]",
            "images not a list": {**good, "images": "x"},
            "image not an object": {**good, "images": [7]},
            "objects not a list": {**good, "images": [{**good["images"][0], "objects": {"a": 1}}]},
            "box wrong type": {**good, "images": [{**good["images"][0], "objects": [{**good["images"][0]["objects"][0], "box": "0,0,9,9"}]}]},
            "box nan": {**good, "images": [{**good["images"][0], "objects": [{**good["images"][0]["objects"][0], "box": [0, 0, float("nan"), 9]}]}]},
            "box bool": {**good, "images": [{**good["images"][0], "objects": [{**good["images"][0]["objects"][0], "box": [True, 0, 30, 30]}]}]},
            "missing field": {k: v for k, v in good.items() if k != "participant_id"},
            "unexpected field": {**good, "images": [{**good["images"][0], "secret": 1}]},
            "flags not bool": {**good, "images": [{**good["images"][0], "objects": [{**good["images"][0]["objects"][0], "flags": {"occluded": "no", "truncated": False, "ambiguous": False, "group": False}}]}]},
            "image_id string": {**good, "images": [{**good["images"][0], "image_id": "1"}]},
        }
        for name, raw in cases.items():
            r = p2b.validate_export(json.dumps(raw) if isinstance(raw, dict) else raw, "phase1", manifest=MAN, participants=PARTS)
            self.assertFalse(r["ok"], name)
            self.assertIsNone(r["doc"], name)
            self.assertTrue(all(set(e) == {"path", "error"} and e["path"].startswith("$") for e in r["errors"]), name)
        self.assertTrue(p2b.validate_export(json.dumps(good), "phase1", manifest=MAN, participants=PARTS)["ok"])

    def test_every_validator_survives_garbage(self):
        rev = {"schema": p2b.SCHEMAS["review"], "items": []}
        for kind in p2b.VALIDATORS:
            for raw in (b"", b"null", b"42", b'"s"', b"[]", b"{}", b'{"schema": 5, "images": 5, "items": 5, "labels": 5, "decisions": 5, "arms": 5, "participants": 5}'):
                r = p2b.validate_export(raw, kind, manifest=MAN, review=rev, participants=PARTS)
                self.assertFalse(r["ok"], (kind, raw))

    def test_review_and_phase2_carry_no_model_information(self):
        rev = {"schema": p2b.SCHEMAS["review"], "items": [{"review_id": "r1", "image_id": 1, "box": [0, 0, 20, 20]}]}
        self.assertEqual(p2b.validate_review(rev), [])
        self.assertTrue(p2b.validate_review({**rev, "items": [{**rev["items"][0], "arm": "C1"}]}))
        lab = {"schema": p2b.SCHEMAS["phase2"], "annotator": "A", "participant_id": PID["A"],
               "labels": [{"review_id": "r1", "category": "part", "score": 0.3}]}
        self.assertTrue(any("model information" in x for x in p2b.validate_phase2(lab, rev, PARTS)))
        lab["labels"][0] = {"review_id": "r1", "category": "missed_object"}
        self.assertTrue(any("needs a valid box" in x for x in p2b.validate_phase2(lab, rev, PARTS)))


# ====================================================================== D6: identities
class IdentityTests(unittest.TestCase):
    def test_participant_registry_rules(self):
        self.assertEqual(p2b.validate_participants(PARTS), [])
        bad = lambda **ch: [{"participant_id": PID[r], "role": r, **ch.get(r, {})} for r in ("A", "B", "J")]
        cases = {
            "duplicate id": [{"participant_id": PID["A"], "role": "A"}, {"participant_id": PID["A"], "role": "B"}, {"participant_id": PID["J"], "role": "J"}],
            "missing J": [{"participant_id": PID["A"], "role": "A"}, {"participant_id": PID["B"], "role": "B"}],
            "placeholder": bad(B={"participant_id": "P2B-XXXXXX"}),
            "repeated characters": bad(B={"participant_id": "P2B-QQQQQQ"}),
            "malformed": bad(J={"participant_id": "J"}),
            "confusable chars": bad(A={"participant_id": "P2B-O0I1AB"}),
            "empty": bad(A={"participant_id": ""}),
            "personal data field": [{"participant_id": PID["A"], "role": "A", "name": "Jane"}, {"participant_id": PID["B"], "role": "B"}, {"participant_id": PID["J"], "role": "J"}],
            "two adjudicators": [{"participant_id": PID["A"], "role": "J"}, {"participant_id": PID["B"], "role": "B"}, {"participant_id": PID["J"], "role": "J"}],
        }
        for name, ps in cases.items():
            self.assertTrue(p2b.validate_participants({"schema": p2b.SCHEMAS["participants"], "participants": ps}), name)

    def test_exports_must_match_registered_roles(self):
        d = doc("A", {1: [obj("o1", (10, 10, 50, 50))]})
        self.assertEqual(p2b.validate_phase1(d, MAN, PARTS), [])
        self.assertTrue(p2b.validate_phase1({**d, "participant_id": PID["B"]}, MAN, PARTS))     # B's id signing as A
        self.assertTrue(p2b.validate_phase1({**d, "annotator": "J", "participant_id": PID["J"]}, MAN, PARTS))
        self.assertTrue(p2b.validate_phase1({**d, "participant_id": "P2B-ZZZZZZ"}, MAN, PARTS))  # unregistered/placeholder-like

    def test_pipeline_refuses_identity_violations(self):
        w = syn.world(10, seed=7)
        w["B"] = {**w["B"], "annotator": "A", "participant_id": PID["A"]}                        # A annotated twice
        with self.assertRaises(ScoringError):
            syn.run_pipeline(w)
        w = syn.world(10, seed=7)
        w["participants"] = {"schema": p2b.SCHEMAS["participants"], "participants": [
            {"participant_id": PID["A"], "role": "A"}, {"participant_id": PID["B"], "role": "B"}, {"participant_id": PID["A"], "role": "J"}]}
        with self.assertRaises(ScoringError):
            syn.run_pipeline(w)                                                                     # annotator as adjudicator


# ====================================================================== D1: locks
class LockTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out = syn.run_pipeline(syn.world(20, seed=11))

    def files(self):
        return dict(self.out["files"])

    def test_untampered_scores(self):
        self.assertIn(p2b.score(self.out["locks"], self.files())["decision"], ("PASS", "FAIL", "INCONCLUSIVE"))

    def test_ground_truth_changed_after_adjudication_is_rejected(self):
        f = self.files()
        g = json.loads(f["gt_adj.json"]); g["images"]["1"] = []
        f["gt_adj.json"] = p2b.blob(g)
        with self.assertRaisesRegex(ScoringError, "changed after lock L4"):
            p2b.score(self.out["locks"], f)

    def test_relocked_ground_truth_is_still_rejected(self):
        """An attacker who also rewrites the L4 hash is caught by the recomputation from locked exports."""
        f, locks = self.files(), copy.deepcopy(self.out["locks"])
        g = json.loads(f["gt_adj.json"]); g["images"]["1"] = g["images"]["1"][:-1] or [{"gid": "x", "box": [0, 0, 50, 50], "type": {"kind": "unknown", "value": ""}, "ambiguous": False, "source": "phase2"}]
        f["gt_adj.json"] = p2b.blob(g)
        locks[-1]["files"]["gt_adj.json"] = __import__("hashlib").sha256(f["gt_adj.json"]).hexdigest()
        with self.assertRaisesRegex(ScoringError, "recomputed"):
            p2b.score(locks, f)
        f, locks = self.files(), copy.deepcopy(self.out["locks"])
        g = json.loads(f["gt_p1.json"]); g["images"]["2"] = []
        f["gt_p1.json"] = p2b.blob(g)
        locks[3]["files"]["gt_p1.json"] = __import__("hashlib").sha256(f["gt_p1.json"]).hexdigest()
        with self.assertRaisesRegex(ScoringError, "recomputed"):
            p2b.score(locks, f)

    def test_every_locked_file_is_tamper_evident(self):
        for name in self.out["files"]:
            f = self.files(); f[name] = f[name] + b" "
            with self.assertRaises(ScoringError, msg=name):
                p2b.score(self.out["locks"], f)

    def test_missing_lock_missing_file_reordered_and_relocked(self):
        locks = self.out["locks"]
        with self.assertRaises(ScoringError):
            p2b.score(locks[:-1], self.files())                                  # no L4
        f = self.files(); del f["phase2_B.json"]
        with self.assertRaises(ScoringError):
            p2b.score(locks, f)                                                  # locked file not supplied
        with self.assertRaises(ScoringError):
            p2b.score([locks[0], locks[2], locks[1]] + locks[3:], self.files())  # out of order
        dup = copy.deepcopy(locks) + [p2b.lock_record("L4", {"adj2.json": b"x", "gt_adj.json": b"y"})]
        with self.assertRaises(ScoringError):
            p2b.score(dup, self.files())                                         # stage repeated
        relock = copy.deepcopy(locks); relock[-1]["files"]["gt_p1.json"] = relock[3]["files"]["gt_p1.json"]
        with self.assertRaisesRegex(ScoringError, "locked twice"):
            p2b.score(relock, self.files())

    def test_pooling_requires_the_phase1_consensus_lock(self):
        with self.assertRaises(ScoringError):
            p2b.pool_regions(self.out["locks"][:3], self.files(), syn.world(20, seed=11)["proposals"])   # no L2
        f = self.files(); f["gt_p1.json"] = f["gt_p1.json"] + b" "
        with self.assertRaises(ScoringError):
            p2b.pool_regions(self.out["locks"][:4], f, syn.world(20, seed=11)["proposals"])

    def test_key_and_proposals_cannot_change_after_pooling(self):
        f = self.files()
        k = json.loads(f["key.json"]); rid = next(iter(k["items"])); k["items"][rid] = [{"arm": "C1", "rank": 0}]
        f["key.json"] = p2b.blob(k)
        with self.assertRaises(ScoringError):
            p2b.score(self.out["locks"], f)

    def test_lock_record_requires_stage_files(self):
        with self.assertRaises(ScoringError):
            p2b.lock_record("L2", {"gt_p1.json": b"x"})                           # adj1.json missing
        with self.assertRaises(ScoringError):
            p2b.lock_record("L9", {})


# ====================================================================== Phase 1 and Phase 2 rules
class Phase1Tests(unittest.TestCase):
    def test_f1_and_class_agreement_by_hand(self):
        A = doc("A", {1: [obj("a1", (0, 0, 40, 40)), obj("a2", (100, 100, 140, 140)), obj("a3", (200, 0, 240, 40))]})
        B = doc("B", {1: [obj("b1", (1, 1, 41, 41)), obj("b2", (100, 100, 140, 140), value="bowl")]})
        r = p2b.phase1_agreement(A, B)
        self.assertEqual((r["matched"], r["nA"], r["nB"]), (2, 3, 2))
        self.assertAlmostEqual(r["f1"], 4 / 5)
        self.assertAlmostEqual(r["class_agreement"], 0.5)

    def test_disputes_and_consensus(self):
        A = doc("A", {1: [obj("a1", (0, 0, 40, 40)), obj("a2", (100, 100, 140, 140), amb=True), obj("a3", (300, 300, 340, 340)), obj("a4", (400, 0, 480, 80))]})
        B = doc("B", {1: [obj("b1", (0, 0, 40, 40)), obj("b2", (100, 100, 140, 140)), obj("b4", (400, 0, 460, 70)), obj("b5", (500, 400, 540, 440))]})
        d = p2b.phase1_disputes(A, B)[1]
        reasons = {it["item_id"]: it["reasons"] for it in d["disputes"]}
        for r in (["ambiguity"], ["box_extent"], ["only_A"], ["only_B"]):
            self.assertIn(r, reasons.values())
        with self.assertRaises(ScoringError):
            p2b.build_gt_p1({1: d}, {"schema": p2b.SCHEMAS["adj1"], "adjudicator": "J", "decisions": []})
        decs = [{"item_id": it["item_id"], "decision": {"ambiguity": "ambiguous", "box_extent": "object", "only_A": "not_object", "only_B": "object"}[it["reasons"][0]]}
                for it in d["disputes"]]
        gt = p2b.build_gt_p1({1: d}, {"schema": p2b.SCHEMAS["adj1"], "adjudicator": "J", "decisions": decs})
        self.assertEqual(len(gt["images"]["1"]), 4)

    def test_missing_annotations_reduce_f1_and_completion(self):
        A = doc("A", {1: [obj("a1", (0, 0, 40, 40))], 2: [obj("a2", (0, 0, 40, 40))]})
        B = doc("B", {1: [obj("b1", (0, 0, 40, 40))]})                          # B never annotated image 2
        r = p2b.phase1_agreement(A, B)
        self.assertEqual(r["images_both"], 1)


class Phase2Tests(unittest.TestCase):
    def test_kappa_values(self):
        self.assertAlmostEqual(p2b.cohen_kappa(["part"] * 5 + ["group"] * 5, ["part"] * 4 + ["group"] * 6), 0.8)
        self.assertEqual(p2b.cohen_kappa(["part"], ["part"]), 1.0)
        self.assertIsNone(p2b.cohen_kappa([], []))

    def test_adjudication_rules(self):
        mk = lambda who, labs: {"schema": p2b.SCHEMAS["phase2"], "annotator": who, "participant_id": PID[who], "labels": labs}
        A = mk("A", [{"review_id": "r1", "category": "part"}, {"review_id": "r2", "category": "missed_object", "box": [0, 0, 40, 40]},
                     {"review_id": "r3", "category": "texture"}, {"review_id": "r4", "category": "missed_object", "box": [0, 0, 40, 40]}])
        B = mk("B", [{"review_id": "r1", "category": "part"}, {"review_id": "r2", "category": "missed_object", "box": [1, 1, 41, 41]},
                     {"review_id": "r3", "category": "background_stuff"}, {"review_id": "r4", "category": "missed_object", "box": [200, 200, 240, 240]}])
        with self.assertRaises(ScoringError):
            p2b.adjudicate_phase2(A, B, {"schema": p2b.SCHEMAS["adj2"], "adjudicator": "J", "decisions": []})
        f = p2b.adjudicate_phase2(A, B, {"schema": p2b.SCHEMAS["adj2"], "adjudicator": "J", "decisions": [
            {"review_id": "r3", "category": "texture"}, {"review_id": "r4", "category": "unresolvable"}]})
        self.assertEqual({k: v["category"] for k, v in f.items()}, {"r1": "part", "r2": "missed_object", "r3": "texture", "r4": "unresolvable"})


# ====================================================================== statuses and union tracing (D2)
class StatusTests(unittest.TestCase):
    def test_every_rule_and_overlapping_objects(self):
        objs = [{"box": [0, 0, 40, 40], "ambiguous": False}, {"box": [100, 100, 140, 140], "ambiguous": True}]
        rows = np.array([[0, 0, 40, 40, .9], [1, 1, 41, 41, .8], [100, 100, 140, 140, .7], [300, 300, 340, 340, .6], [400, 0, 440, 40, .5]])
        st = [s for s, _ in p2b.region_statuses(rows, objs, lambda r: {3: "reflection_shadow"}.get(r))]
        self.assertEqual(st, ["genuine", "duplicate", "ambiguous_object", "reflection_shadow", "unresolvable"])
        two = [{"box": [0, 0, 100, 100], "ambiguous": False}, {"box": [10, 10, 110, 110], "ambiguous": False}]
        rows = np.array([[0, 0, 100, 100, .9], [10, 10, 110, 110, .8], [5, 5, 105, 105, .7]])
        self.assertEqual([s for s, _ in p2b.region_statuses(rows, two, lambda r: None)], ["genuine", "genuine", "duplicate"])

    def test_union_ranks_match_p2a_union_with_50_regions(self):
        rng = np.random.default_rng(3)
        for _ in range(300):
            b0 = p2a.ranked(np.c_[rng.uniform(0, 300, (4, 2)), rng.uniform(0, 300, (4, 2)) + 60, rng.uniform(.55, 1, 4)])
            rows = p2a.ranked(np.c_[rng.uniform(0, 300, (50, 2)), rng.uniform(0, 300, (50, 2)) + 60, rng.uniform(0, 1, 50)])
            u, added = p2a.union_rows(b0, rows, 10)
            ranks = p2b.union_ranks(b0, rows, 10)
            self.assertEqual(len(ranks), added)
            self.assertEqual(len(set(ranks)), len(ranks))
            np.testing.assert_allclose(u[len(b0):], rows[ranks, :5])

    def test_below_top10_union_regions_are_pooled_traced_and_scored_once(self):
        w = world50()
        out = syn.run_pipeline(w)
        key, gt_p1, r = out["key"], out["gt_p1"], out["result"]
        keyed = {}
        for rid, members in key["items"].items():
            img = next(it["image_id"] for it in out["review"]["items"] if it["review_id"] == rid)
            for m in members:
                self.assertNotIn((m["arm"], m["rank"], img), keyed, "region keyed twice")
                keyed[(m["arm"], m["rank"], img)] = rid
        expected_added = {c: 0 for c in ("B1",) + p2b.CANDIDATES}
        beyond = 0
        for i in sorted(int(k) for k in gt_p1["images"]):
            b0 = p2a.ranked(w["proposals"]["B0"][i]); gb = p2b._boxes(gt_p1["images"][str(i)])
            for c in ("B1",) + p2b.CANDIDATES:
                rows = p2a.ranked(w["proposals"][c][i])
                for rank in p2b.union_ranks(b0, rows, 10):
                    expected_added[c] += 1
                    beyond += rank >= 10
                    matched = len(gb) and p2a.box_iou_matrix(rows[rank:rank + 1, :4], gb).max() >= 0.5
                    self.assertTrue(matched or (c, rank, i) in keyed, f"{c} rank {rank} image {i} not traceable")
        self.assertGreater(beyond, 100)                                        # the below-top-10 path is exercised
        self.assertEqual(r["union_added_traced"], expected_added)
        for a in p2b.ARMS:                                                     # every evaluated region counted once
            self.assertEqual(sum(r["region_counts"][a].values()), r["precision"][a]["regions"])
        self.assertTrue(all(r["region_counts"][a]["unresolvable"] == 0 for a in p2b.ARMS))   # no region lost its review

    def test_omitted_duplicated_or_misranked_key_entries_are_refused_even_if_relocked(self):
        import hashlib
        out = syn.run_pipeline(world50(n=10))
        rid = next(r for r, m in out["key"]["items"].items() if any(x["rank"] >= 10 for x in m))
        for name, mutate in (("wrong rank", lambda m: [{**m[0], "rank": m[0]["rank"] + 1}] + m[1:]),
                             ("duplicated", lambda m: m + [m[0]]),
                             ("omitted", lambda m: m[1:] if len(m) > 1 else [{"arm": "C1" if m[0]["arm"] != "C1" else "C2", "rank": 49}])):
            f, locks = dict(out["files"]), copy.deepcopy(out["locks"])
            k = json.loads(f["key.json"]); k["items"][rid] = mutate(k["items"][rid])
            f["key.json"] = p2b.blob(k)
            locks[4]["files"]["key.json"] = hashlib.sha256(f["key.json"]).hexdigest()     # attacker re-hashes L-inf
            with self.assertRaisesRegex(ScoringError, "recomputed", msg=name):
                p2b.score(locks, f)


# ====================================================================== pooling and blinding
class PoolingTests(unittest.TestCase):
    def test_blinding_and_coverage(self):
        w = syn.world(6, seed=4)
        gt = {"schema": p2b.SCHEMAS["gt"], "images": {str(i): [] for i in range(1, 7)}}
        rev, key = p2b._pool(w["proposals"], gt)
        self.assertEqual(p2b.validate_review(rev), [])
        self.assertEqual(set(key["items"]), {it["review_id"] for it in rev["items"]})
        self.assertGreaterEqual(sum(len(v) for v in key["items"].values()), sum(len(w["proposals"]["B0"][i]) for i in range(1, 7)) + 4 * 6 * 10)
        self.assertEqual((rev, key), p2b._pool(w["proposals"], gt))
        self.assertNotIn('"arm"', json.dumps(rev))


# ====================================================================== scoring, D4, D7
class ScoreTests(unittest.TestCase):
    def test_full_pipeline_recovers_planted_precision(self):
        with Forbidden():
            r = syn.run_pipeline(syn.world(80, seed=0))["result"]
        for c in p2b.CANDIDATES:
            self.assertEqual(r["precision"][c]["regions"], 800)
        self.assertAlmostEqual(r["precision"]["C3"]["conservative"], 0.58, delta=0.04)
        self.assertAlmostEqual(r["precision"]["C1"]["conservative"], 0.40, delta=0.04)
        self.assertEqual((r["decision"], r["passing"]), ("PASS", ["C2", "C3"]))
        self.assertIsNone(r["preferred"]["preferred"])
        self.assertEqual(len(r["preferred"]["pairs_Y"]), 3)                     # D4: all three pairs evaluated

    def test_unresolvable_stays_in_denominator_and_trips_validity(self):
        out = syn.run_pipeline(syn.world(80, seed=1))
        final = {k: dict(v) for k, v in out["final"].items()}
        for r in sorted(final)[: len(final) // 2]:
            final[r] = {"category": "unresolvable", "box": None, "by": "J"}
        gt_adj = p2b.build_gt_adj(out["gt_p1"], out["review"], final)
        res = p2b._score_core(syn.world(80, seed=1)["proposals"], out["gt_p1"], gt_adj, out["review"], out["key"], final,
                              sorted(int(k) for k in out["gt_p1"]["images"]), {"f1": 0.9, "kappa": 0.8})
        for c in p2b.CANDIDATES:
            p = res["precision"][c]
            self.assertEqual(p["regions"], 800)                                 # nothing left the denominator
            self.assertLessEqual(p["conservative"], p["excluding_unresolvable"])
            self.assertLessEqual(p["conservative"], p["unresolvable_as_genuine"])
        self.assertEqual(res["decision"], "INCONCLUSIVE")

    def test_too_few_images_is_inconclusive(self):
        self.assertEqual(syn.run_pipeline(syn.world(30, seed=2))["result"]["decision"], "INCONCLUSIVE")

    def test_all_candidates_poor_is_fail(self):
        bad = {"genuine": 0.15, "duplicate": 0.25, "part": 0.3, "background": 0.3, "n": (10, 10)}
        mix = {"B0": {"genuine": 0.95, "duplicate": 0, "part": 0.02, "background": 0.03, "n": (1, 5)},
               "B1": {"genuine": 0.45, "duplicate": 0.3, "part": 0.1, "background": 0.15, "n": (10, 10)}, "C1": bad, "C2": bad, "C3": bad}
        r = syn.run_pipeline(syn.world(80, seed=5, arm_mix=mix))["result"]
        self.assertTrue(all(r["pb0"].values()))
        self.assertEqual(r["decision"], "FAIL")


class NoWinnerTests(unittest.TestCase):
    """D4: two-sided Holm over a fixed family of three pairs (deterministic distributions)."""

    @staticmethod
    def dist(k_nonpositive, n=2000):
        return np.r_[np.full(k_nonpositive, -0.01), np.full(n - k_nonpositive, 0.05)]

    def test_levels_follow_three_pair_family(self):
        h = p2b.holm_pairs({("C1", "C2"): self.dist(10), ("C1", "C3"): self.dist(20), ("C2", "C3"): self.dist(40)})
        self.assertEqual(sorted(round(v["holm_level"], 5) for v in h.values()), [round(0.05 / 3, 5), 0.025, 0.05])
        self.assertTrue(all(v["significant"] for v in h.values()))             # p 0.011, 0.021, 0.041
        self.assertTrue(all(v["direction"] == 1 for v in h.values()))

    def test_step_down_stops_at_first_failure(self):
        # smallest p = 2*(1+20)/2001 = 0.021 > 0.05/3: nothing is significant, although 0.021 < 0.025
        h = p2b.holm_pairs({("C1", "C2"): self.dist(20), ("C1", "C3"): self.dist(21), ("C2", "C3"): self.dist(22)})
        self.assertFalse(any(v["significant"] for v in h.values()))

    def test_two_pair_family_would_have_differed(self):
        """With only the two pairs involving one candidate (the D4 defect), the first level would be 0.025 and pass."""
        two = p2b.holm_pairs({("C1", "C2"): self.dist(20), ("C1", "C3"): self.dist(21)})
        three = p2b.holm_pairs({("C1", "C2"): self.dist(20), ("C1", "C3"): self.dist(21), ("C2", "C3"): self.dist(1000)})   # null third pair
        self.assertTrue(two[("C1", "C2")]["significant"])
        self.assertFalse(three[("C1", "C2")]["significant"])

    def test_gates_unchanged(self):
        self.assertEqual(p2b.GATES, {"completion": 72, "f1": 0.75, "kappa": 0.60, "unresolvable_max": 0.15, "precision_floor": 0.40})


class EmptyCaseTests(unittest.TestCase):
    """D7: empty ground truth, no proposals and zero denominators never create precision or recall gains."""

    def test_images_without_objects_or_proposals(self):
        w = syn.world(80, seed=0)
        for i in range(1, 11):                                                  # 10 images with nothing in them
            for d in (w["A"], w["B"]):
                d["images"][i - 1]["objects"] = []
            w["truth"][i] = []
            for a in p2b.ARMS:
                w["proposals"][a][i] = np.zeros((0, 5))
        for i in range(11, 16):                                                 # 5 images: objects but no proposals at all
            for a in p2b.ARMS:
                w["proposals"][a][i] = np.zeros((0, 5))
        r = syn.run_pipeline(w)["result"]
        self.assertEqual(r["images"], 80)
        for c in p2b.CANDIDATES:
            self.assertEqual(r["precision"][c]["regions"], 650)                 # 65 images x 10; empty images add none
            self.assertEqual(sum(r["region_counts"][c].values()), 650)

    def test_zero_denominators_are_undefined_and_fail_closed(self):
        w = syn.world(80, seed=0)
        for i in w["proposals"]["C1"]:
            w["proposals"]["C1"][i] = np.zeros((0, 5))                          # C1 proposes nothing anywhere
        r = syn.run_pipeline(w)["result"]
        self.assertIsNone(r["precision"]["C1"]["conservative"])
        self.assertIsNone(r["Y"]["C1"])
        self.assertFalse(r["per_candidate"]["C1"]["PB3"])
        self.assertFalse(r["per_candidate"]["C1"]["PB1"])
        self.assertNotIn("C1", r["passing"])

    def test_no_ground_truth_objects_gives_undefined_recall(self):
        res = p2b._score_core({a: {1: np.array([[0, 0, 50, 50, .9]])} for a in p2b.ARMS},
                              {"images": {"1": []}}, {"images": {"1": []}}, {"items": []}, {"items": {}}, {}, [1],
                              {"f1": 1.0, "kappa": 1.0})
        self.assertIsNone(res["recall_gt_p1"]["B0"])
        self.assertTrue(all(not v["PB2"] for v in res["per_candidate"].values()))
        self.assertEqual(res["precision"]["C1"]["conservative"], 0.0)          # a region on nothing is not genuine

    def test_fail_closed_distribution(self):
        d = p2b._fail_closed(np.array([0.5, np.nan, 0.6]))
        self.assertEqual(d[1], -np.inf)
        self.assertTrue(np.isnan(p2b._ratio_dist(np.ones((2, 1)), np.array([1.0]), np.array([0.0]))).all())


# ====================================================================== guards
class GuardTests(unittest.TestCase):
    def test_execution_refused(self):
        with self.assertRaises(ScoringError):
            p2b.require_execution()

    def test_module_has_no_network_download_or_subprocess(self):
        for f in ("p2b.py", "p2b_synthetic.py"):
            src = (Path(p2b.__file__).parent / f).read_text()
            for bad in ("urllib", "urlopen", "requests", "subprocess", "socket", "download(", "ultralytics", "torch"):
                self.assertNotIn(bad, src, f"{f} contains {bad}")

    def test_tool_vocabularies_and_identity_rule_match(self):
        import re
        from second_sight_lab.x2a_taxonomy import EXACT_SYNSET
        html = (Path(p2b.__file__).parent.parent / "tools" / "p2b_annotator.html").read_text()
        grab = lambda name: json.loads(re.search(rf"const {name} = (\[.*?\]);", html).group(1))
        self.assertEqual(grab("COCO"), list(EXACT_SYNSET))
        self.assertEqual(tuple(grab("HOUSEHOLD")), p2b.HOUSEHOLD)
        self.assertEqual(tuple(grab("CATS")), p2b.PHASE2_CATEGORIES)
        self.assertEqual(set(grab("PLACEHOLDERS")), p2b.PLACEHOLDERS)
        self.assertIn("const PID_RE = /^P2B-[A-HJ-NP-Z2-9]{6}$/;", html)

    def test_tool_is_offline(self):
        html = (Path(p2b.__file__).parent.parent / "tools" / "p2b_annotator.html").read_text()
        self.assertIn("default-src 'none'", html)
        for bad in ("fetch(", "XMLHttpRequest", "WebSocket", "http://", "https://", "sendBeacon", "<script src"):
            self.assertNotIn(bad, html, bad)


if __name__ == "__main__":
    unittest.main()
