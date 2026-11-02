"""SS-003A: holdout protection and cached-detection scope are enforced in code."""

from __future__ import annotations

import json
import shutil
import tempfile
import unittest
from pathlib import Path

import yaml

from second_sight_lab import memory_bench as mb, runner
from second_sight_lab.cache_scope import require_verified_scope, scope_from_manifest, verified_scopes
from second_sight_lab.errors import ScoringError, SplitViolation
from second_sight_lab.splits import load_split

PROJECT = Path(__file__).resolve().parent.parent
EXAMPLE = PROJECT / "experiments" / "phase0_example.yaml"
LAB_RESULTS = PROJECT / "lab_results"
HOLDOUT_SEEDS = [int(u.split("-")[1]) for u in load_split("syn_mem_v1")["holdout"]]


class HoldoutTests(unittest.TestCase):
    def test_benchmark_scenarios_refuse_holdout_seeds(self) -> None:
        # Refused before any frame is generated, for both benchmark sets.
        for scenario in (mb.SCENARIOS[0], mb.ID_SCENARIOS[0]):
            for seed in HOLDOUT_SEEDS:
                with self.subTest(scenario=scenario.name, seed=seed), self.assertRaises(SplitViolation):
                    mb.generate(scenario, seed)
        with self.assertRaises(SplitViolation):
            mb._require_development(mb.SCENARIOS[0], HOLDOUT_SEEDS[0],
                                    {"dataset": "syn_mem_v1", "split": "holdout", "purpose": "tuning"})

    def test_logged_final_access_passes_the_guard(self) -> None:
        # Checks the guard only; no holdout frames are generated here.
        entry = {"dataset": "syn_mem_v1", "split": "holdout", "purpose": "holdout_final"}
        self.assertIsNone(mb._require_development(mb.SCENARIOS[0], HOLDOUT_SEEDS[0], entry))

    def test_config_asking_for_holdout_is_refused_before_access(self) -> None:
        config = yaml.safe_load(EXAMPLE.read_text())
        config["memory_benchmark"]["split"] = "holdout"
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "leak.yaml"
            path.write_text(yaml.safe_dump(config))
            with self.assertRaises(ScoringError):
                runner.run_experiment(path, Path(tmp) / "results")
            self.assertFalse((Path(tmp) / "results" / "access_log.jsonl").exists())

    def test_runner_uses_only_development_seeds(self) -> None:
        config = yaml.safe_load(EXAMPLE.read_text())
        config["memory_benchmark"]["max_seeds"] = 1000  # cannot spill into holdout
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "all.yaml"
            path.write_text(yaml.safe_dump(config))
            run = runner.run_experiment(path, Path(tmp) / "results")
            seeds = {r["seed"] for r in json.loads((run / "memory_scenarios.json").read_text())}
        self.assertFalse(seeds & set(HOLDOUT_SEEDS))
        self.assertEqual(16, len(seeds))


def _fake_cache_run(root: Path, *, live_conf=0.55, equivalent=True, authoritative=True) -> Path:
    from second_sight_lab.manifest import sha256_file
    run = root / f"20260101T000000Z-cache-equivalence-{live_conf}-{equivalent}-{authoritative}"
    run.mkdir(parents=True)
    (run / "equivalence.json").write_text(json.dumps({"equivalent": equivalent, "frames": 10}))
    manifest = {
        "run_id": run.name, "authoritative": authoritative,
        "environment": {"ultralytics": "8.4.192", "torch": "2.15.0", "numpy": "2.5.4", "cv2": "5.0.0",
                        "python": "3.13.5"},
        "datasets": [{"file_sha256": "v" * 64}], "model": {"sha256": "m" * 64},
        "preprocessing": {"imgsz": 640, "decode": "cv2.VideoCapture"},
        "thresholds": {"live_conf": live_conf, "live_max_det": 10},
        "config": {"cache": {"conf_floor": 0.001, "max_det": 300, "agnostic": False}},
        "tracker": {"config": {"track_buffer": 30}},
        "outputs_sha256": {"equivalence.json": sha256_file(run / "equivalence.json")},
    }
    (run / "manifest.json").write_text(json.dumps(manifest))
    return run


class CacheScopeTests(unittest.TestCase):
    def test_only_exact_verified_authoritative_runs_count(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            good = _fake_cache_run(root)
            _fake_cache_run(root, live_conf=0.25, equivalent=False)
            _fake_cache_run(root, live_conf=0.3, authoritative=False)
            tampered = _fake_cache_run(root, live_conf=0.1)
            (tampered / "equivalence.json").write_text(json.dumps({"equivalent": True, "frames": 11}))
            scopes = verified_scopes(root)
            self.assertEqual([good.name], [s["run_id"] for s in scopes])
            scope = scope_from_manifest(json.loads((good / "manifest.json").read_text()))
            self.assertEqual(good.name, require_verified_scope(scope, root))
            for change in ({"live_conf": 0.10}, {"model_sha256": "x" * 64}, {"video_sha256": "w" * 64},
                           {"software": dict(scope["software"], ultralytics="8.4.193")}):
                with self.subTest(change=change), self.assertRaises(ScoringError):
                    require_verified_scope(dict(scope, **change), root)

    @unittest.skipUnless(any(LAB_RESULTS.glob("*-cache-equivalence-*")), "needs local Phase 0 cache-check runs")
    def test_phase0_cache_checks_still_cover_their_recordings(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            copy = Path(tmp)
            for run in LAB_RESULTS.glob("*-cache-equivalence-*"):
                shutil.copytree(run, copy / run.name)
            scopes = verified_scopes(copy)
        self.assertGreaterEqual(len(scopes), 2)
        self.assertTrue(all(s["live_conf"] == 0.55 and s["tracker_config"]["track_buffer"] == 30 for s in scopes))


if __name__ == "__main__":
    unittest.main()
