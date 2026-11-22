"""SS-LEARNING-001 Stage 10: end-to-end cycle, interruption and recovery, CLI (synthetic only)."""

from __future__ import annotations

import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

import numpy as np

from second_sight_learning.__main__ import main
from second_sight_learning.demo import run_demo
from second_sight_learning.orchestrator.jobs import Context
from second_sight_learning.orchestrator.service import Orchestrator
from second_sight_learning.store import Store

from tests.test_learning_support import Env


class EndToEndTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = tempfile.TemporaryDirectory()
        cls.home = Path(cls.tmp.name)
        cls.summary = run_demo(cls.home, sessions=40, frames=3, cycles=5, log=lambda *a: None)

    @classmethod
    def tearDownClass(cls) -> None:
        cls.tmp.cleanup()

    def test_full_cycle_produces_an_approved_model_through_gates(self) -> None:
        self.assertIsNotNone(self.summary["approved"])
        states = {m["state"] for m in self.summary["models"]}
        self.assertIn("approved", states)
        store = Store(self.home / "engine.sqlite")
        try:
            self.assertGreater(store.scalar("SELECT COUNT(*) FROM review_imports"), 0)
            self.assertGreater(store.scalar("SELECT COUNT(*) FROM labels WHERE authority = 'human_blind'"), 0)
            self.assertGreater(store.scalar("SELECT COUNT(*) FROM evaluations"), 0)
            approved = store.one("SELECT * FROM model_events WHERE state = 'approved' LIMIT 1")
            self.assertIsNotNone(approved["approval_id"])  # every approval traceable to a human record
            self.assertEqual(store.scalar("SELECT COUNT(*) FROM labels l JOIN items i ON i.item_id = l.item_id "
                                          "WHERE i.role IN ('validation','sealed') AND l.authority <> 'human_blind'"), 0)
        finally:
            store.close()

    def test_contaminated_candidate_is_rejected(self) -> None:
        c = self.summary["contaminated"]
        self.assertEqual(c["verdict"], "rejected", c)
        quality = {"overall_recall", "overall_precision", "f1_gain", "ece", "small_recall", "fp_per_image"}
        self.assertTrue(quality & set(c["failed"]), c)  # rejected for quality, not for timing noise

    def test_dashboard_separates_evaluation_from_activity(self) -> None:
        text = Path(self.summary["dashboard"]).read_text()
        self.assertIn("Independent evaluation", text)
        self.assertIn("Activity is not accuracy", text)
        self.assertLess(text.index("Independent evaluation"), text.index("Pipeline activity"))
        self.assertNotIn("<script", text)


class InterruptionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.env = Env(sessions=10, frames=2, override={"orchestrator": {"backoff_s": [1, 1, 1]}})

    def tearDown(self) -> None:
        self.env.close()

    def test_teacher_crash_mid_run_leaves_no_partial_run_and_retries(self) -> None:
        teacher = self.env.teachers[0]
        original, calls = teacher.predict, {"n": 0}

        def flaky(image):
            calls["n"] += 1
            if calls["n"] == 5:
                raise OSError("disk unplugged mid-run")
            return original(image)

        teacher.predict = flaky
        ctx = Context(self.env.store, self.env.cfg, self.env.root, teachers={teacher.spec.teacher_id: teacher})
        orch = Orchestrator(ctx, memory_probe=lambda: 90.0)
        orch.tick()
        store = self.env.store
        failed = store.scalar("SELECT COUNT(*) FROM job_events WHERE state = 'queued' AND detail LIKE '%disk unplugged%'")
        self.assertEqual(failed, 1)
        for run in store.all("SELECT * FROM teacher_runs"):  # no half-written run anywhere
            n = store.scalar("SELECT COUNT(*) FROM proposals WHERE run_id = ?", (run["run_id"],))
            self.assertEqual(n, run["details"]["proposals"])
            self.assertEqual(store.scalar("SELECT COUNT(*) FROM run_items WHERE run_id = ?", (run["run_id"],)),
                             run["details"]["items"])
        store.clock.advance(5)
        orch.tick()
        self.assertEqual(store.scalar("SELECT COUNT(*) FROM jobs WHERE kind = 'teacher_inference' AND state <> 'succeeded'"), 0)

    def test_worker_death_recovered_by_next_worker(self) -> None:
        ctx = Context(self.env.store, self.env.cfg, self.env.root,
                      teachers={t.spec.teacher_id: t for t in self.env.teachers})
        dead = Orchestrator(ctx, worker_id="worker-dead", memory_probe=lambda: 90.0)
        dead.enqueue("analyse", {"item_ids": self.env.ids("train")[:2]}, "orphan")
        dead._claim()  # dies holding the lease
        self.env.store.clock.advance(self.env.cfg["orchestrator"]["lease_s"] + 2)
        alive = Orchestrator(ctx, worker_id="worker-2", memory_probe=lambda: 90.0)
        result = alive.tick()
        self.assertIn(alive.store.one("SELECT job_id FROM jobs WHERE idempotency_key = 'orphan'")["job_id"],
                      result["recovered"])
        self.env.store.clock.advance(self.env.cfg["orchestrator"]["backoff_s"][0] + 1)
        alive.tick()
        self.assertEqual(self.env.store.one("SELECT state FROM jobs WHERE idempotency_key = 'orphan'")["state"],
                         "succeeded")


class CliTests(unittest.TestCase):
    def test_status_and_owner_actions_need_confirmation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = io.StringIO()
            with redirect_stdout(out):
                main(["--home", tmp, "status"])
            self.assertIn("activity", json.loads(out.getvalue()))
            with self.assertRaises(SystemExit):
                main(["--home", tmp, "register", "SSR-PWNR42", "--roles", "owner", "--by", "SSR-PWNR42"])
            with redirect_stdout(io.StringIO()):
                main(["--home", tmp, "--confirm", "I APPROVE", "register", "SSR-PWNR42", "--roles", "owner",
                      "--by", "SSR-PWNR42"])

    def test_protected_data_refused_at_ingest(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "val2017"
            folder.mkdir()
            np.save(folder / "a.npy", np.zeros((16, 16)))
            with redirect_stdout(io.StringIO()):
                main(["--home", tmp, "source", "syn", "--kind", "synthetic", "--title", "t", "--licence", "g",
                      "--privacy", "none"])
            from second_sight_learning.util import ProtectedDataViolation
            with self.assertRaises(ProtectedDataViolation):
                main(["--home", tmp, "ingest", str(folder), "--source", "syn", "--session", "s1"])


if __name__ == "__main__":
    unittest.main()
