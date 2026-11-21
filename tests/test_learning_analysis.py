"""SS-LEARNING-001 Stage 3: consensus, calibration, uncertainty, certificates and routing (synthetic only)."""

from __future__ import annotations

import unittest

import numpy as np

from second_sight_learning.analysis import calibration as cal
from second_sight_learning.analysis import reliability as rel
from second_sight_learning.analysis.consensus import consensus, disagreement
from second_sight_learning.analysis.decision import route
from second_sight_learning.analysis.pipeline import analyse_items
from second_sight_learning.config import load_config
from second_sight_learning.dataset.labels import resolve
from second_sight_learning.util import GovernanceError

from tests.test_learning_support import Env


def prop(pid, teacher, family, label, box, score):
    return {"proposal_id": pid, "teacher_id": teacher, "family": family, "label": label, "box": list(box),
            "raw_score": score, "score": score}


RAN = {"a": {"family": "f1", "class_agnostic": False}, "b": {"family": "f1", "class_agnostic": False},
       "c": {"family": "f2", "class_agnostic": False}, "g": {"family": "f3", "class_agnostic": True}}


class ConsensusTests(unittest.TestCase):
    def setUp(self) -> None:
        self.cfg = load_config()

    def test_grouping_is_deterministic_and_one_proposal_per_teacher(self) -> None:
        ps = [prop("1", "a", "f1", "cup", (10, 10, 30, 30), 0.9), prop("3", "c", "f2", "cup", (12, 10, 31, 30), 0.7),
              prop("4", "g", "f3", None, (10, 11, 30, 31), 0.6), prop("2", "a", "f1", "cup", (11, 11, 31, 31), 0.5)]
        first = consensus(ps, RAN, self.cfg)
        second = consensus(list(reversed(ps)), RAN, self.cfg)
        self.assertEqual([r["members"] for r in first], [r["members"] for r in second])
        self.assertEqual(len(first), 2)  # teacher a's second box opens its own region
        main = max(first, key=lambda r: r["n_teachers"])
        self.assertEqual(main["n_teachers"], 3)
        self.assertEqual(main["agnostic_support"], ["g"])
        self.assertEqual(main["silent_teachers"], ["b"])

    def test_same_family_agreement_is_down_weighted(self) -> None:
        ps = [prop("1", "a", "f1", "cup", (0, 0, 20, 20), 0.8), prop("2", "b", "f1", "cup", (0, 0, 20, 20), 0.8)]
        region = consensus(ps, RAN, self.cfg)[0]
        self.assertAlmostEqual(region["votes"]["cup"], 0.8 + 0.5 * 0.8)
        self.assertEqual(region["n_families"], 1)

    def test_contradiction_and_agnostic_only_flags(self) -> None:
        ps = [prop("1", "a", "f1", "cup", (0, 0, 20, 20), 0.8), prop("2", "c", "f2", "bottle", (1, 0, 20, 21), 0.7)]
        region = consensus(ps, RAN, self.cfg)[0]
        self.assertTrue(region["contradiction"])
        self.assertGreaterEqual(disagreement(region), 0.75)
        lone = consensus([prop("9", "g", "f3", None, (50, 50, 60, 60), 0.4)], RAN, self.cfg)[0]
        self.assertTrue(lone["agnostic_only"])
        self.assertIsNone(lone["top_label"])


class CalibrationTests(unittest.TestCase):
    def test_isotonic_is_monotone_and_reduces_ece_on_overconfident_scores(self) -> None:
        rng = np.random.default_rng(0)
        s = rng.random(4000)
        y = (rng.random(4000) < s ** 3).astype(int)  # raw scores far above the true probability
        fitted = cal.Isotonic().fit(s[:2000], y[:2000])
        grid = np.linspace(0, 1, 101)
        self.assertTrue(np.all(np.diff(fitted.predict(grid)) >= -1e-12))
        before = cal.ece(s[2000:], y[2000:])
        after = cal.ece(fitted.predict(s[2000:]), y[2000:])
        self.assertLess(after, before / 3)

    def test_platt_and_histogram_and_round_trip(self) -> None:
        rng = np.random.default_rng(1)
        s = rng.random(3000)
        y = (rng.random(3000) < s ** 2).astype(int)
        for method in ("platt", "histogram", "isotonic"):
            c = cal.make(method).fit(s, y)
            again = cal.from_params(method, c.params())
            self.assertTrue(np.allclose(c.predict(s[:50]), again.predict(s[:50]), atol=1e-5), method)
            self.assertLess(cal.ece(c.predict(s), y), cal.ece(s, y))

    def test_clopper_pearson_known_values(self) -> None:
        self.assertAlmostEqual(rel.clopper_pearson_lower(200, 200, 0.95), 0.05 ** (1 / 200), places=6)
        self.assertEqual(rel.clopper_pearson_lower(0, 50, 0.95), 0.0)
        lower = rel.clopper_pearson_lower(190, 200, 0.95)
        self.assertTrue(0.90 < lower < 0.95)


class RoutingTests(unittest.TestCase):
    def setUp(self) -> None:
        self.cfg = load_config()
        self.sig = {"confidence": 0.97, "n_teachers": 3, "contradiction": False, "class_ambiguity": 0.0,
                    "ood_image": False, "temporal_instability": 0.0, "novelty": 0.0, "max_raw_score": 0.9}

    def test_high_needs_certificate_and_train_role(self) -> None:
        cert = {"cert_id": "cert-1"}
        self.assertEqual(route(self.sig, top_label="cup", item_role="train", certificate=cert, cfg=self.cfg)["action"],
                         "pseudo_label")
        no_cert = route(self.sig, top_label="cup", item_role="train", certificate=None, cfg=self.cfg)
        self.assertEqual((no_cert["category"], no_cert["action"]), ("high", "review"))
        calib = route(self.sig, top_label="cup", item_role="calibration", certificate=cert, cfg=self.cfg)
        self.assertEqual(calib["action"], "review")

    def test_bands(self) -> None:
        cases = [({"confidence": 0.5}, "medium", "review"), ({"confidence": 0.1}, "low", "quarantine"),
                 ({"confidence": None, "max_raw_score": 0.8}, "medium", "review"),
                 ({"confidence": None, "max_raw_score": 0.05}, "low", "quarantine"),
                 ({"contradiction": True}, "medium", "review"), ({"n_teachers": 1}, "medium", "review"),
                 ({"temporal_instability": 1.0}, "medium", "review")]
        for change, category, action in cases:
            out = route({**self.sig, **change}, top_label="cup", item_role="train", certificate={"cert_id": "c"},
                        cfg=self.cfg)
            self.assertEqual((out["category"], out["action"]), (category, action), change)
        unknown = route(self.sig, top_label=None, item_role="train", certificate=None, cfg=self.cfg)
        self.assertEqual((unknown["category"], unknown["action"]), ("unknown", "discovery"))


class PipelineTests(unittest.TestCase):
    # Relaxed, TEST-ONLY thresholds so a small synthetic world can exercise every branch.
    OVERRIDE = {"split": {"fractions": {"sealed": 0.1, "validation": 0.1, "calibration": 0.4}},
                "calibration": {"min_samples_per_class": 15, "min_samples_pooled": 15},
                "reliability": {"min_samples": 30, "min_sessions": 5, "target_precision": 0.6}}

    def setUp(self) -> None:
        self.env = Env(sessions=40, frames=3, override=self.OVERRIDE)
        self.env.run_teachers()

    def tearDown(self) -> None:
        self.env.close()

    def test_every_region_gets_one_logged_decision_and_nothing_is_pseudo_labelled_by_default(self) -> None:
        result = analyse_items(self.env.store, self.env.cfg, self.env.ids("train", "calibration"))
        store = self.env.store
        self.assertGreater(result["hypotheses"], 0)
        self.assertEqual(store.scalar("SELECT COUNT(*) FROM decisions"), store.scalar("SELECT COUNT(*) FROM hypotheses"))
        self.assertEqual(store.scalar("SELECT COUNT(*) FROM labels WHERE authority = 'pseudo'"), 0)
        self.assertNotIn("pseudo_label", result["actions"])
        self.assertGreater(result["actions"].get("discovery", 0), 0)  # novel objects become discoveries
        row = store.one("SELECT * FROM decisions LIMIT 1")
        self.assertEqual(len(row["config_sha256"]), 64)
        self.assertIn("signals", row["inputs"])
        pending = store.scalar("SELECT COUNT(*) FROM review_tasks WHERE state = 'pending'")
        self.assertEqual(pending, result["actions"].get("review", 0) + result["actions"].get("discovery", 0))

    def test_reanalysis_supersedes_pending_tasks_not_history(self) -> None:
        ids = self.env.ids("train")[:3]
        analyse_items(self.env.store, self.env.cfg, ids)
        first = self.env.store.scalar("SELECT COUNT(*) FROM decisions")
        analyse_items(self.env.store, self.env.cfg, ids)
        self.assertEqual(self.env.store.scalar("SELECT COUNT(*) FROM decisions"), 2 * first)
        self.assertGreater(self.env.store.scalar("SELECT COUNT(*) FROM review_tasks WHERE state = 'superseded'"), 0)

    def test_calibration_uses_only_human_labels_on_calibration_items(self) -> None:
        self.env.annotate(self.env.ids("calibration"))
        self.env.annotate(self.env.ids("train")[:5], authority="human_verified")  # must be ignored
        examples = cal.calibration_examples(self.env.store)
        roles = {i["item_id"]: i["role"] for i in self.env.items}
        self.assertTrue(examples)
        self.assertTrue(all(roles[e["item_id"]] == "calibration" for e in examples))
        fitted = cal.fit_calibrations(self.env.store, self.env.cfg)
        self.assertTrue(fitted)
        self.assertTrue(all(row["n"] >= 15 for row in fitted))
        self.assertIsNotNone(fitted[0]["metrics"]["ece_cv"])

    def test_certificate_lifecycle_controls_pseudo_labels(self) -> None:
        self.env.close()
        self.env = Env(sessions=110, frames=6, override=self.OVERRIDE)
        self.env.run_teachers()
        env, store, cfg = self.env, self.env.store, self.env.cfg
        env.annotate(env.ids("calibration"))
        cal.fit_calibrations(store, cfg)
        analyse_items(store, cfg, env.ids("calibration"))
        teachers = {t.spec.teacher_id: t.spec.version for t in env.teachers}
        proposed = rel.propose_certificates(store, cfg, teachers)
        self.assertTrue(proposed, "the relaxed synthetic configuration should certify at least one scope")
        analyse_items(store, cfg, env.ids("train"))
        self.assertEqual(store.scalar("SELECT COUNT(*) FROM labels WHERE authority = 'pseudo'"), 0)  # proposed only
        cert = proposed[0]
        with self.assertRaises(GovernanceError):
            rel.approve(store, cert["cert_id"], "no-such-approval")
        approval = env.approve("enable_auto_pseudolabel", cert["cert_id"])
        rel.approve(store, cert["cert_id"], approval)
        analyse_items(store, cfg, env.ids("train"))
        pseudo = store.all("SELECT * FROM labels WHERE authority = 'pseudo'")
        self.assertTrue(pseudo)
        roles = {i["item_id"]: i["role"] for i in env.items}
        self.assertTrue(all(roles[p["item_id"]] == "train" for p in pseudo))
        self.assertTrue(all(p["label"] == cert["scope"]["label"] for p in pseudo))
        self.assertTrue(all(p["producer"]["kind"] == "model" and p["decision_id"] for p in pseudo))
        # a changed teacher set revokes the certificate: no further pseudo-labels
        revoked = rel.revoke_stale(store, {**teachers, "syn-coco-a": "2"})
        self.assertIn(cert["cert_id"], revoked)
        self.assertEqual(rel.state(store, cert["cert_id"]), "revoked")

    def test_pseudo_labels_never_override_human_labels(self) -> None:
        env = self.env
        item = env.ids("train")[0]
        env.annotate([item], authority="human_verified")
        resolved = resolve(env.store, [item])[item]
        self.assertTrue(all(o["authority"] == "human_verified" for o in resolved["objects"]))


if __name__ == "__main__":
    unittest.main()
