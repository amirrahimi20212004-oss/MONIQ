"""Manifests, splits/access log, provenance register, statistics, runner."""

from __future__ import annotations

import json
import os
import stat
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from second_sight_lab import fixtures, manifest as mf, runner
from second_sight_lab.errors import ManifestError, ScoringError, SplitViolation
from second_sight_lab.registry import load_register, require_registered, review_flags
from second_sight_lab.splits import AccessLog, assign, load_split, make_split
from second_sight_lab.stats import paired_bootstrap

PROJECT = Path(__file__).resolve().parent.parent
EXAMPLE = PROJECT / "experiments" / "phase0_example.yaml"


class ManifestTests(unittest.TestCase):
    def test_write_once_read_only_and_verified(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            run = mf.RunDirectory("t", {"a": 1}, Path(tmp))
            run.write_json("metrics.json", {"x": 1})
            with self.assertRaises(FileExistsError):
                run.write_text("metrics.json", "again")
            run.finalise({"authoritative": True})
            self.assertEqual(1, mf.verify_run(run.path)["verified_files"])
            # Check the mode bits, not os.access: root may write a read-only file.
            mode = (run.path / "metrics.json").stat().st_mode
            self.assertEqual(0, mode & (stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH))
            with self.assertRaises(ManifestError):
                run.write_text("late.txt", "no")

    def test_verify_detects_alteration_missing_and_extra_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            run = mf.RunDirectory("t", {}, Path(tmp))
            run.write_text("a.txt", "one")
            run.finalise({"authoritative": True})
            os.chmod(run.path / "a.txt", 0o644)
            (run.path / "a.txt").write_text("two")
            with self.assertRaisesRegex(ManifestError, "altered"):
                mf.verify_run(run.path)
            (run.path / "a.txt").unlink()
            (run.path / "b.txt").write_text("x")
            with self.assertRaisesRegex(ManifestError, "missing a.txt.*unlisted"):
                mf.verify_run(run.path)

    def test_dirty_tree_is_not_authoritative(self) -> None:
        with mock.patch.object(mf, "git_state", return_value={"commit": "abc", "dirty": True, "dirty_paths": ["x"]}):
            m = mf.build_manifest(experiment="e", config={}, datasets=[], seeds=[1], started="s", finished="f")
        self.assertFalse(m["authoritative"])
        for key in ("git", "config_sha256", "datasets", "model", "tracker", "thresholds",
                    "preprocessing", "seeds", "split_access", "environment", "started_utc"):
            self.assertIn(key, m)


class SplitTests(unittest.TestCase):
    def test_assignment_is_deterministic_and_salted(self) -> None:
        self.assertEqual(assign("u1", "s", 0.3), assign("u1", "s", 0.3))
        units = [f"u{i}" for i in range(400)]
        share = sum(assign(u, "s", 0.3) == "holdout" for u in units) / 400
        self.assertTrue(0.2 < share < 0.4)
        self.assertNotEqual([assign(u, "s", 0.3) for u in units], [assign(u, "t", 0.3) for u in units])

    def test_committed_split_has_no_overlap(self) -> None:
        split = load_split("syn_mem_v1")
        self.assertFalse(set(split["development"]) & set(split["holdout"]))
        self.assertEqual(20, len(split["development"]) + len(split["holdout"]))
        rebuilt = make_split("syn_mem_v1", [f"seed-{i}" for i in range(20)], "ss003-syn-mem-v1", 0.3,
                             split["unit_type"])
        self.assertEqual(split, rebuilt)

    def test_holdout_guards(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            log = AccessLog(Path(tmp) / "access.jsonl")
            with self.assertRaises(SplitViolation):
                log.request(dataset="d", split="holdout", purpose="tuning", run_id="r")
            with self.assertRaises(SplitViolation):
                log.request(dataset="d", split="holdout", purpose="holdout_final", run_id="r")
            log.request(dataset="d", split="development", purpose="tuning", run_id="r1")
            log.request(dataset="d", split="holdout", purpose="holdout_final", run_id="r2",
                        decision_id="C1", reason="final C1 decision")
            with self.assertRaises(SplitViolation):
                log.request(dataset="d", split="holdout", purpose="holdout_final", run_id="r3",
                            decision_id="C1", reason="again")
            with self.assertRaises(SplitViolation):
                log.request(dataset="d", split="development", purpose="holdout_final", run_id="r4")
            self.assertEqual(2, len(log.entries()))


class RegisterTests(unittest.TestCase):
    def test_register_is_valid_and_flags_restrictions(self) -> None:
        entries = load_register()
        self.assertIn("mot17_train", entries)
        self.assertTrue(entries["mot17_train"]["flags"]["noncommercial"])
        self.assertTrue(entries["mot17_train"]["flags"]["sharealike"])
        self.assertIn("noncommercial", review_flags()["mot17_train"])
        self.assertIn("privacy_sensitive", review_flags()["second_sight_recordings"])

    def test_unregistered_or_not_downloaded_datasets_refused(self) -> None:
        with self.assertRaises(ScoringError):
            require_registered("imagenet")
        with self.assertRaises(ScoringError):
            require_registered("open_images_v7_validation")
        self.assertEqual("generated", require_registered("syn_mem_v1")["status"])

    def test_malformed_entry_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "r.yaml"
            path.write_text("datasets:\n  x: {title: t, source: s, annotations_licence: a, content_licence: c,"
                            " status: generated, notes: n, flags: {noncommercial: false}}\n")
            with self.assertRaisesRegex(ScoringError, "missing flags"):
                load_register(path)


class StatsTests(unittest.TestCase):
    def test_identical_inputs_give_zero_difference(self) -> None:
        a = {f"s{i}": (i % 3, 10) for i in range(12)}
        r = paired_bootstrap(a, dict(a), seed=1, resamples=500)
        self.assertEqual((0.0, [0.0, 0.0]), (r["observed_difference"], r["ci"]))
        self.assertFalse(r["excludes_zero"])

    def test_clear_improvement_detected_and_deterministic(self) -> None:
        a = {f"s{i}": (2 + i % 2, 10) for i in range(15)}
        b = {u: (n + 3, d) for u, (n, d) in a.items()}
        r1 = paired_bootstrap(a, b, seed=3, resamples=1000)
        r2 = paired_bootstrap(a, b, seed=3, resamples=1000)
        self.assertEqual(r1, r2)
        self.assertTrue(r1["excludes_zero"])
        self.assertAlmostEqual(0.3, r1["observed_difference"])

    def test_ratio_uses_unit_totals_not_unit_averages(self) -> None:
        a = {"s1": (1, 1), "s2": (0, 9)}
        b = {"s1": (1, 1), "s2": (0, 9)}
        self.assertAlmostEqual(0.0, paired_bootstrap(a, b, seed=0, resamples=10)["observed_difference"])

    def test_preconditions(self) -> None:
        with self.assertRaises(ScoringError):
            paired_bootstrap({"a": (1, 1)}, {"a": (1, 1)}, seed=0)
        with self.assertRaises(ScoringError):
            paired_bootstrap({"a": (1, 1), "b": (1, 1)}, {"a": (1, 1), "c": (1, 1)}, seed=0)
        self.assertIsNotNone(paired_bootstrap({"a": (1, 2), "b": (1, 2)}, {"a": (1, 2), "b": (2, 2)},
                                              seed=0, resamples=20)["warning"])


class RunnerTests(unittest.TestCase):
    def test_example_runs_verifies_and_is_deterministic(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            first = runner.run_experiment(EXAMPLE, Path(tmp))
            second = runner.run_experiment(EXAMPLE, Path(tmp))
            self.assertNotEqual(first, second)
            for path in (first, second):
                self.assertEqual(3, mf.verify_run(path)["verified_files"])
            self.assertEqual((first / "metrics.json").read_bytes(), (second / "metrics.json").read_bytes())
            self.assertEqual((first / "report.md").read_text(), (second / "report.md").read_text())
            metrics = json.loads((first / "metrics.json").read_text())
            self.assertFalse(metrics["sections"]["real_world_validity"]["established"])
            log = [json.loads(l) for l in (Path(tmp) / "access_log.jsonl").read_text().splitlines()]
            self.assertEqual(["development", "development"], [e["split"] for e in log])

    def test_scoring_disagreement_aborts_without_manifest(self) -> None:
        broken = dict(fixtures.TOY_DETECTION_V1_EXPECTED, **{"summary.map50": 0.9})
        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch.object(fixtures, "TOY_DETECTION_V1_EXPECTED", broken):
            with self.assertRaisesRegex(ScoringError, "hand-calculated"):
                runner.run_experiment(EXAMPLE, Path(tmp))
            runs = [p for p in Path(tmp).iterdir() if p.is_dir()]
            self.assertEqual(1, len(runs))
            self.assertFalse((runs[0] / "manifest.json").exists())
            with self.assertRaises(ManifestError):
                mf.verify_run(runs[0])

    def test_cli_reports_failure_with_nonzero_exit(self) -> None:
        from second_sight_lab.__main__ import main
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "bad.yaml"
            bad.write_text(EXAMPLE.read_text().replace("lab_toy_fixtures", "open_images_v7_validation"))
            with mock.patch("sys.stderr"):
                self.assertEqual(1, main(["run", str(bad), "--results-dir", tmp]))


if __name__ == "__main__":
    unittest.main()
