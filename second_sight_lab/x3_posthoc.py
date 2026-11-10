"""SS-PERCEPTION-001 X3, post hoc (NOT pre-registered): per-class and confusion breakdown.

Requested with the X3 execution approval, after the X3 pre-registration was
frozen. Descriptive only: it never changes, re-computes or overrides a
pre-registered gate, and it reads only the caches of the supervised X3 runs.

For each arm it reports
  1. for cell phone, cup, chair, bottle and backpack:
     - the live setting as shipped (conf > 0.55, all 5,000 images, direct live rows);
     - the arm's pre-registered matched threshold on half B (A0 at 0.55);
     - the paired image-level bootstrap of the half-B recall difference against A0;
  2. for the 27 primary classes pooled, at the live setting on all images:
     CONFUSION claims, their share of claims and per 1,000 images, with
     image-level bootstrap intervals, the paired difference against A0, and
     the same for the confident regime (detector score >= 0.75).

Bootstraps use 2,000 resamples and seed 0, as in the pre-registered evaluation.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from . import coco
from .detcache import CacheSpec, load_cache, posthoc_filter
from .errors import ScoringError
from .manifest import RESULTS_DIR, RunDirectory, build_manifest, sha256_file, verify_run
from .x1 import CONFIDENT, CONFUSION, IGNORED, PRIMARY_CLASSES, TP, classify_claims, require_supervised
from .x3 import ARMS, BASELINE, BOOTSTRAP, CANDIDATES, require_x3_approved, split_halves

SUPERVISED_STAGES = ("x3-per-class",)
CLASSES = ("cell phone", "cup", "chair", "bottle", "backpack")
FIELDS = ("tp", "fp", "confusion", "gt")
POOLED_FIELDS = ("claims", "confusion", "claims_confident", "confusion_confident")
CHUNK = 100


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def image_breakdown(gts: tuple, rows: np.ndarray, names: dict) -> tuple[np.ndarray, np.ndarray]:
    """One image: (len(CLASSES), 4) counts of tp, fp, confusion, gt, and the pooled primary-class
    counts of claims, confusion, and both restricted to detector score >= CONFIDENT."""
    from .schema import Frame, Prediction

    preds = tuple(Prediction(names[int(c)], (float(a), float(b), float(cc), float(d)), float(s))
                  for a, b, cc, d, s, c in rows)
    per_class = np.zeros((len(CLASSES), len(FIELDS)))
    pooled = np.zeros(len(POOLED_FIELDS))
    for c in classify_claims(Frame("i", gts, preds)):
        if c["category"] == IGNORED:
            continue
        confused = c["category"] == CONFUSION
        if c["label"] in CLASSES:
            k = CLASSES.index(c["label"])
            per_class[k, 0 if c["category"] == TP else 1] += 1
            per_class[k, 2] += confused
        if c["label"] in PRIMARY_CLASSES:
            pooled[0] += 1
            pooled[1] += confused
            if c["score"] >= CONFIDENT:
                pooled[2] += 1
                pooled[3] += confused
    for g in gts:
        if not g.ignore and g.label in CLASSES:
            per_class[CLASSES.index(g.label), 3] += 1
    return per_class, pooled


def summarise(m: np.ndarray) -> dict:
    tot = m.sum(axis=0)
    out = {}
    for k, label in enumerate(CLASSES):
        tp, fp, conf, gt = tot[k]
        out[label] = {"tp": int(tp), "fp": int(fp), "confusion": int(conf), "gt": int(gt),
                      "precision": float(tp / (tp + fp)) if tp + fp else None,
                      "recall": float(tp / gt) if gt else None}
    return out


def resampled_sums(matrix: np.ndarray, resamples: int = BOOTSTRAP["resamples"], seed: int = BOOTSTRAP["seed"]) -> np.ndarray:
    """Sums over images for each image-level resample: shape (resamples, *matrix.shape[1:]).

    The index draw is identical to x3.paired_bootstrap for the same number of
    images, so two matrices over the same images are resampled as pairs.
    """
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(matrix), size=(resamples, len(matrix)))
    return np.concatenate([matrix[idx[k:k + CHUNK]].sum(axis=1) for k in range(0, resamples, CHUNK)])


def _ci(values: np.ndarray):
    values = values[np.isfinite(values)]
    return [float(np.percentile(values, 2.5)), float(np.percentile(values, 97.5))] if values.size else None


def recall_gain_ci(base: np.ndarray, arm: np.ndarray) -> dict:
    """Paired image-level bootstrap of the per-class recall difference, in points."""
    b, a = resampled_sums(base), resampled_sums(arm)
    out = {}
    for k, label in enumerate(CLASSES):
        with np.errstate(invalid="ignore", divide="ignore"):
            out[label] = _ci(100 * (a[:, k, 0] / a[:, k, 3] - b[:, k, 0] / b[:, k, 3]))
    return out


def confusion_summary(pooled: np.ndarray, base: np.ndarray | None = None) -> dict:
    """Pooled CONFUSION counts at the live setting, with image-level bootstrap intervals."""
    tot, boot = pooled.sum(axis=0), resampled_sums(pooled)
    n = len(pooled)
    out = {}
    for name, c_claims, c_conf in (("all_live_claims", 0, 1), ("confident_claims", 2, 3)):
        with np.errstate(invalid="ignore", divide="ignore"):
            share = 100 * boot[:, c_conf] / boot[:, c_claims]
            entry = {"claims": int(tot[c_claims]), "confusion": int(tot[c_conf]),
                     "share_percent": float(100 * tot[c_conf] / tot[c_claims]) if tot[c_claims] else None,
                     "share_percent_ci95": _ci(share),
                     "per_1000_images": float(1000 * tot[c_conf] / n),
                     "per_1000_images_ci95": _ci(1000 * boot[:, c_conf] / n)}
            if base is not None:
                bb = resampled_sums(base)
                entry["share_rise_points_vs_A0_ci95"] = _ci(share - 100 * bb[:, c_conf] / bb[:, c_claims])
                entry["per_1000_images_rise_vs_A0_ci95"] = _ci(1000 * (boot[:, c_conf] - bb[:, c_conf]) / n)
        out[name] = entry
    return out


def stage_per_class(evaluate_run: Path, results_dir: Path = RESULTS_DIR, data_dir: Path = coco.DATA_DIR) -> Path:
    from .phase1 import _gt, _images

    supervisor = require_supervised()
    require_x3_approved()
    verify_run(evaluate_run)
    eval_manifest = json.loads((Path(evaluate_run) / "manifest.json").read_text())
    if eval_manifest["experiment"] != "x3-evaluate" or not eval_manifest["authoritative"]:
        raise ScoringError("x3-per-class needs an authoritative x3-evaluate run")
    metrics = json.loads((Path(evaluate_run) / "metrics.json").read_text())
    infer_names = eval_manifest["config"]["infer_runs"]
    gt = _gt(data_dir)
    image_ids, _ = _images(gt, None)
    _, half_b = split_halves(image_ids)
    pos = {i: k for k, i in enumerate(image_ids)}
    spec = CacheSpec(conf_floor=coco.CACHE["conf"], max_det=coco.CACHE["max_det"])
    config = {"stage": "x3-per-class", "evaluate_run": Path(evaluate_run).name, "classes": CLASSES,
              "supervisor_run": supervisor, "pre_registered": False, "bootstrap": BOOTSTRAP,
              "confident_min_score": CONFIDENT}
    started = _now()
    run = RunDirectory("x3-per-class", config, results_dir)
    result = {"note": "post hoc, not pre-registered; descriptive only; no gate is computed here", "arms": {}}
    names, gts, half_b_matrix, pooled_live = None, [], {}, {}
    for arm in (BASELINE,) + CANDIDATES:
        infer = Path(evaluate_run).parent / infer_names[arm]
        verify_run(infer)
        inf = json.loads((infer / "inference.json").read_text())
        for key in ("cache", "live"):
            if sha256_file(Path(inf[key]["path"])) != inf[key]["sha256"]:
                raise ScoringError(f"{arm}: {key} cache changed since inference")
        if names is None:
            mapping = inf["class_map"]["model_index_to_coco_id"]
            names = {i: gt.loadCats(cid)[0]["name"] for i, cid in enumerate(mapping)}
            for image_id in image_ids:
                gts.append(coco.lab_frames(gt, [np.zeros((0, 6), np.float32)], [image_id], names)[0].ground_truth)
        rows, live = load_cache(Path(inf["cache"]["path"])), load_cache(Path(inf["live"]["path"]))
        parts = [image_breakdown(gts[k], live[k], names) for k in range(len(image_ids))]
        live_matrix = np.stack([p[0] for p in parts])
        pooled_live[arm] = np.stack([p[1] for p in parts])
        t = metrics["arms"][arm]["matched"]["threshold"]
        entry = {"weights": ARMS[arm]["weights"], "live_0.55_all_images": summarise(live_matrix),
                 "matched_threshold": t}
        if t is not None:
            half_b_matrix[arm] = np.stack([
                image_breakdown(gts[pos[i]], posthoc_filter(rows[pos[i]], spec, live_conf=t,
                                                            live_max_det=coco.LIVE["max_det"])[0], names)[0]
                for i in half_b])
            entry["matched_half_b"] = summarise(half_b_matrix[arm])
        result["arms"][arm] = entry
        print(f"  {arm} counted", flush=True)
    for arm in (BASELINE,) + CANDIDATES:
        base = None if arm == BASELINE else pooled_live[BASELINE]
        result["arms"][arm]["confusion_live_0.55_primary_pooled"] = confusion_summary(pooled_live[arm], base)
        if arm != BASELINE and arm in half_b_matrix:
            result["arms"][arm]["half_b_recall_gain_points_ci95"] = recall_gain_ci(half_b_matrix[BASELINE],
                                                                                    half_b_matrix[arm])
    run.write_json("per_class.json", result)
    run.write_text("report.md", render(result))
    run.finalise(build_manifest(experiment="x3-per-class", config=config, datasets=[], seeds=[BOOTSTRAP["seed"]],
                                started=started, finished=_now()))
    return run.path


def render(r: dict) -> str:
    def p(v):
        return "—" if v is None else f"{100 * v:.1f}%"

    def ci(v, digits=1):
        return "—" if v is None else f"{v[0]:+.{digits}f}, {v[1]:+.{digits}f}"

    lines = ["# X3 per-class and confusion breakdown (post hoc, not pre-registered; descriptive only)", ""]
    for label in CLASSES:
        lines += [f"## {label}", "",
                  "| Arm | 0.55, all images: P / R (TP/GT) | Confusions | Matched t | Half B: P / R (TP/GT) | "
                  "Confusions | Half-B recall gain vs A0, points (95% CI) |", "|---|---|---|---|---|---|---|"]
        base_hb = r["arms"][BASELINE].get("matched_half_b", {}).get(label)
        for arm, e in r["arms"].items():
            live = e["live_0.55_all_images"][label]
            hb = (e.get("matched_half_b") or {}).get(label)
            interval = (e.get("half_b_recall_gain_points_ci95") or {}).get(label)
            if arm == BASELINE:
                gain = "baseline"
            elif not hb or not base_hb or hb["recall"] is None or base_hb["recall"] is None:
                gain = "—"
            else:
                gain = f"{100 * (hb['recall'] - base_hb['recall']):+.1f} ({ci(interval)})"
            half = "— | —" if not hb else (f"{p(hb['precision'])} / {p(hb['recall'])} ({hb['tp']}/{hb['gt']}) | "
                                           f"{hb['confusion']}")
            lines.append(f"| {arm} | {p(live['precision'])} / {p(live['recall'])} ({live['tp']}/{live['gt']}) | "
                         f"{live['confusion']} | {e['matched_threshold']} | {half} | {gain} |")
        lines.append("")
    lines += ["## Confident wrong labels at the live setting (27 primary classes, all 5,000 images)", "",
              "| Arm | Claims | CONFUSION | Share (95% CI) | Per 1,000 images (95% CI) | Share rise vs A0, points (95% CI) | "
              "Score >= 0.75: claims / CONFUSION | Share (95% CI) | Share rise vs A0 (95% CI) |",
              "|---|---|---|---|---|---|---|---|---|"]
    for arm, e in r["arms"].items():
        c = e["confusion_live_0.55_primary_pooled"]
        a, h = c["all_live_claims"], c["confident_claims"]

        def share(x):
            return "—" if x["share_percent"] is None else (
                f"{x['share_percent']:.2f}% ({x['share_percent_ci95'][0]:.2f}–{x['share_percent_ci95'][1]:.2f})")
        lines.append(
            f"| {arm} | {a['claims']} | {a['confusion']} | {share(a)} | {a['per_1000_images']:.1f} "
            f"({a['per_1000_images_ci95'][0]:.1f}–{a['per_1000_images_ci95'][1]:.1f}) | "
            f"{'baseline' if arm == BASELINE else ci(a.get('share_rise_points_vs_A0_ci95'), 2)} | "
            f"{h['claims']} / {h['confusion']} | {share(h)} | "
            f"{'baseline' if arm == BASELINE else ci(h.get('share_rise_points_vs_A0_ci95'), 2)} |")
    return "\n".join(lines) + "\n"
