"""Isolated, reproducible training runs.

A run:
1. loads the snapshot manifest (hash-verified) and builds a training manifest
   (snapshot, parent model, mode, backend, hyper-parameters, seed, lineage);
2. trains in a write-once run directory (`second_sight_lab.manifest.RunDirectory`);
3. stores the artifact under `<home>/models/<model_id>/` with its SHA-256;
4. registers the model as a `candidate` only after training succeeded.

A failed run registers nothing and leaves datasets and the registry untouched.
Modes: `full` (train from scratch or from the base weights on the snapshot)
and `incremental` (start from the parent model; `replay_fraction` of the
parent's knowledge is retained to limit catastrophic forgetting). The two are
meant to be compared, never assumed equivalent.
"""

from __future__ import annotations

import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from second_sight_lab.manifest import RunDirectory, build_manifest

from ..dataset.snapshot import load_manifest
from ..store import Store, new_id
from ..util import EngineError, GovernanceError, sha256_file, sha256_json
from .reference import ReferenceStudent

BACKENDS = ("reference", "ultralytics")
MODES = ("full", "incremental")


def model_artifact(store: Store, model_id: str) -> dict:
    row = store.one("SELECT * FROM models WHERE model_id = ?", (model_id,))
    if not row:
        raise EngineError(f"unknown model {model_id}")
    if sha256_file(Path(row["artifact_path"])) != row["sha256"]:
        raise EngineError(f"model {model_id}: artifact altered on disk")
    return row


def load_student(store: Store, model_id: str):
    row = model_artifact(store, model_id)
    if row["kind"] == ReferenceStudent.kind:
        return ReferenceStudent.from_json(Path(row["artifact_path"]).read_text())
    raise EngineError(f"model kind {row['kind']!r} has no in-process predictor here (use the backend's own evaluator)")


def training_manifest(*, snapshot_id: str, backend: str, mode: str, seed: int, lineage: str,
                      parent_model_id: Optional[str] = None, hyper: Optional[dict] = None,
                      base_weights: Optional[dict] = None) -> dict:
    if backend not in BACKENDS or mode not in MODES:
        raise EngineError(f"backend must be one of {BACKENDS} and mode one of {MODES}")
    if mode == "incremental" and not parent_model_id:
        raise EngineError("incremental training needs a parent model")
    body = {"schema": "ss-training-v1", "snapshot_id": snapshot_id, "backend": backend, "mode": mode, "seed": seed,
            "lineage": lineage, "parent_model_id": parent_model_id, "hyper": hyper or {}, "base_weights": base_weights}
    return {**body, "manifest_sha256": sha256_json(body)}


def run_training(store: Store, cfg: dict, home: Path, manifest: dict) -> dict:
    snap = load_manifest(store, manifest["snapshot_id"])
    if snap["purpose"] != "training":
        raise GovernanceError(f"snapshot {manifest['snapshot_id']} is a {snap['purpose']} snapshot, not training data")
    if snap.get("lineage") not in (None, manifest["lineage"]):
        raise GovernanceError("snapshot was built for a different lineage")
    started = datetime.now(timezone.utc).isoformat()
    run = RunDirectory(f"train-{manifest['backend']}", manifest, results_dir=Path(home) / "runs")
    run.write_json("training_manifest.json", manifest)
    model_id = new_id("model")
    out_dir = Path(home) / "models" / model_id
    try:
        if manifest["backend"] == "reference":
            parent = None
            if manifest["mode"] == "incremental":
                parent = load_student(store, manifest["parent_model_id"])
            student = ReferenceStudent.fit(snap["items"], parent, cfg["training"]["replay_fraction"] if parent else 0.0)
            out_dir.mkdir(parents=True, exist_ok=False)
            artifact = out_dir / "student.json"
            artifact.write_text(student.to_json())
            kind = ReferenceStudent.kind
        else:
            from .ultralytics_trainer import train_ultralytics
            artifact = train_ultralytics(snap, manifest, out_dir, run.path)
            kind = "ultralytics-yolo"
    except BaseException:
        shutil.rmtree(out_dir, ignore_errors=True)
        run.write_json("failed.json", {"model_id": model_id, "status": "failed"})
        run.finalise(build_manifest(experiment="ss-learning-train", config=manifest, datasets=[snap["snapshot_id"]],
                                    seeds=[manifest["seed"]], started=started,
                                    finished=datetime.now(timezone.utc).isoformat()))
        raise
    digest = sha256_file(artifact)
    run.write_json("result.json", {"model_id": model_id, "artifact_sha256": digest, "kind": kind,
                                   "class_counts": snap["class_counts"], "items": len(snap["items"])})
    run.finalise(build_manifest(experiment="ss-learning-train", config=manifest, datasets=[snap["snapshot_id"]],
                                seeds=[manifest["seed"]], started=started,
                                finished=datetime.now(timezone.utc).isoformat()))
    now = store.clock.iso()
    with store.tx():
        store.insert("models", {"model_id": model_id, "lineage_id": manifest["lineage"],
                                "parent_model_id": manifest["parent_model_id"], "kind": kind,
                                "artifact_path": str(artifact), "sha256": digest, "training_run": run.run_id,
                                "details": {"snapshot_id": snap["snapshot_id"], "mode": manifest["mode"],
                                            "backend": manifest["backend"], "seed": manifest["seed"],
                                            "classes": sorted(snap["class_counts"]),
                                            "manifest_sha256": manifest["manifest_sha256"]},
                                "created_utc": now})
        store.insert("model_events", {"event_id": new_id("mev"), "model_id": model_id, "state": "candidate",
                                      "actor": "engine", "approval_id": None,
                                      "details": {"run_id": run.run_id}, "created_utc": now})
    return {"model_id": model_id, "sha256": digest, "run_id": run.run_id, "run_dir": str(run.path)}
