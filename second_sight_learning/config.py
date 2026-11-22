"""Engine configuration.

Every numeric threshold here is an EXPERIMENTAL parameter, not a scientifically
established constant (directive §4D). The decision, reliability and gate
sections are safety-critical: activating a configuration that changes them
needs a `change_thresholds` approval (governance/approvals.py).
"""

from __future__ import annotations

import copy
from pathlib import Path
from typing import Any, Optional

import yaml

from .util import EngineError, sha256_json

SAFETY_CRITICAL_SECTIONS = ("decision", "reliability", "gates")

DEFAULTS: dict[str, Any] = {
    "version": 1,
    "experimental": True,
    "split": {
        # Unit = recording session or sequence, never a frame.
        "salt": "ss-learning-001-split-v1",
        "fractions": {"sealed": 0.15, "validation": 0.15, "calibration": 0.15},  # remainder: train
    },
    "consensus": {
        "match_iou": 0.5,             # boxes of different teachers describe one region at IoU >= this
        "contradiction_score": 0.5,   # two named claims on one region with raw scores >= this conflict
        "same_family_weight": 0.5,    # agreement between teachers of one model family counts this much
    },
    "uncertainty": {
        "small_object_px": 32 * 32,   # COCO "small" area
        "blur_laplacian_var_min": 60.0,
        "dark_mean_max": 0.18,
        "bright_mean_min": 0.88,
        "ood_quality_z": 3.0,
    },
    "decision": {
        # HIGH needs an approved, unexpired reliability certificate for (class, environment).
        "high_min_calibrated": 0.90,
        "medium_min_calibrated": 0.30,
        "min_teachers_for_high": 2,
        "unknown_if_only_class_agnostic": True,
    },
    "reliability": {
        "target_precision": 0.98,     # lower confidence bound must reach this
        "confidence": 0.95,
        "min_samples": 200,           # resolved cases (frames) in the scope
        "min_sessions": 30,           # independent units: the bound is computed over sessions, not frames
        "max_age_days": 90,
        "max_ece_drift": 0.05,
    },
    "calibration": {
        "method": "isotonic",          # isotonic | platt | histogram | identity
        "min_samples_per_class": 100,  # below this a teacher-level (pooled) calibrator is used
        "min_samples_pooled": 50,
        "bins": 10,
    },
    "selection": {
        "weights": {
            "disagreement": 3.0, "uncertainty": 2.0, "rarity": 2.0, "missed_class": 2.5,
            "unknown": 2.0, "difficulty": 1.0, "previous_failure": 2.5, "environment_rarity": 1.0,
        },
        "near_duplicate_hamming": 6,   # dHash distance (of 64 bits) treated as the same view
        "max_per_session": 20,
        "max_per_class": 50,
        "batch_size": 50,
    },
    "training": {
        "pseudo_weight": 0.5,
        "max_pseudo_share": 0.30,
        "min_new_verified_labels": 200,
        "replay_fraction": 0.5,        # incremental runs keep this share of earlier verified data
        "seed": 1729,
        # exhaustive_only: only images a human marked exhaustive (no teacher blind spots taught as background).
        # resolved_regions: also images whose every analysed region was resolved by a human or a certificate
        # (teacher-bounded completeness; capped by max_pseudo_share; recall gates catch harm).
        "image_policy": "exhaustive_only",
        "max_per_cluster": 2,          # near-duplicate frames kept per dHash cluster
        "synthetic_weight": 0.5,
    },
    "gates": {
        "critical_classes": [],        # e.g. person, chair, cup: non-inferiority is required per class
        "per_class_recall_margin": 0.02,
        "per_class_precision_margin": 0.02,
        "small_object_recall_margin": 0.02,
        "retained_class_recall_margin": 0.02,
        "fp_per_image_margin": 0.05,
        "ece_margin": 0.02,
        "latency_ratio_max": 1.25,
        "memory_ratio_max": 1.25,
        "min_overall_f1_gain": 0.0,
        "bootstrap_resamples": 2000,
        "bootstrap_confidence": 0.95,
        "min_eval_units": 10,
        "validation_reuse_warning": 20,  # candidate evaluations on one validation snapshot before a refresh is advised
    },
    "orchestrator": {
        "max_attempts": 3,
        "backoff_s": [60, 300, 900],
        "lease_s": 900,
        "circuit_breaker_failures": 3,
        "min_free_memory_percent": 20.0,
        "max_process_rss_mb": 3072,
        "evaluation_interval_hours": 168,
        "unknown_discovery_trigger": 50,
        "disagreement_increase_trigger": 0.10,
    },
}


def _merge(base: dict, override: dict, path: str = "") -> dict:
    out = copy.deepcopy(base)
    for key, value in override.items():
        where = f"{path}.{key}" if path else key
        if key not in base:
            raise EngineError(f"unknown configuration key {where!r}")
        if isinstance(base[key], dict):
            if not isinstance(value, dict):
                raise EngineError(f"configuration key {where!r} must be a mapping")
            out[key] = _merge(base[key], value, where)
        else:
            out[key] = copy.deepcopy(value)
    return out


def validate(cfg: dict) -> dict:
    fr = cfg["split"]["fractions"]
    if set(fr) != {"sealed", "validation", "calibration"}:
        raise EngineError("split fractions must name sealed, validation and calibration")
    if any(not 0.0 <= v < 1.0 for v in fr.values()) or sum(fr.values()) >= 1.0:
        raise EngineError("split fractions must be in [0, 1) and leave a training share")
    d = cfg["decision"]
    if not 0.0 <= d["medium_min_calibrated"] <= d["high_min_calibrated"] <= 1.0:
        raise EngineError("decision thresholds must satisfy 0 <= medium <= high <= 1")
    r = cfg["reliability"]
    if (not 0.5 < r["target_precision"] <= 1.0 or not 0.5 < r["confidence"] < 1.0 or r["min_samples"] < 30
            or r["min_sessions"] < 5):
        raise EngineError("reliability target, confidence or sample/session minimum out of range")
    t = cfg["training"]
    if not 0.0 <= t["pseudo_weight"] < 1.0:
        raise EngineError("pseudo-labels must weigh less than human labels (pseudo_weight < 1)")
    if not 0.0 <= t["max_pseudo_share"] <= 0.5:
        raise EngineError("max_pseudo_share must be at most 0.5")
    if t["image_policy"] not in ("exhaustive_only", "resolved_regions"):
        raise EngineError("training.image_policy must be exhaustive_only or resolved_regions")
    if t["max_per_cluster"] < 1 or not 0.0 <= t["synthetic_weight"] < 1.0:
        raise EngineError("max_per_cluster must be >= 1 and synthetic_weight in [0, 1)")
    o = cfg["orchestrator"]
    if o["max_attempts"] < 1 or o["max_attempts"] > 10:
        raise EngineError("max_attempts must be between 1 and 10 (bounded retries)")
    return cfg


def load_config(path: Optional[Path] = None, override: Optional[dict] = None) -> dict:
    cfg = copy.deepcopy(DEFAULTS)
    if path is not None:
        data = yaml.safe_load(Path(path).read_text()) or {}
        cfg = _merge(cfg, data)
    if override:
        cfg = _merge(cfg, override)
    return validate(cfg)


def config_sha256(cfg: dict) -> str:
    return sha256_json(cfg)


def safety_critical_changes(old: dict, new: dict) -> list[str]:
    """Sections whose change requires a change_thresholds approval."""
    return [s for s in SAFETY_CRITICAL_SECTIONS if sha256_json(old.get(s)) != sha256_json(new.get(s))]
