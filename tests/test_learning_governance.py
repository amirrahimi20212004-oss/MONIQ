"""SS-LEARNING-001 Stages 6-8: training, evaluation gates, registry, orchestrator (synthetic only)."""

from __future__ import annotations

import os
import re
import unittest
from pathlib import Path

from second_sight_lab.errors import SplitViolation

from second_sight_learning.dataset.snapshot import build_snapshot
from second_sight_learning.evaluation import evaluator, gates
from second_sight_learning.governance import approvals as ap
from second_sight_learning.governance import registry
from second_sight_learning.orchestrator.jobs import Context
from second_sight_learning.orchestrator.service import Orchestrator
from second_sight_learning.training.runs import run_training, training_manifest
from second_sight_learning.util import EngineError, GovernanceError

from tests.test_learning_support import Env

OWNER = "SSR-PWNR42"


def register_owner(store) -> None:
    ap.register_reviewer(store, reviewer_id=OWNER, roles=["owner"], registered_by=OWNER, confirmation="I APPROVE")


def approve(store, kind, subject) -> dict:
    return ap.record_approval(store, kind=kind, subject=subject, approver_id=OWNER,
                              reason="test approval with a reason", confirmation="I APPROVE")


def report(snapshot="snap-1", sessions=12, tp=8, fp=2, gt=10, cls=None, small=0.5, ece=0.1, latency=0.01, mem=1.0):
    units = {f"s{i:02d}": [tp, fp, gt] for i in range(sessions)}
    cls = cls or {}
    class_units = {lab: {f"s{i:02d}": [hit, total] for i in range(sessions)} for lab, (hit, total) in cls.items()}
    rec = sum(u[0] for u in units.values()) / sum(u[2] for u in units.values())
    prec = sum(u[0] for u in units.values()) / sum(u[0] + u[1] for u in units.values())
    return {"snapshot_id": snapshot, "units": units, "class_units": class_units, "retained_classes": [],
            "overall": {"recall": rec, "precision": prec, "f1": 2 * rec * prec / (rec + prec), "fp_per_image": fp / 3,
                        "ece": ece, "sessions": sessions},
            "recall_slices": {"small": {"recall": small}}, "resources": {"latency_median_s": latency,
                                                                         "python_heap_peak_mb": mem}}


class GateTests(unittest.TestCase):
    def setUp(self) -> None:
        from second_sight_learning.config import load_config
        self.cfg = load_config(override={"gates": {"critical_classes": ["person"], "bootstrap_resamples": 500}})

    def test_better_average_with_critical_class_regression_is_rejected(self) -> None:
        approved = report(tp=7, cls={"person": (5, 5)})
        candidate = report(tp=9, cls={"person": (3, 5)})  # higher overall recall, worse on people
        decision = gates.compare(candidate, approved, self.cfg)
        self.assertEqual(decision["verdict"], "rejected")
        failed = {c["check"] for c in decision["checks"] if not c["passed"]}
        self.assertIn("critical_recall:person", failed)
        self.assertNotIn("overall_recall", failed)

    def test_non_inferior_candidate_awaits_human_approval(self) -> None:
        decision = gates.compare(report(tp=9, cls={"person": (5, 5)}), report(tp=8, cls={"person": (5, 5)}), self.cfg)
        self.assertEqual(decision["verdict"], "awaiting_approval", decision["checks"])

    def test_thin_evidence_and_different_data_are_rejected(self) -> None:
        self.assertEqual(gates.compare(report(sessions=4, tp=9), report(sessions=4), self.cfg)["verdict"], "rejected")
        self.assertEqual(gates.compare(report(tp=9, snapshot="a"), report(snapshot="b"), self.cfg)["verdict"], "rejected")
        self.assertEqual(gates.compare(report(tp=9, latency=0.05), report(tp=8, latency=0.01),
                                       self.cfg)["verdict"], "rejected")


class TrainingAndRegistryTests(unittest.TestCase):
    def setUp(self) -> None:
        # TEST-ONLY gate settings: timing on a shared test machine is noise, so latency/memory limits are generous.
        self.env = Env(sessions=40, frames=2, override={"gates": {"min_eval_units": 3, "bootstrap_resamples": 300,
                                                                  "latency_ratio_max": 100.0, "memory_ratio_max": 100.0}})
        self.env.annotate(self.env.ids("train"))
        self.env.annotate(self.env.ids("validation"))
        self.store, self.cfg, self.home = self.env.store, self.env.cfg, self.env.root
        self.snap = build_snapshot(self.store, self.cfg, self.home, "training", lineage="L1")
        self.val = build_snapshot(self.store, self.cfg, self.home, "validation")
        register_owner(self.store)

    def tearDown(self) -> None:
        self.env.close()

    def train(self, mode="full", parent=None):
        return run_training(self.store, self.cfg, self.home, training_manifest(
            snapshot_id=self.snap["snapshot_id"], backend="reference", mode=mode, seed=1, lineage="L1",
            parent_model_id=parent))

    def test_training_is_reproducible_and_isolated(self) -> None:
        a, b = self.train(), self.train()
        self.assertEqual(a["sha256"], b["sha256"])
        self.assertNotEqual(a["run_dir"], b["run_dir"])
        self.assertEqual(registry.state(self.store, a["model_id"]), "candidate")
        from second_sight_lab.manifest import verify_run
        self.assertTrue(verify_run(Path(a["run_dir"]))["verified_files"] >= 2)

    def test_failed_training_registers_nothing(self) -> None:
        with self.assertRaises(EngineError):
            run_training(self.store, self.cfg, self.home, training_manifest(
                snapshot_id=self.snap["snapshot_id"], backend="reference", mode="incremental", seed=1, lineage="L1",
                parent_model_id="model-missing"))
        self.assertEqual(self.store.scalar("SELECT COUNT(*) FROM models"), 0)
        with self.assertRaises(EngineError):
            training_manifest(snapshot_id="x", backend="reference", mode="incremental", seed=1, lineage="L1")

    def test_training_on_evaluation_data_is_refused(self) -> None:
        with self.assertRaises(GovernanceError):
            run_training(self.store, self.cfg, self.home, training_manifest(
                snapshot_id=self.val["snapshot_id"], backend="reference", mode="full", seed=1, lineage="L1"))
        model = self.train()
        with self.assertRaises(GovernanceError):
            evaluator.evaluate(self.store, self.cfg, self.home, model["model_id"], self.snap["snapshot_id"])

    def test_gated_promotion_needs_human_approval_and_rollback_restores(self) -> None:
        first = self.train()
        verdict = registry.evaluate_candidate(self.store, self.cfg, self.home, first["model_id"], self.val["snapshot_id"])
        self.assertEqual(verdict["verdict"], "awaiting_approval", verdict["checks"])
        self.assertGreater(verdict["candidate"]["overall"]["recall"], 0.0)
        with self.assertRaises(GovernanceError):
            registry.promote(self.store, first["model_id"])
        approve(self.store, "promote_model", first["model_id"])
        os.environ[ap.ORCHESTRATOR_ENV] = "1"
        try:
            with self.assertRaises(GovernanceError):
                registry.promote(self.store, first["model_id"])
        finally:
            del os.environ[ap.ORCHESTRATOR_ENV]
        registry.promote(self.store, first["model_id"])
        self.assertEqual(registry.approved_model(self.store), first["model_id"])
        second = self.train()  # an identical retrain: non-inferior by construction
        result = registry.evaluate_candidate(self.store, self.cfg, self.home, second["model_id"], self.val["snapshot_id"])
        self.assertIsNotNone(result["baseline"])
        self.assertEqual(result["verdict"], "awaiting_approval", result["checks"])
        approve(self.store, "promote_model", second["model_id"])
        registry.promote(self.store, second["model_id"])
        self.assertEqual(registry.state(self.store, first["model_id"]), "retired")
        with self.assertRaises(GovernanceError):
            registry.rollback(self.store)  # needs its own approval
        approve(self.store, "rollback_model", second["model_id"])
        registry.rollback(self.store)
        self.assertEqual(registry.approved_model(self.store), first["model_id"])
        self.assertEqual(registry.state(self.store, second["model_id"]), "rolled_back")

    def test_incremental_candidate_is_gated_against_the_approved_model(self) -> None:
        first = self.train()
        registry.evaluate_candidate(self.store, self.cfg, self.home, first["model_id"], self.val["snapshot_id"])
        approve(self.store, "promote_model", first["model_id"])
        registry.promote(self.store, first["model_id"])
        inc = self.train(mode="incremental", parent=first["model_id"])
        result = registry.evaluate_candidate(self.store, self.cfg, self.home, inc["model_id"], self.val["snapshot_id"])
        self.assertEqual(result["baseline_id"], first["model_id"])
        self.assertIn(result["verdict"], ("awaiting_approval", "rejected"))
        self.assertTrue(result["candidate"]["retained_classes"])

    def test_sealed_access_needs_approval_and_happens_once_per_decision(self) -> None:
        with self.assertRaises(GovernanceError):
            registry.open_sealed(self.store, self.home, "decision-1", "final confirmation")
        approve(self.store, "sealed_access", "decision-1")
        entry = registry.open_sealed(self.store, self.home, "decision-1", "final confirmation")
        self.assertEqual(entry["purpose"], "holdout_final")
        with self.assertRaises(SplitViolation):
            registry.open_sealed(self.store, self.home, "decision-1", "second look")


class OrchestratorTests(unittest.TestCase):
    def setUp(self) -> None:
        self.env = Env(sessions=12, frames=2, override={"orchestrator": {"backoff_s": [1, 1, 1]}})
        self.ctx = Context(self.env.store, self.env.cfg, self.env.root,
                           teachers={t.spec.teacher_id: t for t in self.env.teachers})
        self.orch = Orchestrator(self.ctx, memory_probe=lambda: 80.0)

    def tearDown(self) -> None:
        self.env.close()

    def test_tick_runs_inference_and_analysis_and_logs_triggers(self) -> None:
        result = self.orch.tick()
        kinds = [k for k, _ in result["ran"]]
        self.assertIn("teacher_inference", kinds)
        self.assertIn("analyse", kinds)
        self.assertTrue(all(o == "succeeded" for _, o in result["ran"]), result)
        self.assertGreater(self.env.store.scalar("SELECT COUNT(*) FROM trigger_log"), 0)
        second = [k for k, _ in self.orch.tick()["ran"]]
        self.assertEqual(second.count("export_review"), 1)  # one assisted batch for the human, never two
        self.assertLessEqual(set(second), {"export_review", "export_exhaustive"})
        self.assertEqual(self.orch.tick()["ran"], [])  # batch awaiting the human: no duplicate work

    def test_pause_resume_and_resource_hold(self) -> None:
        self.orch.pause()
        self.assertEqual(self.orch.tick()["status"], "paused")
        self.orch.resume()
        held = Orchestrator(self.ctx, memory_probe=lambda: 5.0).tick()
        self.assertEqual(held["status"], "resource_hold")
        self.assertEqual(self.env.store.scalar("SELECT COUNT(*) FROM jobs WHERE state = 'running'"), 0)

    def test_crash_recovery_by_lease_expiry(self) -> None:
        job = self.orch.enqueue("analyse", {"item_ids": []}, "crash-test")
        claimed = self.orch._claim()  # the worker "dies" while running it
        self.assertEqual(claimed["job_id"], job["job_id"])
        self.env.store.clock.advance(self.env.cfg["orchestrator"]["lease_s"] + 1)
        self.assertEqual(self.orch.recover(), [job["job_id"]])
        self.assertEqual(self.env.store.one("SELECT state FROM jobs WHERE job_id = ?", (job["job_id"],))["state"], "queued")

    def test_bounded_retries_and_circuit_breaker(self) -> None:
        calls = []

        def broken(ctx, payload):
            calls.append(1)
            raise RuntimeError("boom")

        orch = Orchestrator(self.ctx, handlers={"broken": broken}, memory_probe=lambda: 80.0)
        orch.enqueue("broken", {}, "b1", max_attempts=2)
        for _ in range(5):
            job = orch._claim()
            if job:
                orch.run_job(job)
            self.env.store.clock.advance(5)
        self.assertEqual(len(calls), 2)  # never more than max_attempts
        self.assertEqual(self.env.store.one("SELECT state FROM jobs WHERE idempotency_key = 'b1'")["state"], "failed")
        orch.enqueue("broken", {}, "b2", max_attempts=1)
        orch.run_job(orch._claim())
        self.assertEqual(self.env.store.control_get("blocked:broken"), "1")  # 3 consecutive failures
        orch.enqueue("broken", {}, "b3")
        self.assertIsNone(orch._claim())  # blocked until a human resumes
        orch.resume("broken")
        self.assertIsNotNone(orch._claim())

    def test_cancel_queued_job(self) -> None:
        job = self.orch.enqueue("analyse", {"item_ids": []}, "cancel-me")
        self.orch.cancel(job["job_id"])
        self.assertEqual(self.env.store.one("SELECT state FROM jobs WHERE job_id = ?", (job["job_id"],))["state"],
                         "cancelled")
        self.assertIsNone(self.orch._claim())

    def test_orchestrator_cannot_approve_and_does_not_reference_approval_paths(self) -> None:
        captured = {}

        def try_approve(ctx, payload):
            try:
                ap.record_approval(ctx.store, kind="promote_model", subject="m", approver_id=OWNER,
                                   reason="sneaky autonomous approval", confirmation="I APPROVE")
            except GovernanceError as error:
                captured["error"] = str(error)
            return {}, []

        orch = Orchestrator(self.ctx, handlers={"try": try_approve}, memory_probe=lambda: 80.0)
        orch.enqueue("try", {}, "t1")
        orch.tick()
        self.assertIn("orchestrator", captured["error"])
        source = "".join(p.read_text() for p in (Path(__file__).resolve().parent.parent / "second_sight_learning"
                                                 / "orchestrator").glob("*.py"))
        for forbidden in ("record_approval", "register_reviewer", "registry.promote", "registry.rollback",
                          "open_sealed", "reliability.approve"):
            self.assertIsNone(re.search(re.escape(forbidden) + r"\(", source), forbidden)


if __name__ == "__main__":
    unittest.main()
