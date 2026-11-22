"""Guarded Ultralytics trainer (real backend; needs the pinned torch and ultralytics).

Base weights are verified (pinned size and SHA-256) before load; training runs
on CPU, offline, with the network blocked, deterministic, seeded, into the run
directory. Nothing is downloaded. No cloud GPU is used without approval.
"""

from __future__ import annotations

import shutil
from pathlib import Path

from ..dataset.export import export_yolo
from ..teachers.guards import guarded_environment, verify_weights
from ..util import EngineError, GovernanceError

DEFAULT_HYPER = {"epochs": 30, "imgsz": 640, "batch": 8, "patience": 10, "workers": 0}


def train_ultralytics(snapshot: dict, manifest: dict, out_dir: Path, run_dir: Path) -> Path:
    base = manifest.get("base_weights")
    if not base or not base.get("path"):
        raise GovernanceError("ultralytics training needs base_weights with a path and a pinned digest")
    verify_weights(Path(base["path"]), base)
    data_dir = Path(run_dir) / "yolo-data"
    export_yolo(snapshot, data_dir, manifest["seed"])
    hyper = {**DEFAULT_HYPER, **manifest.get("hyper", {})}
    with guarded_environment():
        try:
            from ultralytics import YOLO
        except ImportError as error:
            raise EngineError("ultralytics is not installed; install the pinned requirements first") from error
        model = YOLO(str(base["path"]))
        model.train(data=str(data_dir / "data.yaml"), device="cpu", seed=manifest["seed"], deterministic=True,
                    project=str(Path(run_dir) / "ultralytics"), name="train", exist_ok=False, verbose=False, **hyper)
    best = Path(run_dir) / "ultralytics" / "train" / "weights" / "best.pt"
    if not best.is_file():
        raise EngineError("training finished without best.pt")
    out_dir.mkdir(parents=True, exist_ok=False)
    target = out_dir / "best.pt"
    shutil.copy2(best, target)
    return target
