"""Experiment runner: one config -> one immutable, verified run directory.

Any scoring error, fixture disagreement or split violation aborts the run
before a manifest is written, so a failed run can never be verified.
"""

from __future__ import annotations

import json
import math
from datetime import datetime, timezone
from pathlib import Path

import yaml

from . import fixtures, memory_bench
from .detection import evaluate_detection
from .errors import ScoringError
from .manifest import RESULTS_DIR, RunDirectory, build_manifest, sha256_json
from .registry import require_registered
from .report import render_report
from .splits import DEVELOPMENT, AccessLog, load_split
from .tracking import VALIDATION_LEVEL, evaluate_tracking


def _close(a, b) -> bool:
    if a is None or b is None:
        return a is b
    if isinstance(a, dict) or isinstance(b, dict):
        return a == b
    return math.isclose(float(a), float(b), rel_tol=0, abs_tol=1e-9)


def _check_fixture(result: dict, expected: dict, name: str) -> dict:
    mismatches = {k: {"expected": v, "actual": fixtures.lookup(result, k)}
                  for k, v in expected.items() if not _close(fixtures.lookup(result, k), v)}
    if mismatches:
        raise ScoringError(f"{name}: scoring disagrees with hand-calculated values: {mismatches}")
    return {"fixture": name, "checks": len(expected), "all_match": True}


def run_experiment(config_path: Path, results_dir: Path = RESULTS_DIR) -> Path:
    config = yaml.safe_load(Path(config_path).read_text())
    name = config["experiment"]
    started = datetime.now(timezone.utc).isoformat()
    registered = {d: require_registered(d) for d in config["datasets"]}
    run = RunDirectory(name, config, results_dir)
    log = AccessLog(Path(results_dir) / "access_log.jsonl")
    access = []

    # Detector quality (fixture)
    detection = evaluate_detection(fixtures.TOY_DETECTION_V1, operating_threshold=config["operating_threshold"])
    detection_check = _check_fixture(detection, fixtures.TOY_DETECTION_V1_EXPECTED, "toy_detection_v1")

    # Tracking quality (fixture)
    tracking = evaluate_tracking(fixtures.TOY_TRACKING_V1)
    tracking_check = _check_fixture(tracking, fixtures.TOY_TRACKING_V1_EXPECTED, "toy_tracking_v1")

    # Temporal memory (synthetic benchmark, development seeds only)
    mem_cfg = config["memory_benchmark"]
    split = load_split(mem_cfg["split_dataset"])
    if mem_cfg["split"] != DEVELOPMENT:
        raise ScoringError("Phase 0 example runs development data only")
    access.append(log.request(dataset=mem_cfg["split_dataset"], split=DEVELOPMENT,
                              purpose="development_report", run_id=run.run_id))
    seeds = [int(u.split("-")[1]) for u in split[DEVELOPMENT]][: mem_cfg["max_seeds"]]
    scenario_results, failures, hashes = [], [], []
    targets_unmet = 0
    for scenario in memory_bench.SCENARIOS + memory_bench.ID_SCENARIOS:
        for seed in seeds:
            result = memory_bench.run_scenario(scenario, seed)
            failures += memory_bench.check_expectations(result)
            targets_unmet += bool(memory_bench.check_targets(result))
            hashes.append(result["dataset_sha256"])
            scenario_results.append(result)
    memory = summarise_memory(scenario_results)
    memory["engineering_failures"] = failures
    memory["scorer_version"] = memory_bench.SCORER_VERSION
    # Proposed identity-fix criteria: informational, never a run failure.
    memory["identity_target_runs_unmet"] = targets_unmet

    metrics = {
        "experiment": name,
        "sections": {
            "detector_quality": {"source": "toy_detection_v1 (hand-constructed)",
                                 "evidence_type": "scoring-code verification only",
                                 "fixture_check": detection_check, "result": detection},
            "tracking_quality": {"source": "toy_tracking_v1 (hand-constructed)",
                                 "evidence_type": "scoring-code verification only",
                                 "validation_level": VALIDATION_LEVEL,
                                 "fixture_check": tracking_check, "result": tracking},
            "temporal_memory": {"source": f"{memory_bench.BENCHMARK} + {memory_bench.ID_BENCHMARK} "
                                          f"development seeds {seeds}",
                                "evidence_type": "synthetic engineering test - not real-world accuracy",
                                "result": memory},
            "real_world_validity": {"established": False,
                                    "reason": "no approved, annotated real-world data was evaluated in this run"},
        },
    }
    run.write_json("metrics.json", metrics)
    run.write_json("memory_scenarios.json", scenario_results)
    run.write_text("report.md", render_report(metrics))
    datasets = [{"name": d, "licence": registered[d]["annotations_licence"], "status": registered[d]["status"]}
                for d in config["datasets"]]
    datasets.append({"name": memory_bench.BENCHMARK, "generator_version": memory_bench.GENERATOR_VERSION,
                     "dataset_sha256": sha256_json(hashes), "scorer_version": memory_bench.SCORER_VERSION,
                     "ground_truth_version": "SYN-MEM-v1 and SYN-MEM-ID-v1 scenario specs"})
    datasets.append({"name": "toy fixtures", "dataset_sha256": sha256_json(
        [repr(fixtures.TOY_DETECTION_V1), repr(fixtures.TOY_TRACKING_V1)]),
        "ground_truth_version": "hand-calculated, see fixtures.py"})
    manifest = build_manifest(
        experiment=name, config=config, datasets=datasets, seeds=seeds,
        model=None, tracker=None,
        thresholds={"operating_threshold": config["operating_threshold"], "iou": 0.5},
        preprocessing=None, split_access=access,
        started=started, finished=datetime.now(timezone.utc).isoformat(),
    )
    run.finalise(manifest)
    if failures:
        raise ScoringError(f"SYN-MEM engineering expectations failed (run {run.run_id}): {failures[:5]}")
    return run.path


def summarise_memory(results: list[dict]) -> dict:
    by_scenario: dict[str, dict] = {}
    for r in results:
        s = by_scenario.setdefault(r["scenario"], {"runs": 0, "false_lost": 0, "missed_lost": 0,
                                                    "false_expired": 0, "duplicate_announcements": 0,
                                                    "reannouncements_after_absence": 0, "duplicate_record_frames": 0,
                                                    "stale_position_violations": 0,
                                                    "identity_uncertain": 0, "visible_minutes": 0.0})
        s["runs"] += 1
        s["stale_position_violations"] += len(r["stale_position_violations"])
        s["identity_uncertain"] += r["_scenario"]["identity_uncertain_total"]
        for obj in r["objects"].values():
            s["false_lost"] += obj["false_lost"]
            s["missed_lost"] += obj["missed_lost"]
            s["false_expired"] += obj["false_expired"]
            s["duplicate_announcements"] += obj["duplicate_announcements"]
            s["reannouncements_after_absence"] += obj["reannouncements_after_absence"]
            s["duplicate_record_frames"] += obj["duplicate_record_frames"]
            s["visible_minutes"] += obj["visible_frames"] / r["fps"] / 60
    for s in by_scenario.values():
        s["false_lost_per_visible_minute"] = (
            s["false_lost"] / s["visible_minutes"] if s["visible_minutes"] else None)
        s["visible_minutes"] = round(s["visible_minutes"], 4)
    return {"scenarios": by_scenario}


def run_cache_check(video: Path, model: Path, frames: int, results_dir: Path = RESULTS_DIR) -> Path:
    from .detcache import CacheSpec, compare_live_and_cached
    from .manifest import sha256_file

    require_registered("second_sight_recordings")
    config = {"video": Path(video).name, "frames": frames, "live_conf": 0.55, "live_max_det": 10,
              "imgsz": 640, "cache": vars(CacheSpec()) if hasattr(CacheSpec(), "__dict__") else str(CacheSpec())}
    started = datetime.now(timezone.utc).isoformat()
    run = RunDirectory("cache-equivalence", config, results_dir)
    stats = compare_live_and_cached(Path(video), Path(model), frames)
    run.write_json("equivalence.json", stats)
    verdict = "EXACT" if stats["equivalent"] else "NOT EQUIVALENT - cached comparisons are approximate"
    run.write_text("report.md", (
        "# Cached vs live inference equivalence\n\n"
        f"- Video: `{Path(video).name}` (private, local; no imagery stored)\n"
        f"- Frames: {stats['frames']}, live boxes compared: {stats['boxes_compared']}\n"
        f"- Detector output bitwise identical: {stats['detector_exact']}/{stats['frames']}\n"
        f"- Tracker output (ids, boxes, scores) identical: {stats['pipeline_exact']}/{stats['frames']}\n"
        f"- Post-hoc rule provably exact: {stats['posthoc_provably_exact']}/{stats['frames']}\n"
        f"- **Verdict: {verdict}** (holds for this footage, model, settings and software versions only)\n"))
    manifest = build_manifest(
        experiment="cache-equivalence", config=config,
        datasets=[{"name": "second_sight_recordings", "file": Path(video).name,
                   "file_sha256": sha256_file(Path(video))}],
        seeds=[], model={"path": Path(model).name, "sha256": sha256_file(Path(model))},
        tracker={"yaml": "bytetrack.yaml", "config": stats["tracker_config"]},
        thresholds={"live_conf": 0.55, "live_max_det": 10, "cache_conf_floor": 0.001, "cache_max_det": 300},
        preprocessing={"imgsz": 640, "decode": "cv2.VideoCapture", "device": "cpu (default)"},
        started=started, finished=datetime.now(timezone.utc).isoformat())
    run.finalise(manifest)
    return run.path
