"""Immutable run manifests and output directories.

A run directory is created once and never reused. Every output file's SHA-256
is recorded in manifest.json, files are made read-only, and `verify_run`
re-hashes them. A run from a dirty Git tree is marked non-authoritative.
"""

from __future__ import annotations

import hashlib
import json
import os
import platform
import stat
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from . import LAB_VERSION
from .errors import ManifestError

PROJECT_DIR = Path(__file__).resolve().parent.parent
RESULTS_DIR = PROJECT_DIR / "lab_results"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def sha256_json(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, default=str).encode()).hexdigest()


def git_state(project_dir: Path = PROJECT_DIR) -> dict:
    def git(*args: str) -> str:
        return subprocess.run(
            ["git", *args], cwd=project_dir, capture_output=True, text=True, check=True
        ).stdout.strip()

    try:
        commit = git("rev-parse", "HEAD")
        status = git("status", "--porcelain")
    except (OSError, subprocess.CalledProcessError) as error:
        raise ManifestError(f"cannot read Git state: {error}") from error
    dirty = [line for line in status.splitlines() if line.strip()]
    return {"commit": commit, "dirty": bool(dirty), "dirty_paths": [l[3:] for l in dirty][:50]}


def environment() -> dict:
    info = {"python": platform.python_version(), "platform": platform.platform(), "lab_version": LAB_VERSION}
    for module in ("numpy", "lap", "cv2", "torch", "ultralytics", "scipy", "pycocotools", "trackeval"):
        try:
            version = getattr(__import__(module), "__version__", None)
            if version is None:
                from importlib.metadata import version as dist_version
                version = dist_version(module)
            info[module] = version
        except Exception:
            info[module] = "unavailable"
    return info


class RunDirectory:
    """Exclusive, write-once output directory for one evaluation run."""

    def __init__(self, experiment: str, config: dict, results_dir: Path = RESULTS_DIR) -> None:
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
        self.run_id = f"{stamp}-{experiment}-{sha256_json(config)[:8]}"
        self.path = Path(results_dir) / self.run_id
        self.path.mkdir(parents=True, exist_ok=False)
        self.outputs: dict[str, str] = {}
        self.closed = False

    def write_json(self, name: str, value: Any) -> Path:
        return self.write_text(name, json.dumps(value, indent=2, sort_keys=True, default=str))

    def write_text(self, name: str, text: str) -> Path:
        if self.closed:
            raise ManifestError("run directory already finalised")
        if name == "manifest.json" or "/" in name:
            raise ManifestError(f"invalid output name {name!r}")
        path = self.path / name
        with path.open("x", encoding="utf-8") as handle:  # never overwrite
            handle.write(text)
        self.outputs[name] = sha256_file(path)
        return path

    def finalise(self, manifest: dict) -> Path:
        if self.closed:
            raise ManifestError("run directory already finalised")
        manifest = {**manifest, "run_id": self.run_id, "outputs_sha256": dict(sorted(self.outputs.items()))}
        path = self.path / "manifest.json"
        with path.open("x", encoding="utf-8") as handle:
            json.dump(manifest, handle, indent=2, sort_keys=True, default=str)
        for name in [*self.outputs, "manifest.json"]:
            os.chmod(self.path / name, stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH)
        self.closed = True
        return path


def build_manifest(
    *,
    experiment: str,
    config: dict,
    datasets: list[dict],
    seeds: list[int],
    model: Optional[dict] = None,
    tracker: Optional[dict] = None,
    thresholds: Optional[dict] = None,
    preprocessing: Optional[dict] = None,
    split_access: Optional[list[dict]] = None,
    started: str,
    finished: str,
) -> dict:
    git = git_state()
    return {
        "experiment": experiment,
        "started_utc": started,
        "finished_utc": finished,
        "git": git,
        "authoritative": not git["dirty"],
        "config": config,
        "config_sha256": sha256_json(config),
        "datasets": datasets,
        "model": model,
        "tracker": tracker,
        "thresholds": thresholds,
        "preprocessing": preprocessing,
        "seeds": seeds,
        "split_access": split_access or [],
        "environment": environment(),
    }


def verify_run(run_dir: Path) -> dict:
    run_dir = Path(run_dir)
    manifest_path = run_dir / "manifest.json"
    if not manifest_path.exists():
        raise ManifestError(f"{run_dir}: no manifest")
    manifest = json.loads(manifest_path.read_text())
    problems = []
    for name, expected in manifest["outputs_sha256"].items():
        path = run_dir / name
        if not path.exists():
            problems.append(f"missing {name}")
        elif sha256_file(path) != expected:
            problems.append(f"altered {name}")
    extra = sorted(p.name for p in run_dir.iterdir() if p.name not in manifest["outputs_sha256"] and p.name != "manifest.json")
    if extra:
        problems.append(f"unlisted files {extra}")
    if problems:
        raise ManifestError("; ".join(problems))
    return {"run_id": manifest["run_id"], "verified_files": len(manifest["outputs_sha256"]),
            "authoritative": manifest["authoritative"]}
