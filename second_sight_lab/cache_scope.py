"""Where cached detections may stand in for live inference (SS-003A).

Cached detections are only treated as equivalent to live inference for a
setup that an authoritative, verified, EXACT cache-equivalence run covered:
same recording, model file, software versions, live thresholds, image size,
cache spec and tracker configuration. Anything else must run
`python -m second_sight_lab cache-check` first.
"""

from __future__ import annotations

import json
from pathlib import Path

from .errors import ManifestError, ScoringError
from .manifest import RESULTS_DIR, verify_run

SCOPE_SOFTWARE = ("ultralytics", "torch", "numpy", "cv2", "python")


def scope_from_manifest(manifest: dict) -> dict:
    env = manifest["environment"]
    return {
        "video_sha256": manifest["datasets"][0]["file_sha256"],
        "model_sha256": manifest["model"]["sha256"],
        "software": {k: env.get(k) for k in SCOPE_SOFTWARE},
        "imgsz": manifest["preprocessing"]["imgsz"],
        "decode": manifest["preprocessing"]["decode"],
        "live_conf": manifest["thresholds"]["live_conf"],
        "live_max_det": manifest["thresholds"]["live_max_det"],
        "cache": manifest["config"]["cache"],
        "tracker_config": manifest["tracker"]["config"],
    }


def verified_scopes(results_dir: Path = RESULTS_DIR) -> list[dict]:
    """Scopes of every cache-equivalence run that verifies, is authoritative and EXACT."""
    scopes = []
    for run_dir in sorted(Path(results_dir).glob("*-cache-equivalence-*")):
        try:
            if not verify_run(run_dir)["authoritative"]:
                continue
        except ManifestError:
            continue
        manifest = json.loads((run_dir / "manifest.json").read_text())
        stats = json.loads((run_dir / "equivalence.json").read_text())
        if stats.get("equivalent") and stats.get("frames", 0) > 0:
            scopes.append(dict(scope_from_manifest(manifest), run_id=manifest["run_id"]))
    return scopes


def require_verified_scope(scope: dict, results_dir: Path = RESULTS_DIR) -> str:
    """Return the covering run id, or raise: cached results would be unverified."""
    for verified in verified_scopes(results_dir):
        if {k: v for k, v in verified.items() if k != "run_id"} == scope:
            return verified["run_id"]
    raise ScoringError(
        "no verified cache-equivalence run covers this setup; cached detections would only be "
        "approximate. Run `python -m second_sight_lab cache-check` for it first."
    )
