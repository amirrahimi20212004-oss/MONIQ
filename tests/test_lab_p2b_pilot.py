"""SS-PERCEPTION-002 P2-B single-observer exploratory pilot (amendment P2-B.3): synthetic fixtures only.

No image, download, model, inference or annotation. The formal P2-B scorer and tool are not modified and must reject
pilot files (and vice versa).
"""

from __future__ import annotations

import copy
import hashlib
import json
import re
import unittest
from pathlib import Path

import numpy as np

from second_sight_lab import p2a, p2b
from second_sight_lab import p2b_pilot as pl
from second_sight_lab import p2b_pilot_synthetic as ps
from second_sight_lab.errors import ScoringError
from tests.test_lab_x4_stages import Forbidden

ROOT = Path(pl.__file__).parent.parent


def keys_anywhere(obj):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield str(k)
            yield from keys_anywhere(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from keys_anywhere(v)


def rehash(locks, stage, name, data):
    locks = copy.deepcopy(locks)
    rec = next(r for r in locks if r["stage"] == stage)
    rec["files"][name] = hashlib.sha256(data).hexdigest()
    return locks


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.w = ps.world(40, seed=11)
        cls.out = ps.run_pipeline(cls.w)

    def files(self):
        return dict(self.out["files"])


# ====================================================================== selection, repeats, independence
class SelectionTests(unittest.TestCase):
    def info(self, n=400):
        return {"images": [{"id": 10_000 + k, "file_name": f"{10_000 + k:012d}.jpg", "license": 1} for k in range(n)]}

    def test_disjoint_from_formal_selection_and_deterministic(self):
        sel = pl.select_images(self.info())
        formal = {im["image_id"] for part in p2b.select_images(self.info()).values() for im in part}
        ids = [im["image_id"] for part in sel.values() for im in part]
        self.assertEqual([len(sel[k]) for k in ("practice", "study", "reserve")], [5, 80, 10])
        self.assertEqual(len(set(ids)), 95)
        self.assertFalse(set(ids) & formal)
        self.assertEqual(sel, pl.select_images({"images": list(reversed(self.info()["images"]))}))
        self.assertEqual(pl.independence_problems(sel, set(), set(), formal_ids=formal), [])
        self.assertTrue(pl.independence_problems(sel, {sel["study"][0]["image_id"]}, set()))

    def test_hidden_phase1_repeats(self):
        study = list(range(1, 81))
        slots = pl.phase1_slots(study)
        self.assertEqual(len(slots), 88)
        self.assertEqual([s["slot"] for s in slots], list(range(1, 89)))
        prim = pl.primary_slots({"slots": slots})
        reps = [(s["slot"], prim[s["image_id"]]) for s in slots if s["slot"] != prim[s["image_id"]]]
        self.assertEqual(len(reps), 8)
        self.assertTrue(all(r - p > pl.REPEAT_P1_MIN_GAP and p <= pl.REPEAT_P1_FROM_FIRST for r, p in reps))
        self.assertEqual(slots, pl.phase1_slots(study))
        self.assertEqual(sorted(prim), study)

    def test_too_few_images(self):
        with self.assertRaises(ScoringError):
            pl.select_images(self.info(150))


# ====================================================================== schemas: separate, fail closed
class SchemaTests(Base):
    def test_valid_synthetic_exports(self):
        man, obs = self.w["pilot_manifest"], ps.OBSERVER
        self.assertEqual(pl.validate_manifest(man), [])
        self.assertEqual(pl.validate_observer(obs), [])
        self.assertEqual(pl.validate_phase1(self.w["phase1"], man, obs), [])
        self.assertEqual(pl.validate_review(self.out["review"]), [])
        self.assertEqual(pl.validate_phase2(self.out["phase2"], self.out["review"], obs), [])

    def test_formal_and_pilot_files_are_mutually_rejected(self):
        man = self.w["pilot_manifest"]
        self.assertFalse(p2b.validate_export(p2b.blob(self.w["phase1"]), "phase1", manifest={"schema": p2b.SCHEMAS["manifest"], "images": man["images"]})["ok"])
        self.assertFalse(p2b.validate_export(p2b.blob(self.out["review"]), "review")["ok"])
        self.assertFalse(p2b.validate_export(p2b.blob(ps.OBSERVER), "participants")["ok"])
        formal_doc = {"schema": p2b.SCHEMAS["phase1"], "annotator": "A", "participant_id": ps.PID, "images": []}
        self.assertFalse(pl.validate_export(json.dumps(formal_doc), "phase1", manifest=man, observer=ps.OBSERVER)["ok"])
        self.assertFalse(pl.validate_export(json.dumps({**self.out["review"], "schema": p2b.SCHEMAS["review"]}), "review")["ok"])

    def test_malformed_exports_fail_closed_with_structured_errors(self):
        man, good = self.w["pilot_manifest"], self.w["phase1"]
        s0 = good["slots"][0]
        o0 = s0["objects"][0]
        cases = {
            "not json": b"{oops", "list": b"[]", "null": b"null",
            "slots not list": {**good, "slots": {}},
            "slot not object": {**good, "slots": [3]},
            "unknown slot": {**good, "slots": [{**s0, "slot": 999}]},
            "slot/image mismatch": {**good, "slots": [{**s0, "image_id": good["slots"][1]["image_id"]}]},
            "sha mismatch": {**good, "slots": [{**s0, "sha256": "0" * 64}]},
            "complete not bool": {**good, "slots": [{**s0, "complete": "yes"}]},
            "box nan": {**good, "slots": [{**s0, "objects": [{**o0, "box": [0, 0, float("nan"), 9]}]}]},
            "box too small": {**good, "slots": [{**s0, "objects": [{**o0, "box": [0, 0, 4, 4]}]}]},
            "extra field": {**good, "slots": [{**s0, "model": "C1"}]},
            "missing participant": {k: v for k, v in good.items() if k != "participant_id"},
            "wrong role": {**good, "role": "A"},
            "duplicate slot": {**good, "slots": [s0, s0]},
        }
        for name, raw in cases.items():
            r = pl.validate_export(json.dumps(raw) if isinstance(raw, dict) else raw, "phase1", manifest=man, observer=ps.OBSERVER)
            self.assertFalse(r["ok"], name)
            self.assertIsNone(r["doc"], name)
            self.assertTrue(r["errors"] and all(set(e) == {"path", "error"} and e["path"].startswith("$") for e in r["errors"]), name)

    def test_every_validator_survives_garbage(self):
        for kind in pl.VALIDATORS:
            for raw in (b"", b"0", b'"x"', b"[]", b"{}", b'{"schema": 1, "slots": 1, "items": 1, "labels": 1, "observer": 1, "images": 1}'):
                r = pl.validate_export(raw, kind, manifest=self.w["pilot_manifest"], review=self.out["review"], observer=ps.OBSERVER)
                self.assertFalse(r["ok"], (kind, raw))

    def test_review_carries_no_model_identity_or_score(self):
        rev = self.out["review"]
        self.assertTrue(all(set(it) == {"review_id", "image_id", "box"} for it in rev["items"]))
        bad = {**rev, "items": [{**rev["items"][0], "arm": "C1"}] + rev["items"][1:]}
        self.assertTrue(any("model information" in e for e in pl.validate_review(bad)))
        bad = {**rev, "items": [{**rev["items"][0], "score": 0.9}] + rev["items"][1:]}
        self.assertTrue(pl.validate_review(bad))
        text = json.dumps(rev)
        for word in ('"arm"', '"score"', '"rank"', "FastSAM", "YOLO", '"B0"', '"C1"'):
            self.assertNotIn(word, text)


# ====================================================================== identity
class IdentityTests(Base):
    def test_observer_registry(self):
        for bad in ({"schema": pl.SCHEMAS["observer"], "observer": {"participant_id": "P2B-XXXXXX", "role": "O"}},
                    {"schema": pl.SCHEMAS["observer"], "observer": {"participant_id": "P2B-QQQQQQ", "role": "O"}},
                    {"schema": pl.SCHEMAS["observer"], "observer": {"participant_id": ps.PID, "role": "A"}},
                    {"schema": pl.SCHEMAS["observer"], "observer": {"participant_id": ps.PID, "role": "O", "name": "Jo"}},
                    {"schema": pl.SCHEMAS["observer"], "observer": {"role": "O"}},
                    {"schema": p2b.SCHEMAS["participants"], "observer": {"participant_id": ps.PID, "role": "O"}}):
            self.assertTrue(pl.validate_observer(bad), bad)

    def test_exports_must_come_from_the_registered_observer(self):
        man = self.w["pilot_manifest"]
        self.assertTrue(pl.validate_phase1({**self.w["phase1"], "participant_id": "P2B-W9T3HC"}, man, ps.OBSERVER))
        self.assertTrue(pl.validate_phase2({**self.out["phase2"], "participant_id": "P2B-W9T3HC"}, self.out["review"], ps.OBSERVER))

    def test_pipeline_refuses_a_different_phase2_observer(self):
        f, locks = self.files(), self.out["locks"]
        p2 = {**self.out["phase2"], "participant_id": "P2B-W9T3HC"}
        f["phase2.json"] = pl.blob(p2)
        with self.assertRaises(ScoringError):
            pl.score(rehash(locks, "P2", "phase2.json", f["phase2.json"]), f)


# ====================================================================== locks and phase separation
class LockTests(Base):
    def test_untampered_scores(self):
        self.assertEqual(pl.score(self.out["locks"], self.files())["schema"], pl.SCHEMAS["result"])

    def test_every_locked_file_is_tamper_evident(self):
        for name in self.out["files"]:
            f = self.files(); f[name] = f[name] + b" "
            with self.assertRaises(ScoringError, msg=name):
                pl.score(self.out["locks"], f)

    def test_phase1_ground_truth_cannot_change_after_lock_even_if_rehashed(self):
        f = self.files()
        g = json.loads(f["gt_o1.json"]); k = next(iter(g["images"])); g["images"][k] = g["images"][k][1:]
        f["gt_o1.json"] = pl.blob(g)
        with self.assertRaisesRegex(ScoringError, "changed after pilot lock P1"):
            pl.score(self.out["locks"], f)
        with self.assertRaisesRegex(ScoringError, "recomputed"):
            pl.score(rehash(self.out["locks"], "P1", "gt_o1.json", f["gt_o1.json"]), f)
        f = self.files()
        d = json.loads(f["phase1.json"]); d["slots"][0]["objects"] = []
        f["phase1.json"] = pl.blob(d)
        with self.assertRaises(ScoringError):
            pl.score(rehash(self.out["locks"], "P1", "phase1.json", f["phase1.json"]), f)

    def test_phase2_cannot_modify_phase1_ground_truth(self):
        """A GT-O2 that drops or edits a Phase-1 object is refused, even when re-hashed at P2."""
        for mutate in ("drop", "move"):
            f = self.files()
            g = json.loads(f["gt_o2.json"])
            k = next(i for i, v in g["images"].items() if v)
            if mutate == "drop":
                g["images"][k] = g["images"][k][1:]
            else:
                g["images"][k][0]["box"] = [v + 30 for v in g["images"][k][0]["box"]]
            f["gt_o2.json"] = pl.blob(g)
            with self.assertRaises(ScoringError, msg=mutate):
                pl.score(rehash(self.out["locks"], "P2", "gt_o2.json", f["gt_o2.json"]), f)

    def test_phase2_judgements_do_not_change_phase1_recall(self):
        p2 = copy.deepcopy(self.out["phase2"])
        for lab in p2["labels"]:
            lab["category"] = "unresolvable"; lab.pop("box", None)
        alt = ps.run_pipeline(self.w, phase2=p2)["result"]
        self.assertEqual(alt["recall_on_observer_phase1_objects"], self.out["result"]["recall_on_observer_phase1_objects"])
        self.assertEqual(alt["observer_marked_objects_phase1"], self.out["result"]["observer_marked_objects_phase1"])
        self.assertEqual(alt["proposals_judged_genuine_phase2"]["new_objects"], 0)

    def test_pooling_requires_the_phase1_lock(self):
        with self.assertRaises(ScoringError):
            pl.pool_regions(self.out["locks"][:2], self.files(), self.w["proposals"])
        f = self.files(); f["phase1.json"] = f["phase1.json"] + b" "
        with self.assertRaises(ScoringError):
            pl.pool_regions(self.out["locks"][:3], f, self.w["proposals"])

    def test_order_repeats_relock_and_time(self):
        locks = self.out["locks"]
        with self.assertRaises(ScoringError):
            pl.score(locks[:-1], self.files())
        with self.assertRaises(ScoringError):
            pl.score([locks[0], locks[2], locks[1]] + locks[3:], self.files())
        relock = copy.deepcopy(locks); relock[-1]["files"]["gt_o1.json"] = relock[2]["files"]["gt_o1.json"]
        with self.assertRaisesRegex(ScoringError, "locked twice"):
            pl.score(relock, self.files())
        back = copy.deepcopy(locks); back[3]["at"] = "2026-12-01T00:00:00Z"
        with self.assertRaisesRegex(ScoringError, "earlier"):
            pl.score(back, self.files())
        with self.assertRaises(ScoringError):
            pl.lock_record("P1", {"phase1.json": b"x"}, "2026-12-01T00:00:00Z")
        with self.assertRaises(ScoringError):
            pl.lock_record("P0", {"protocol": b"x"}, "yesterday")

    def test_48_hour_gap_is_enforced(self):
        early = {"started_at": "2026-12-12T17:59:59Z"}                     # P1 at 2026-12-10T18:00:00Z
        with self.assertRaisesRegex(ScoringError, "48 h"):
            ps.run_pipeline(self.w, times=early)
        ok = ps.run_pipeline(self.w, times={"started_at": "2026-12-12T18:00:00Z"})
        self.assertEqual(ok["review"]["not_before"], "2026-12-12T18:00:00Z")
        f = self.files()                                                    # a review list with an earlier opening time
        r = json.loads(f["review.json"]); r["not_before"] = "2026-12-10T18:00:00Z"
        f["review.json"] = pl.blob(r)
        with self.assertRaisesRegex(ScoringError, "not-before"):
            pl.score(rehash(self.out["locks"], "P-inf", "review.json", f["review.json"]), f)
        with self.assertRaisesRegex(ScoringError, "before the review list"):
            ps.run_pipeline(self.w, times={"P-inf": "2026-12-13T12:00:00Z", "started_at": "2026-12-13T09:00:00Z"})

    def test_key_cannot_be_edited_even_if_rehashed(self):
        for mutate in ("rank", "drop_repeat"):
            f = self.files()
            k = json.loads(f["key.json"])
            if mutate == "rank":
                rid = next(iter(k["items"])); k["items"][rid][0]["rank"] += 1
            else:
                k["repeats"].pop(next(iter(k["repeats"])))
            f["key.json"] = pl.blob(k)
            with self.assertRaisesRegex(ScoringError, "recomputed", msg=mutate):
                pl.score(rehash(self.out["locks"], "P-inf", "key.json", f["key.json"]), f)


# ====================================================================== denominator, tracing, repeats
class DenominatorTests(unittest.TestCase):
    def test_every_proposal_counted_and_below_top10_traced(self):
        w = ps.world(30, seed=3)
        rng = np.random.default_rng(103)
        for arm in ("B1", "C1", "C2", "C3"):
            for i, rows in w["proposals"][arm].items():
                extra = np.c_[rng.uniform(0, 500, (40, 2)), rng.uniform(0, 500, (40, 2)) + 40, np.linspace(0.4, 0.01, 40)]
                w["proposals"][arm][i] = np.r_[rows, extra]
                w["hidden"][(arm, i)] = w["hidden"][(arm, i)] + ["background_stuff"] * 40
        out = ps.run_pipeline(w)
        r = out["result"]
        beyond = 0
        expected = {c: 0 for c in ("B1",) + pl.CANDIDATES}
        for i in sorted(int(k) for k in out["gt_o1"]["images"]):
            b0 = p2a.ranked(w["proposals"]["B0"][i])
            for c in expected:
                ranks = p2b.union_ranks(b0, p2a.ranked(w["proposals"][c][i]), 10)
                expected[c] += len(ranks); beyond += sum(x >= 10 for x in ranks)
        self.assertGreater(beyond, 50)
        self.assertEqual(r["union_added_traced"], expected)
        for a in pl.ARMS:
            self.assertEqual(sum(r["region_counts"][a].values()), r["precision"][a]["regions"])
        for c in pl.CANDIDATES:
            self.assertEqual(r["precision"][c]["regions"], 300)
        self.assertEqual(r["reviewed_regions"]["unlabelled"], 0)

    def test_unlabelled_regions_stay_in_the_denominator(self):
        w = ps.world(40, seed=5)
        base = ps.run_pipeline(w)
        p2 = copy.deepcopy(base["phase2"])
        p2["labels"] = p2["labels"][: len(p2["labels"]) // 2]
        out = ps.run_pipeline(w, phase2=p2)["result"]
        self.assertGreater(out["reviewed_regions"]["unlabelled"], 0)
        for c in pl.CANDIDATES:
            self.assertEqual(out["precision"][c]["regions"], base["result"]["precision"][c]["regions"])
            self.assertLessEqual(out["precision"][c]["conservative"], out["precision"][c]["sensitivity_unresolvable_as_genuine"])

    def test_hidden_repeats_never_affect_metrics(self):
        w = ps.world(40, seed=6)
        base = ps.run_pipeline(w)
        p2 = copy.deepcopy(base["phase2"])
        reps = set(base["key"]["repeats"])
        for lab in p2["labels"]:
            if lab["review_id"] in reps:
                lab["category"] = "texture"; lab.pop("box", None)
        alt = ps.run_pipeline(w, phase2=p2)["result"]
        for k in ("precision", "region_counts", "added_region_yield", "recall_on_observer_phase1_objects"):
            self.assertEqual(alt[k], base["result"][k], k)
        self.assertNotEqual(alt["self_consistency"]["phase2"], base["result"]["self_consistency"]["phase2"])
        p1 = copy.deepcopy(w["phase1"])
        prim = pl.primary_slots(w["pilot_manifest"])
        for s in p1["slots"]:
            if s["slot"] != prim[s["image_id"]]:
                s["objects"] = []
        w2 = {**w, "phase1": p1}
        alt = ps.run_pipeline(w2)["result"]
        self.assertEqual(alt["recall_on_observer_phase1_objects"], base["result"]["recall_on_observer_phase1_objects"])
        self.assertEqual(alt["self_consistency"]["phase1"]["object_f1"], 0.0)

    def test_repeats_are_hidden_and_separated(self):
        out = ps.run_pipeline(ps.world(40, seed=8))
        rev, key = out["review"], out["key"]
        self.assertEqual(len(key["repeats"]), int(np.ceil(0.05 * len(key["items"]))))
        self.assertEqual(len(rev["items"]), len(key["items"]) + len(key["repeats"]))
        pos = {it["review_id"]: n for n, it in enumerate(rev["items"])}
        by = {it["review_id"]: it for it in rev["items"]}
        for r, o in key["repeats"].items():
            self.assertGreaterEqual(abs(pos[r] - pos[o]), pl.P2_REPEAT_MIN_GAP)
            self.assertEqual((by[r]["image_id"], by[r]["box"]), (by[o]["image_id"], by[o]["box"]))
            self.assertRegex(r, r"^r[0-9a-f]{12}$")


# ====================================================================== self-consistency (hand-checked)
class SelfConsistencyTests(unittest.TestCase):
    def test_phase1_self_consistency_by_hand(self):
        man = {"slots": [{"slot": 1, "image_id": 7}, {"slot": 2, "image_id": 7}]}
        o = lambda oid, b: {"oid": oid, "box": b, "type": {"kind": "coco", "value": "cup"},
                            "flags": {"occluded": False, "truncated": False, "ambiguous": False, "group": False}}
        doc = {"slots": [{"slot": 1, "complete": True, "objects": [o("o1", [0, 0, 40, 40]), o("o2", [100, 100, 140, 140]), o("o3", [200, 0, 240, 40])]},
                         {"slot": 2, "complete": True, "objects": [o("o1", [1, 1, 41, 41]), o("o2", [101, 99, 141, 139])]}]}
        r = pl.phase1_self_consistency(doc, man)
        self.assertEqual((r["repeat_pairs"], r["matched"]), (1, 2))
        self.assertAlmostEqual(r["object_f1"], 0.8)
        self.assertIn("not inter-annotator agreement", r["what"])

    def test_phase2_self_consistency_by_hand(self):
        key = {"repeats": {"rB": "rA", "rD": "rC", "rF": "rE"}}
        doc = {"labels": [{"review_id": "rA", "category": "part"}, {"review_id": "rB", "category": "part"},
                          {"review_id": "rC", "category": "missed_object"}, {"review_id": "rD", "category": "poor_fit"},
                          {"review_id": "rE", "category": "texture"}]}
        r = pl.phase2_self_consistency(doc, key)
        self.assertEqual((r["repeat_pairs"], r["repeats_planned"]), (2, 3))
        self.assertAlmostEqual(r["same_category_share"], 0.5)
        self.assertAlmostEqual(r["same_object_vs_not_share"], 1.0)


# ====================================================================== reporting: descriptive only
class ReportingTests(Base):
    def test_no_agreement_no_gates_no_decision(self):
        r = self.out["result"]
        keys = {k.lower() for k in keys_anywhere(r)}
        for bad in ("kappa", "agreement", "inter_annotator", "decision", "passing", "preferred", "holm", "pb0", "pb1",
                    "pb2", "pb3", "pb4", "gate", "pass", "fail", "winner", "significant"):
            self.assertFalse(any(bad in k for k in keys), bad)
        self.assertIn("NOT THE P2-B STUDY", r["label"])
        self.assertIn("inter-annotator agreement", r["not_claimed"])
        self.assertIn("real-world safety", r["not_claimed"])
        self.assertIn("exclude observer error", r["uncertainty_note"])
        self.assertIn("not inter-annotator agreement", r["self_consistency"]["phase1"]["what"])

    def test_marked_objects_kept_apart_from_judged_genuine(self):
        r = self.out["result"]
        self.assertIn("observer_marked_objects_phase1", r)
        self.assertIn("proposals_judged_genuine_phase2", r)
        for a in pl.ARMS:
            p = r["precision"][a]
            self.assertEqual(p["genuine_matching_phase1_marked_objects"] + p["genuine_only_by_phase2_judgement"], r["region_counts"][a]["genuine"])

    def test_intervals_and_planted_values(self):
        with Forbidden():
            r = ps.run_pipeline(ps.world(80, seed=0))["result"]
        for a in pl.ARMS:
            lo, hi = r["precision"][a]["ci95"]
            self.assertLessEqual(lo, r["precision"][a]["conservative"]); self.assertGreaterEqual(hi, r["precision"][a]["conservative"])
        self.assertAlmostEqual(r["precision"]["C3"]["conservative"], 0.58, delta=0.05)
        self.assertAlmostEqual(r["precision"]["C1"]["conservative"], 0.40, delta=0.05)

    def test_warning_signs_are_descriptive_not_gates(self):
        ws = self.out["result"]["warning_signs"]
        self.assertIn("NOT pass/fail gates", ws["what"])
        self.assertEqual(set(ws["signs"]), set(pl.WARNING_SIGNS))
        self.assertTrue(all(set(v) == {"raised", "meaning"} and isinstance(v["raised"], bool) for v in ws["signs"].values()))
        bad = {"genuine": 0.1, "duplicate": 0.2, "part": 0.35, "background": 0.35, "n": (10, 10)}
        mix = {"B0": {"genuine": 0.95, "duplicate": 0, "part": 0.02, "background": 0.03, "n": (1, 5)},
               "B1": {"genuine": 0.45, "duplicate": 0.3, "part": 0.1, "background": 0.15, "n": (10, 10)}, "C1": bad, "C2": bad, "C3": bad}
        r = ps.run_pipeline(ps.world(80, seed=5, arm_mix=mix))["result"]
        self.assertTrue(r["warning_signs"]["signs"]["W1_low_precision_everywhere"]["raised"])
        self.assertTrue(r["warning_signs"]["signs"]["W3_no_yield_beyond_low_threshold"]["raised"])
        small = ps.run_pipeline(ps.world(30, seed=2))["result"]
        self.assertTrue(small["warning_signs"]["signs"]["W6_incomplete"]["raised"])


# ====================================================================== empty cases
class EmptyCaseTests(unittest.TestCase):
    def test_empty_images_and_no_proposals(self):
        w = ps.world(40, seed=9)
        for s in w["phase1"]["slots"]:
            if s["image_id"] <= 5:
                s["objects"] = []
        for a in pl.ARMS:
            for i in range(1, 8):
                w["proposals"][a][i] = np.zeros((0, 5))
        r = ps.run_pipeline(w)["result"]
        self.assertEqual(r["images"]["completed"], 40)
        for c in pl.CANDIDATES:
            self.assertEqual(r["precision"][c]["regions"], 330)

    def test_an_arm_with_no_regions_is_undefined_not_zero(self):
        w = ps.world(40, seed=9)
        for i in w["proposals"]["C2"]:
            w["proposals"]["C2"][i] = np.zeros((0, 5))
        r = ps.run_pipeline(w)["result"]
        self.assertIsNone(r["precision"]["C2"]["conservative"])
        self.assertIsNone(r["precision"]["C2"]["ci95"])
        self.assertIsNone(r["added_region_yield"]["C2"]["point"])

    def test_incomplete_images_are_excluded_and_listed(self):
        w = ps.world(40, seed=9)
        prim = pl.primary_slots(w["pilot_manifest"])
        for s in w["phase1"]["slots"]:
            if s["image_id"] in (3, 4) and s["slot"] == prim[s["image_id"]]:
                s["complete"] = False
        r = ps.run_pipeline(w)["result"]
        self.assertEqual((r["images"]["completed"], r["images"]["incomplete"]), (38, [3, 4]))


# ====================================================================== guards and tool
class GuardTests(unittest.TestCase):
    def test_execution_refused(self):
        with self.assertRaises(ScoringError):
            pl.require_execution()

    def test_modules_have_no_network_download_or_model_code(self):
        for f in ("p2b_pilot.py", "p2b_pilot_synthetic.py"):
            src = (ROOT / "second_sight_lab" / f).read_text()
            for bad in ("urllib", "urlopen", "requests", "subprocess", "socket", "download(", "ultralytics", "torch"):
                self.assertNotIn(bad, src, f"{f} contains {bad}")

    def test_tool_is_offline_and_separate(self):
        html = (ROOT / "tools" / "p2b_pilot_annotator.html").read_text()
        self.assertIn("default-src 'none'", html)
        for bad in ("fetch(", "XMLHttpRequest", "WebSocket", "http://", "https://", "sendBeacon", "<script src"):
            self.assertNotIn(bad, html, bad)
        for word in ("FastSAM", "YOLO", '"arm"', "score"):
            self.assertNotIn(word, html.replace("scorer", ""), word)

    def test_tool_vocabularies_match_the_scorer(self):
        from second_sight_lab.x2a_taxonomy import EXACT_SYNSET
        html = (ROOT / "tools" / "p2b_pilot_annotator.html").read_text()
        grab = lambda name: json.loads(re.search(rf"const {name} = (\[.*?\]);", html).group(1))
        self.assertEqual(grab("COCO"), list(EXACT_SYNSET))
        self.assertEqual(tuple(grab("HOUSEHOLD")), p2b.HOUSEHOLD)
        self.assertEqual(tuple(grab("CATS")), pl.CATEGORIES)
        self.assertEqual(set(grab("PLACEHOLDERS")), p2b.PLACEHOLDERS)
        self.assertIn("const PID_RE = /^P2B-[A-HJ-NP-Z2-9]{6}$/;", html)
        for k, v in {"manifest": pl.SCHEMAS["manifest"], "phase1": pl.SCHEMAS["phase1"], "review": pl.SCHEMAS["review"],
                     "phase2": pl.SCHEMAS["phase2"]}.items():
            self.assertIn(f'{k}:"{v}"', html.replace(" ", ""))


if __name__ == "__main__":
    unittest.main()
