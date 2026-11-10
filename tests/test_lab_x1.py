"""SS-PERCEPTION-001 X1: resource rule, supervisor, gate, claim categories and metrics.

No model, image or dataset is used: verifier outputs are constructed by hand,
memory samples are synthetic, and the supervised child is a trivial Python
process.
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

from second_sight_lab import resources_linux as rl
from second_sight_lab import ss005_e3 as e3
from second_sight_lab import x1
from second_sight_lab.errors import ScoringError
from second_sight_lab.schema import Frame, GroundTruth, Prediction


def fake_sample(free=60, oom_kill=0, full=0.0, child=0.0):
    return {"platform": "linux", "swap_used_mb": 0.0, "free_percent": free, "ollama_rss_mb": 0.0,
            "lab_peak_rss_mb": child, "time": 0.0,
            "cgroup": {"version": 2, "events": {"oom_kill": oom_kill, "max": 0}},
            "psi": {"full": {"avg10": full}}}


READY = lambda: {"ready": True, "problems": []}  # noqa: E731


class RuleTests(unittest.TestCase):
    def test_x1_rule_is_the_linux_rule_with_a_20_percent_floor(self):
        self.assertEqual(20, x1.X1_RULE["min_free_percent"])
        for key, value in rl.LINUX_RULE.items():
            if key != "min_free_percent":
                self.assertEqual(value, x1.X1_RULE[key])
        self.assertEqual(10, rl.LINUX_RULE["min_free_percent"])  # the E3 proposal is unchanged

    def test_e3_gate_is_untouched(self):
        self.assertFalse(e3.LINUX_AMENDMENT_APPROVED)

    def test_free_below_20_percent_aborts_after_three_samples(self):
        m = rl.LinuxResourceMonitor(fake_sample(), x1.X1_RULE)
        self.assertIsNone(m.check(fake_sample(free=19)))
        self.assertIsNone(m.check(fake_sample(free=19)))
        self.assertIn("free 19%", m.check(fake_sample(free=19)))

    def test_20_percent_is_not_a_strike_and_strikes_reset(self):
        m = rl.LinuxResourceMonitor(fake_sample(), x1.X1_RULE)
        for free in (20, 19, 19, 25, 19, 19, 20):
            self.assertIsNone(m.check(fake_sample(free=free)))

    def test_oom_kill_aborts_immediately(self):
        m = rl.LinuxResourceMonitor(fake_sample(), x1.X1_RULE)
        self.assertIn("OOM", m.check(fake_sample(oom_kill=1)))

    def test_monitoring_refusals(self):
        with self.assertRaises(ScoringError):
            x1.require_x1_monitoring(platform="darwin", check=READY)
        with self.assertRaises(ScoringError):
            x1.require_x1_monitoring(platform="linux", check=lambda: {"ready": False, "problems": ["no cgroup"]})
        with self.assertRaises(ScoringError):
            x1.require_x1_monitoring(platform="linux", approved=False, check=READY)
        self.assertTrue(x1.require_x1_monitoring(platform="linux", approved=True, check=READY)["ready"])


@unittest.skipUnless(sys.platform.startswith("linux"), "the supervisor runs on Linux only")
class SupervisorTests(unittest.TestCase):
    def run_child(self, code, samples):
        it = iter(samples)
        with tempfile.TemporaryDirectory() as tmp:
            path, summary = x1.supervise([sys.executable, "-c", code], label="test", results_dir=Path(tmp),
                                         sample=lambda pid: next(it, fake_sample()), interval=0.05,
                                         ready=READY, echo=False)
            saved = json.loads((path / "supervisor.json").read_text())
        return summary, saved

    def test_clean_child_is_recorded(self):
        code = "import os; print('env', os.environ['SS_X1_SUPERVISOR_RUN'] != ''); print('Run complete: /x/y')"
        summary, saved = self.run_child(code, [fake_sample()] * 100)
        self.assertEqual(0, summary["exit_code"])
        self.assertFalse(summary["aborted"])
        self.assertEqual("/x/y", summary["child_run"])
        self.assertIn("env True", saved["output_tail"])

    def test_memory_abort_terminates_the_child(self):
        summary, _ = self.run_child("import time; time.sleep(30)", [fake_sample()] + [fake_sample(free=5)] * 100)
        self.assertTrue(summary["aborted"])
        self.assertIn("free 5%", summary["abort_reason"])
        self.assertNotEqual(0, summary["exit_code"])
        self.assertLess(summary["duration_s"], 15)

    def test_verify_refuses_without_supervisor(self):
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop(x1.SUPERVISOR_ENV, None)
            with self.assertRaises(ScoringError):
                x1.require_supervised()


class GateTests(unittest.TestCase):
    def test_tolerance_boundary(self):
        self.assertTrue(x1.gate_decision(38.98)["pass"])
        self.assertTrue(x1.gate_decision(38.38)["pass"])
        self.assertFalse(x1.gate_decision(38.99)["pass"])
        self.assertFalse(x1.gate_decision(38.37)["pass"])

    def test_household_comparison_detects_identical_counts(self):
        table = {}
        for label, (gt, fp, missed) in x1.MAC_PHASE1["household"].items():
            tp = gt - missed
            table[label] = {"gt_instances": gt, "at_0.55": {"tp": tp, "fp": fp, "precision": tp / (tp + fp),
                                                            "recall": tp / gt,
                                                            "ci95": {"precision": None, "recall": None}}}
        table["cup"]["at_0.55"]["fp"] += 1
        out = x1.household_comparison(table)
        self.assertTrue(out["person"]["identical_counts"])
        self.assertFalse(out["cup"]["identical_counts"])
        self.assertAlmostEqual(5049 / 5252, out["person"]["precision"]["mac"])


class ClaimTests(unittest.TestCase):
    def frame(self):
        gts = (GroundTruth("cup", (0, 0, 100, 100)), GroundTruth("bowl", (200, 0, 300, 100)),
               GroundTruth("person", (400, 0, 500, 100), ignore=True))
        preds = (Prediction("cup", (0, 0, 100, 100), 0.9),        # TP
                 Prediction("cup", (2, 2, 100, 100), 0.8),        # duplicate of the matched cup
                 Prediction("cup", (200, 0, 300, 100), 0.7),      # confusion: really a bowl
                 Prediction("cup", (0, 0, 100, 300), 0.6),        # localisation (same-class IoU 1/3)
                 Prediction("chair", (600, 600, 700, 700), 0.95), # background
                 Prediction("person", (410, 10, 490, 90), 0.9))   # inside a crowd region
        return Frame("1", gts, preds)

    def test_categories_follow_the_phase1_rules(self):
        cats = [(c["category"], c["true_label"]) for c in x1.classify_claims(self.frame())]
        self.assertEqual([("tp", "cup"), ("duplicate", None), ("confusion", "bowl"), ("localisation", None),
                          ("background", None), ("ignored", None)], cats)

    def test_decision_rule(self):
        self.assertEqual("SUPPORTED", x1.decision(1))
        self.assertEqual("UNCERTAIN", x1.decision(2))
        self.assertEqual("UNCERTAIN", x1.decision(3))
        self.assertEqual("REJECTED", x1.decision(4))

    def test_verdict_rank_and_probability(self):
        labels = ["cup", "bowl", "tie", "remote", "toilet"]
        v = x1.verdict(np.array([0.1, 0.5, 0.2, 0.15, 0.05]), labels, "cup")
        self.assertEqual((4, "REJECTED"), (v["rank"], v["decision"]))
        self.assertAlmostEqual(0.1, v["p_claim"])
        self.assertEqual("bowl", v["top5"][0][0])

    def test_crop_rule(self):
        image = np.zeros((1000, 2000, 3), dtype=np.uint8)
        self.assertEqual((64, 64, 3), x1.crop_rgb(image, (100, 100, 110, 110)).shape)
        big = x1.crop_rgb(image, (0, 0, 2000, 1000))
        self.assertEqual(768, max(big.shape[:2]))


class MetricTests(unittest.TestCase):
    def test_auroc(self):
        self.assertEqual(1.0, x1.auroc([0.9, 0.8], [0.1, 0.2]))
        self.assertEqual(0.0, x1.auroc([0.1], [0.9]))
        self.assertEqual(0.5, x1.auroc([0.5], [0.5]))
        self.assertIsNone(x1.auroc([], [0.5]))

    def claims(self, n_tp=60, n_conf=40, conf_rejected=20, tp_rejected=3):
        out = []
        for i in range(n_tp):
            out.append({"image_id": i, "label": "cup", "score": 0.6 + 0.3 * (i % 2), "category": "tp",
                        "true_label": "cup", "decision": "REJECTED" if i < tp_rejected else "SUPPORTED",
                        "p_claim": 0.9, "top5": [["cup", 0.9]]})
        for i in range(n_conf):
            out.append({"image_id": 1000 + i, "label": "cup", "score": 0.6 + 0.3 * (i % 2), "category": "confusion",
                        "true_label": "bowl", "decision": "REJECTED" if i < conf_rejected else "SUPPORTED",
                        "p_claim": 0.1, "top5": [["bowl" if i < 10 else "cup", 0.5]]})
        out.append({"image_id": 5000, "label": "tie", "score": 0.9, "category": "background", "true_label": None,
                    "decision": "REJECTED", "p_claim": 0.0, "top5": [["bed", 0.9]]})  # not a primary class
        return out

    def test_gates_from_hand_counts(self):
        m = x1.evaluate_claims(self.claims())
        g = m["gates"]
        self.assertEqual((20, 40), (g["V1"]["rejected_among_confusion"]["k"], g["V1"]["rejected_among_confusion"]["n"]))
        self.assertTrue(g["V1"]["pass"])  # 50%, Wilson lower 35%
        self.assertTrue(g["V2"]["pass"])  # 3/60 = 5%
        self.assertEqual(1.0, g["V3"]["auroc_verifier"])
        self.assertEqual(0.5, g["V3"]["auroc_detector"])
        self.assertTrue(g["V3"]["pass"])
        self.assertIsNone(g["V4"]["pass"])
        self.assertEqual(101, m["claims"]["all"])
        self.assertEqual(100, m["claims"]["primary"])
        self.assertEqual(10, m["verifier_top1_is_true_label_among_confusion"]["k"])
        self.assertEqual(40, m["s1_like_pairs"]["cup (true: bowl)"]["n"])

    def test_gates_fail_when_rejection_is_low_or_indiscriminate(self):
        g = x1.evaluate_claims(self.claims(conf_rejected=12, tp_rejected=12))["gates"]
        self.assertFalse(g["V1"]["pass"])  # 30%
        self.assertFalse(g["V2"]["pass"])  # 20%

    def test_render_runs(self):
        self.assertIn("## Gates", x1.render(x1.evaluate_claims(self.claims())))


if __name__ == "__main__":
    unittest.main()
