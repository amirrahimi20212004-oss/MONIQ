"""SS-PERCEPTION-001 X2a: taxonomy, claim and object classification, statistics, gates and supervisor.

Synthetic only: categories, annotations and claims are constructed by hand. The
one exception is the archive check, which re-hashes the committed evidence
archive and recounts its claims without scoring them against LVIS.
"""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from itertools import product
from pathlib import Path

import numpy as np

from second_sight_lab import x2a
from second_sight_lab import x2a_taxonomy as xt
from second_sight_lab.errors import ScoringError

READY = lambda: {"ready": True, "problems": []}  # noqa: E731


def fake_sample(free=60, oom_kill=0):
    return {"platform": "linux", "swap_used_mb": 0.0, "free_percent": free, "ollama_rss_mb": 0.0,
            "lab_peak_rss_mb": 0.0, "time": 0.0, "cgroup": {"version": 1, "events": {"oom_kill": oom_kill, "max": 0}},
            "psi": {"full": {"avg10": 0.0}}}


def synthetic_categories(extra_oov=("lamp", "statue_(sculpture)")):
    """Every name the frozen taxonomy references, plus plain OOV categories."""
    cats, seen = [], set()

    def add(name, synset):
        if name in seen:
            return
        seen.add(name)
        cats.append({"id": len(cats) + 1, "name": name, "synset": synset})

    for k, syn in xt.EXACT_SYNSET.items():
        if k not in xt.UNMAPPED:
            add(k.replace(" ", "_") + "_exact", syn)
    names = [n for v in xt.SUBTYPE.values() for n in v] + [n for v in xt.AMBIGUOUS.values() for n in v] \
        + [n for v in xt.HOUSEHOLD_OOV.values() for n in v] + list(extra_oov)
    for n in names:
        add(n, n + ".n.99")
    return cats


CATS = synthetic_categories()
TAX = xt.Taxonomy(CATS, list(xt.EXACT_SYNSET))
CID = {c["name"]: c["id"] for c in CATS}


def ann(aid, name, box, image_id=1):
    x0, y0, x1, y1 = box
    return {"id": aid, "image_id": image_id, "category_id": CID[name], "bbox": [x0, y0, x1 - x0, y1 - y0],
            "area": (x1 - x0) * (y1 - y0), "xyxy": (float(x0), float(y0), float(x1), float(y1))}


def image(neg=(), not_exh=(), image_id=1):
    return {"id": image_id, "neg_category_ids": [CID[n] for n in neg],
            "not_exhaustive_category_ids": [CID[n] for n in not_exh]}


def claim(label, box, score=0.8, image_id=1, index=0, category="background"):
    return {"label": label, "box": list(box), "score": score, "image_id": image_id, "index": index,
            "category": category}


BOX = (0, 0, 100, 100)
NEAR = (60, 60, 160, 160)       # IoU with BOX = 1600 / 18400 = 0.087
PARTIAL = (0, 0, 100, 40)       # IoU with BOX = 0.4


class TaxonomyTests(unittest.TestCase):
    def test_relations(self):
        self.assertEqual(TAX.relation("cup", CID["mug"]), "accept")
        self.assertEqual(TAX.relation("cup", CID["cup_exact"]), "accept")
        self.assertEqual(TAX.relation("dining table", CID["table"]), "ambiguous")
        self.assertEqual(TAX.relation("chair", CID["table"]), "other_related")
        self.assertEqual(TAX.relation("cup", CID["bowl_exact"]), "other_coco")
        self.assertEqual(TAX.relation("cup", CID["lamp"]), "oov")
        self.assertEqual(TAX.relation("person", CID["toilet_tissue"]), "oov")
        self.assertEqual(TAX.relation("person", CID["coat"]), "ambiguous")
        self.assertNotIn("hot dog", TAX.exact)

    def test_household_is_never_accepted(self):
        for cs in TAX.household.values():
            self.assertFalse(cs & set(TAX.accept_owner))

    def test_unknown_name_is_refused(self):
        with self.assertRaises(ScoringError):
            xt.Taxonomy([c for c in CATS if c["name"] != "mug"], list(xt.EXACT_SYNSET))

    def test_hot_dog_must_stay_unmapped(self):
        cats = CATS + [{"id": 9999, "name": "frank", "synset": "frank.n.02"}]
        with self.assertRaises(ScoringError):
            xt.Taxonomy(cats, list(xt.EXACT_SYNSET))

    def test_coco_list_must_match(self):
        with self.assertRaises(ScoringError):
            xt.Taxonomy(CATS, list(xt.EXACT_SYNSET)[:-1])


class ClaimTests(unittest.TestCase):
    def st(self, c, anns, im):
        return x2a.classify_claim(c, anns, im, TAX)

    def test_subtype_is_correct(self):
        self.assertEqual(self.st(claim("cup", BOX), [ann(1, "mug", BOX)], image())["status"], x2a.LVIS_CORRECT)

    def test_oov_confirmed_by_negative(self):
        r = self.st(claim("cup", BOX), [ann(1, "lamp", BOX)], image(neg=["cup_exact"]))
        self.assertEqual(r["status"], x2a.OOV_CONFIRMED)
        self.assertEqual(r["lvis_category"], "lamp")
        self.assertFalse(r["strict_confirmed"])          # mug, teacup ... unverified
        r = self.st(claim("cup", BOX), [ann(1, "lamp", BOX)],
                    image(neg=["cup_exact", "mug", "teacup", "Dixie_cup"]))
        self.assertTrue(r["strict_confirmed"])

    def test_oov_confirmed_by_exhaustive_positive(self):
        anns = [ann(1, "lamp", BOX), ann(2, "cup_exact", (500, 500, 540, 540))]
        self.assertEqual(self.st(claim("cup", BOX), anns, image())["status"], x2a.OOV_CONFIRMED)
        self.assertEqual(self.st(claim("cup", BOX), anns, image(not_exh=["cup_exact"]))["status"],
                         x2a.OOV_UNCONFIRMED)

    def test_oov_unconfirmed_when_class_unevaluated(self):
        self.assertEqual(self.st(claim("cup", BOX), [ann(1, "lamp", BOX)], image())["status"], x2a.OOV_UNCONFIRMED)

    def test_oov_near_claimed_class(self):
        anns = [ann(1, "lamp", BOX), ann(2, "mug", PARTIAL)]
        self.assertEqual(self.st(claim("cup", BOX), anns, image(neg=["cup_exact"]))["status"], x2a.OOV_NEAR)

    def test_near_threshold_boundary(self):
        anns = [ann(1, "lamp", BOX), ann(2, "mug", NEAR)]   # IoU 0.087 < 0.1: not near
        self.assertEqual(self.st(claim("cup", BOX), anns, image(neg=["cup_exact"]))["status"], x2a.OOV_CONFIRMED)

    def test_ambiguous_wins_over_better_oov_match(self):
        anns = [ann(1, "lamp", BOX), ann(2, "glass_(drink_container)", (0, 0, 100, 70))]
        self.assertEqual(self.st(claim("cup", BOX), anns, image(neg=["cup_exact"]))["status"], x2a.AMBIGUOUS)

    def test_in_vocab_confusion_and_related(self):
        r = self.st(claim("cup", BOX), [ann(1, "bowl_exact", BOX)], image())
        self.assertEqual((r["status"], r["true_coco"]), (x2a.IN_VOCAB_CONFUSION, "bowl"))
        self.assertEqual(self.st(claim("chair", BOX), [ann(1, "table", BOX)], image())["status"],
                         x2a.IN_VOCAB_RELATED)

    def test_highest_iou_match_decides(self):
        anns = [ann(1, "bowl_exact", (0, 0, 100, 60)), ann(2, "lamp", (0, 0, 100, 95))]
        r = self.st(claim("cup", BOX), anns, image(neg=["cup_exact"]))
        self.assertEqual((r["status"], r["match"]), (x2a.OOV_CONFIRMED, 2))

    def test_unmatched_claims(self):
        self.assertEqual(self.st(claim("cup", BOX), [ann(1, "mug", PARTIAL)], image())["status"], x2a.LOCALISATION)
        self.assertEqual(self.st(claim("cup", BOX), [], image(neg=["cup_exact"]))["status"], x2a.CLASS_ABSENT)
        self.assertEqual(self.st(claim("cup", BOX), [], image())["status"], x2a.NO_EVIDENCE)
        self.assertEqual(self.st(claim("hot dog", BOX), [ann(1, "lamp", BOX)], image())["status"],
                         x2a.UNMAPPED_STATUS)

    def test_iou_exactly_half_matches(self):
        half = (0, 0, 100, 50)                     # IoU 0.5 exactly
        self.assertAlmostEqual(x2a.iou(BOX, half), 0.5)
        self.assertEqual(self.st(claim("cup", BOX), [ann(1, "mug", half)], image())["status"], x2a.LVIS_CORRECT)

    def test_every_status_is_resolved_or_unresolvable(self):
        self.assertEqual(set(x2a.RESOLVED) & set(x2a.UNRESOLVABLE), set())
        self.assertEqual(len(x2a.CLAIM_STATUSES), 11)


class ObjectTests(unittest.TestCase):
    def objs(self, anns, claims, im):
        res = [x2a.classify_claim(c, anns, im, TAX) for c in claims]
        return {o.get("lvis_category") or o.get("coco_class"): o["status"]
                for o in x2a.classify_objects(anns, claims, res, TAX)}

    def test_household_statuses(self):
        a = [ann(1, "toilet_tissue", BOX)]
        self.assertEqual(self.objs(a, [], image()), {"toilet_tissue": x2a.SILENT})
        self.assertEqual(self.objs(a, [claim("toilet", BOX)], image(neg=["toilet_exact"])),
                         {"toilet_tissue": x2a.NAMED_WRONG_CONFIRMED})
        self.assertEqual(self.objs(a, [claim("toilet", BOX)], image()), {"toilet_tissue": x2a.OBJ_UNRESOLVED})

    def test_worn_coat_covered_by_correct_person(self):
        a = [ann(1, "coat", (0, 0, 100, 80)), ann(2, "person_exact", BOX)]
        self.assertEqual(self.objs(a, [claim("person", BOX)], image())["coat"], x2a.COVERED_BY_CORRECT)

    def test_in_vocab_statuses(self):
        a = [ann(1, "mug", BOX)]
        self.assertEqual(self.objs(a, [claim("cup", BOX)], image()), {"cup": x2a.DETECTED})
        self.assertEqual(self.objs(a, [claim("bowl", BOX)], image()), {"cup": x2a.NAMED_WRONG})
        self.assertEqual(self.objs(a, [], image()), {"cup": x2a.SILENT})

    def test_ambiguous_and_other_objects_are_not_scored(self):
        a = [ann(1, "table", BOX), ann(2, "lamp", (200, 200, 300, 300))]
        self.assertEqual(self.objs(a, [], image()), {})


class StatsTests(unittest.TestCase):
    def test_wilson(self):
        self.assertIsNone(x2a.wilson(0, 0))
        lo, hi = x2a.wilson(5, 10)
        self.assertAlmostEqual(lo, 0.23659, places=4)
        self.assertAlmostEqual(hi, 0.76341, places=4)
        self.assertEqual(x2a.wilson(0, 10)[0], 0.0)

    def test_weighted_auroc_matches_brute_force(self):
        rng = np.random.default_rng(1)
        p, n = rng.integers(0, 5, 30).astype(float), rng.integers(0, 5, 40).astype(float)
        wp, wn = rng.integers(0, 3, 30).astype(float), rng.integers(0, 3, 40).astype(float)
        num = sum(a * b * (1.0 if x > y else 0.5 if x == y else 0.0)
                  for (x, a), (y, b) in product(zip(p, wp), zip(n, wn)))
        self.assertAlmostEqual(x2a.weighted_auroc(p, wp, n, wn), num / (wp.sum() * wn.sum()))
        self.assertIsNone(x2a.weighted_auroc(p, np.zeros(30), n, wn))

    def test_bootstrap_weights_reproducible(self):
        a, b = x2a.resample_weights(7, 50), x2a.resample_weights(7, 50)
        self.assertTrue(np.array_equal(a, b))
        self.assertTrue(np.all(a.sum(axis=1) == 7))

    def test_xywh(self):
        self.assertEqual(x2a.xywh_to_xyxy([1, 2, 3, 4]), (1.0, 2.0, 4.0, 6.0))


def synthetic_lvis():
    """Four val images (one not in LVIS) with known outcomes."""
    anns = [ann(1, "mug", BOX, 1), ann(2, "lamp", (200, 200, 300, 300), 1),
            ann(3, "toilet_tissue", BOX, 2), ann(4, "person_exact", (300, 300, 400, 400), 3)]
    lv = {"categories": CATS, "annotations": [{k: v for k, v in a.items() if k != "xyxy"} for a in anns],
          # image 1: cup exact not verified (only a mug is annotated); image 2: toilet verified absent
          "images": [image(image_id=1), image(neg=["toilet_exact"], image_id=2), image(image_id=3)]}
    claims = [claim("cup", BOX, 0.9, 1, 0, "tp"), claim("cup", (200, 200, 300, 300), 0.6, 1, 1, "background"),
              claim("toilet", BOX, 0.7, 2, 2, "background"), claim("person", (300, 300, 400, 400), 0.95, 3, 3, "tp"),
              claim("dog", BOX, 0.8, 4, 4, "background")]
    return lv, claims


class EvaluateTests(unittest.TestCase):
    def test_end_to_end(self):
        lv, claims = synthetic_lvis()
        out = x2a.evaluate(claims, [1, 2, 3, 4], lv, TAX, resamples=200)
        r = out["result"]
        self.assertEqual(r["coverage"]["covered_images"], 3)
        self.assertEqual(r["coverage"]["excluded_claims"], 1)
        st = {row["index"]: row["status"] for row in out["rows"]}
        self.assertEqual(st, {0: x2a.LVIS_CORRECT, 1: x2a.OOV_UNCONFIRMED, 2: x2a.OOV_CONFIRMED,
                              3: x2a.LVIS_CORRECT})
        self.assertEqual(r["claims_all"]["oov_confirmed_share"]["k"], 1)
        self.assertEqual(r["claims_all"]["oov_candidate_share_upper"]["k"], 2)
        self.assertEqual(r["household_objects"]["by_item"]["toilet roll (SS-002 recordings)"]
                         [x2a.NAMED_WRONG_CONFIRMED], 1)
        self.assertEqual(r["mapping_validity"]["tp_oov_confirmed"]["k"], 0)
        self.assertEqual(r["oov_confirmed_pairs_top"], [{"claimed": "toilet", "lvis": "toilet_tissue", "n": 1}])
        self.assertEqual(r["score_separation"]["all"]["auroc"], 1.0)

    def test_gate_decisions(self):
        def result(q1a_k=0, q1b=(95, 100), q2=(60, 100), conf=10, cand=20, n=2000, hh=150):
            return {"mapping_validity": {"tp_oov_confirmed": x2a.rate(q1a_k, 5000),
                                         "tp_lvis_correct_where_exact_annotated": x2a.rate(*q1b)},
                    "resolvability_non_tp": {"all": x2a.rate(*q2)},
                    "claims_all": {"oov_confirmed_share": x2a.rate(conf, n),
                                   "oov_candidate_share_upper": x2a.rate(cand, n)},
                    "household_objects": {"pooled": {"n": hh}}}
        self.assertEqual(x2a.gates(result(), [])["decision"], "PASS")
        self.assertEqual(x2a.gates(result(), ["hash"])["decision"], "FAIL")
        self.assertEqual(x2a.gates(result(q1a_k=60), [])["decision"], "FAIL")
        self.assertEqual(x2a.gates(result(q1b=(80, 100)), [])["decision"], "FAIL")
        self.assertEqual(x2a.gates(result(q2=(40, 100)), [])["decision"], "INCONCLUSIVE")
        self.assertEqual(x2a.gates(result(q2=(20, 100)), [])["decision"], "FAIL")
        self.assertEqual(x2a.gates(result(cand=60), [])["decision"], "INCONCLUSIVE")   # width 2.5 points
        self.assertEqual(x2a.gates(result(hh=50), [])["decision"], "INCONCLUSIVE")
        self.assertEqual(x2a.gates(result(hh=10), [])["decision"], "FAIL")


class InputTests(unittest.TestCase):
    def test_committed_archive_verifies(self):
        claims, image_ids, info = x2a.load_archive_inputs()
        self.assertEqual(len(claims), 13723)
        self.assertEqual(len(image_ids), 5000)
        self.assertEqual(info["counts"], x2a.EXPECTED_CLAIMS)

    def test_tampered_archive_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "a.tar.xz"
            p.write_bytes(b"not the archive")
            with self.assertRaises(ScoringError):
                x2a.load_archive_inputs(p)

    def test_lvis_hash_is_checked(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / x2a.LVIS["json"]).write_text("{}")
            with self.assertRaises(ScoringError):
                x2a.load_lvis(Path(tmp))


class SupervisorTests(unittest.TestCase):
    def run_child(self, code, samples, **kw):
        it = iter(samples)
        with tempfile.TemporaryDirectory() as tmp:
            path, summary = x2a.supervise([sys.executable, "-c", code], label="test", results_dir=Path(tmp),
                                          sample=lambda pid: next(it, fake_sample()), interval=0.05,
                                          ready=READY, **kw)
            saved = json.loads((path / "supervisor.json").read_text())
        return summary, saved

    def test_clean_child(self):
        code = "import os; print('Run complete: /x/y' if os.environ['SS_X2A_SUPERVISOR_RUN'] else '')"
        summary, saved = self.run_child(code, [fake_sample()] * 200)
        self.assertEqual((summary["exit_code"], summary["aborted"], summary["child_run"]), (0, False, "/x/y"))
        self.assertEqual(saved["rule"]["min_free_percent"], 20)

    def test_memory_floor_aborts(self):
        summary, _ = self.run_child("import time; time.sleep(30)", [fake_sample()] + [fake_sample(free=15)] * 50)
        self.assertTrue(summary["aborted"])
        self.assertLess(summary["duration_s"], 20)

    def test_time_limit_aborts(self):
        summary, _ = self.run_child("import time; time.sleep(30)", [fake_sample()] * 1000, time_limit_s=0.3)
        self.assertTrue(summary["aborted"])
        self.assertIn("time limit", summary["abort_reason"])

    def test_score_refuses_unsupervised(self):
        with self.assertRaises(ScoringError):
            x2a.require_supervised()


if __name__ == "__main__":
    unittest.main()
