"""SS-PERCEPTION-001 X3: stronger closed-set detectors at the live operating point.

Pre-registered in docs/SS-PERCEPTION-001.md (section 9, frozen before any
output). Lab only: nothing here is imported by the Second Sight runtime.

Stages (each runs only as a child of `x1-run`, under the X1 memory rule):
  x3-infer <arm> [--reference-infer RUN]
      the Phase 1 detector path (coco.infer, unchanged) for one arm; arm A0
      must reproduce the X1 Stage A cache bitwise
  x3-evaluate <A0 sup> <A1 sup> <A2 sup> <A3 sup>
      mAP sanity, live-setting metrics, matched-precision recall (threshold
      chosen on half A, measured on half B), paired bootstrap, gates G0-G3
"""

from __future__ import annotations

import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import numpy as np

from . import coco
from .detcache import CacheSpec, load_cache, posthoc_filter, save_cache
from .errors import ScoringError
from .manifest import PROJECT_DIR, RESULTS_DIR, RunDirectory, build_manifest, sha256_file, sha256_json, verify_run
from .splits import DEVELOPMENT, AccessLog
from .x1 import (BACKGROUND, CONFUSION, DUPLICATE, IGNORED, LOCALISATION, PRIMARY_CLASSES, TP, classify_claims,
                 require_supervised)

SUPERVISED_STAGES = ("x3-infer", "x3-evaluate")
# X3 runs under the X1 supervisor and rule (x1.X1_RULE). That rule was approved for X1 only, so X3
# refuses to run until its own approval is recorded (docs/SS-PERCEPTION-001.md section 9.6).
X3_RULE_APPROVED = True  # 2026-11-10 X3 execution approval (docs section 9.7)


def require_x3_approved(approved: Optional[bool] = None) -> None:
    if not (X3_RULE_APPROVED if approved is None else approved):
        raise ScoringError("X3 is pre-registered but not approved to run (resource rule and weight downloads); "
                           "see docs/SS-PERCEPTION-001.md section 9.6")
RELEASE = "https://github.com/ultralytics/assets/releases/download/v8.4.0/"
# Sizes and digests from the GitHub release API (ultralytics/assets v8.4.0, published 2026-01-13).
# Published COCO val2017 mAP@0.5:0.95 at 640 from docs.ultralytics.com (fetched 2026-11-10).
ARMS = {
    "A0": {"weights": "yolo11n.pt", "bytes": 5613764, "imgsz": 640, "published_map": 39.5,
           "sha256": "0ebbc80d4a7680d14987a577cd21342b65ecfd94632bd9a8da63ae6417644ee1"},
    "A1": {"weights": "yolo11s.pt", "bytes": 19313732, "imgsz": 640, "published_map": 47.0,
           "sha256": "85a76fe86dd8afe384648546b56a7a78580c7cb7b404fc595f97969322d502d5"},
    "A2": {"weights": "yolo26n.pt", "bytes": 5544453, "imgsz": 640, "published_map": 40.9,
           "sha256": "9b09cc8bf347f0fc8a5f7657480587f25db09b34bf33b0652110fb03a8ad4fef"},
    "A3": {"weights": "yolo26s.pt", "bytes": 20422725, "imgsz": 640, "published_map": 48.6,
           "sha256": "646f8bc3fe0a656803d95c294f7852321748cb29d13466a1af8862e2db384a1b"},
}
BASELINE = "A0"
CANDIDATES = ("A1", "A2", "A3")
CACHE_DIR = PROJECT_DIR / "lab_cache" / "x3"

SPLIT_SEED = 0
THRESHOLD_GRID = tuple(round(0.05 + 0.01 * k, 2) for k in range(91))  # 0.05 .. 0.95
MAP_WINDOW = (-1.5, 0.5)  # measured - published, Second Sight path (single-label NMS, per-image letterbox)
GATES = {
    "G0": "valid execution: weights SHA-256, live equivalence EXACT, mAP within [published-1.5, published+0.5], "
          "and A0 reproduces the X1 Stage A cache bitwise",
    "G1": "missed objects: matched-precision pooled recall gain on half B >= +3.0 points, paired 95% CI lower > 0",
    "G2": "confident wrong labels: CONFUSION share of claims at the matched threshold on half B, "
          "paired 95% CI upper of the difference <= +0.5 points",
    "G3": "cost: live-setting median latency <= 3.0 x A0 in the same X3 run, and peak RSS <= 3,000 MB",
}
RECALL_GAIN_MIN = 3.0
CONFUSION_RISE_MAX = 0.5
LATENCY_RATIO_MAX = 3.0
RSS_MAX_MB = 3000.0
BOOTSTRAP = {"resamples": 2000, "seed": 0}
SIZES = tuple(coco.SIZE_BINS)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def weights_path(arm: str) -> Path:
    return PROJECT_DIR / ARMS[arm]["weights"]


def verify_weights(arm: str, path: Optional[Path] = None) -> dict:
    spec, path = ARMS[arm], Path(path or weights_path(arm))
    if not path.exists():
        raise ScoringError(f"{arm}: {path.name} missing (download {RELEASE}{spec['weights']} after approval)")
    digest = sha256_file(path)
    if path.stat().st_size != spec["bytes"] or digest != spec["sha256"]:
        raise ScoringError(f"{arm}: {path.name} does not match the registered size and SHA-256")
    return {"path": path.name, "sha256": digest, "bytes": spec["bytes"], "release": RELEASE + spec["weights"]}


def split_halves(image_ids: list[int], seed: int = SPLIT_SEED) -> tuple[list[int], list[int]]:
    """Half A (threshold selection) and half B (measurement): a seeded permutation of the sorted ids."""
    ids = sorted(image_ids)
    order = np.random.default_rng(seed).permutation(len(ids))
    a = sorted(ids[i] for i in order[: len(ids) // 2])
    b = sorted(ids[i] for i in order[len(ids) // 2:])
    return a, b


# ===================================================================== infer
def stage_infer(arm: str, results_dir: Path = RESULTS_DIR, reference_infer: Optional[Path] = None,
                data_dir: Path = coco.DATA_DIR) -> Path:
    from ultralytics import YOLO

    from .phase1 import _gt, _images

    supervisor = require_supervised()
    require_x3_approved()
    if arm not in ARMS:
        raise ScoringError(f"unknown arm {arm}")
    if arm == BASELINE and reference_infer is None:
        raise ScoringError("A0 needs --reference-infer (the X1 Stage A coco-infer run) for the reproduction check")
    weights = verify_weights(arm)
    gt = _gt(data_dir)
    image_ids, names = _images(gt, None)
    config = {"stage": "x3-infer", "arm": arm, "arm_spec": ARMS[arm], "cache_settings": coco.CACHE,
              "live_settings": coco.LIVE, "device": "cpu", "supervisor_run": supervisor,
              "reference_infer": Path(reference_infer).name if reference_infer else None}
    started = _now()
    run = RunDirectory(f"x3-infer-{arm}", config, results_dir)
    access = [AccessLog(Path(results_dir) / "access_log.jsonl").request(
        dataset="coco_val2017", split=DEVELOPMENT, purpose="development_report", run_id=run.run_id,
        reason=f"SS-PERCEPTION-001 X3 inference, arm {arm}")]
    head = YOLO(str(weights_path(arm))).model.model[-1]
    head_info = {"type": type(head).__name__, "end2end": bool(getattr(head, "end2end", False))}
    out = coco.infer(weights_path(arm), data_dir / "raw" / "val2017", names)
    mapping = coco.class_map(out["names"], gt.loadCats(gt.getCatIds()))
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cache_path, live_path = CACHE_DIR / f"{run.run_id}.npz", CACHE_DIR / f"{run.run_id}-live.npz"
    meta = {"run_id": run.run_id, "image_ids": image_ids, **config}
    save_cache(cache_path, out["rows"], meta)
    save_cache(live_path, out["live_rows"], meta)
    reproduction = None
    if reference_infer is not None:
        verify_run(reference_infer)
        ref = json.loads((Path(reference_infer) / "inference.json").read_text())
        ref_rows, ref_live = load_cache(Path(ref["cache"]["path"])), load_cache(Path(ref["live"]["path"]))
        same = (len(ref_rows) == len(out["rows"]) and all(np.array_equal(a, b) for a, b in zip(ref_rows, out["rows"]))
                and all(np.array_equal(a, b) for a, b in zip(ref_live, out["live_rows"])))
        reproduction = {"reference_run": Path(reference_infer).name, "bitwise_identical": bool(same)}
    summary = {
        "arm": arm, "images": len(image_ids), "head": head_info, "weights": weights,
        "cache": {"path": str(cache_path), "sha256": sha256_file(cache_path),
                  "detections": int(sum(len(r) for r in out["rows"])),
                  "images_at_300_cap": int(sum(len(r) == coco.CACHE["max_det"] for r in out["rows"]))},
        "live": {"path": str(live_path), "sha256": sha256_file(live_path),
                 "detections": int(sum(len(r) for r in out["live_rows"]))},
        "live_equivalence": {"bitwise_mismatches": len(out["live_mismatches"]),
                             "mismatch_examples": out["live_mismatches"][:10],
                             "posthoc_rule_not_provably_exact": len(out["posthoc_inexact"]),
                             "verdict": "EXACT" if not out["live_mismatches"] else "NOT EQUIVALENT"},
        "class_map": {"verified_by_name": True, "model_index_to_coco_id": mapping},
        "latency_cache_settings": coco.latency_summary(out["speeds"], out["wall_ms"]),
        "latency_live_settings": coco.latency_summary(out["live_speeds"]),
        "peak_rss_mb": out["peak_rss_mb"], "reproduction": reproduction,
    }
    run.write_json("inference.json", summary)
    run.finalise(build_manifest(
        experiment=f"x3-infer-{arm}", config=config,
        datasets=[{"name": "coco_val2017", "image_ids_sha256": sha256_json(image_ids)}], seeds=[],
        model=weights, thresholds={"cache": coco.CACHE, "live": coco.LIVE},
        preprocessing={"imgsz": ARMS[arm]["imgsz"], "decode": "cv2.imread", "device": "cpu", "half": False},
        split_access=access, started=started, finished=_now()))
    return run.path


# ================================================================== scoring
def image_counts(gts: tuple, areas: list[float], rows: np.ndarray, names: dict) -> dict:
    """Counts over the 27 primary classes for one image's detections (corner rows)."""
    from .detection import TP as M_TP, match_frame
    from .schema import Frame, Prediction

    preds = tuple(Prediction(names[int(c)], (float(a), float(b), float(cc), float(d)), float(s))
                  for a, b, cc, d, s, c in rows)
    frame = Frame("i", gts, preds)
    cats = [c for c in classify_claims(frame) if c["label"] in PRIMARY_CLASSES]
    tp_gt = {m.gt_index for m in match_frame(frame, 0.5) if m.outcome == M_TP}
    out = {"tp": sum(c["category"] == TP for c in cats),
           "fp": sum(c["category"] in (DUPLICATE, CONFUSION, LOCALISATION, BACKGROUND) for c in cats),
           "confusion": sum(c["category"] == CONFUSION for c in cats),
           "claims": sum(c["category"] != IGNORED for c in cats), "gt": 0}
    for size in SIZES:
        out[f"gt_{size}"] = out[f"tp_{size}"] = 0
    for g_index, (g, area) in enumerate(zip(gts, areas)):
        if g.ignore or g.label not in PRIMARY_CLASSES:
            continue
        size = coco.size_bin(area)
        out["gt"] += 1
        out[f"gt_{size}"] += 1
        if g_index in tp_gt:
            out[f"tp_{size}"] += 1
    return out


KEYS = ("tp", "fp", "confusion", "claims", "gt") + tuple(f"{k}_{s}" for s in SIZES for k in ("tp", "gt"))


def count_matrix(per_image: list[dict]) -> np.ndarray:
    return np.array([[c[k] for k in KEYS] for c in per_image], dtype=float).reshape(-1, len(KEYS))


def pooled(m: np.ndarray) -> dict:
    s = dict(zip(KEYS, m.sum(axis=0)))
    def ratio(a, b):
        return float(a / b) if b else None
    out = {"tp": int(s["tp"]), "fp": int(s["fp"]), "gt": int(s["gt"]), "confusion": int(s["confusion"]),
           "claims": int(s["claims"]), "precision": ratio(s["tp"], s["tp"] + s["fp"]), "recall": ratio(s["tp"], s["gt"]),
           "confusion_share": ratio(s["confusion"], s["claims"]),
           "confusion_per_1000_images": float(1000 * s["confusion"] / len(m)) if len(m) else None}
    for size in SIZES:
        out[f"recall_{size}"] = ratio(s[f"tp_{size}"], s[f"gt_{size}"])
    return out


def precision_curve(gts_list: list, rows_list: list, names: dict, grid=THRESHOLD_GRID) -> dict:
    """Pooled primary-class precision at every grid threshold, with one match per image.

    The cache rows are in descending score order, so the live-equivalent set
    at threshold t (posthoc_filter: score > t, then the first 10) is a prefix
    of the first 10 rows. Greedy matching gives each prediction a result that
    depends only on higher-scoring predictions, so the categories of a prefix
    equal those computed on the full first 10. A test checks this against
    direct per-threshold scoring.
    """
    from .schema import Frame, Prediction

    tp = np.zeros(len(grid))
    fp = np.zeros(len(grid))
    thresholds = np.array(grid)
    for gts, rows in zip(gts_list, rows_list):
        top = np.asarray(rows, dtype=np.float32).reshape(-1, 6)[: coco.LIVE["max_det"]]
        if not len(top):
            continue
        preds = tuple(Prediction(names[int(c)], (float(a), float(b), float(cc), float(d)), float(s))
                      for a, b, cc, d, s, c in top)
        cats = classify_claims(Frame("i", gts, preds))
        scores = top[:, 4]
        for c in cats:
            if c["label"] not in PRIMARY_CLASSES or c["category"] == IGNORED:
                continue
            kept = scores[c["index"]] > thresholds
            if c["category"] == TP:
                tp += kept
            else:
                fp += kept
    return {t: (float(tp[k] / (tp[k] + fp[k])) if tp[k] + fp[k] else None) for k, t in enumerate(grid)}


def choose_threshold(precision_at: dict, target: float) -> Optional[float]:
    """The lowest grid threshold whose half-A pooled precision reaches the target (None if none does)."""
    for t in THRESHOLD_GRID:
        p = precision_at.get(t)
        if p is not None and p >= target:
            return t
    return None


def paired_bootstrap(base: np.ndarray, arm: np.ndarray, resamples: int = BOOTSTRAP["resamples"],
                     seed: int = BOOTSTRAP["seed"]) -> dict:
    """Image-level paired bootstrap (same resampled images for both) of recall and confusion-share differences, in points."""
    if base.shape != arm.shape:
        raise ScoringError("paired bootstrap needs the same images for both arms")
    k = {key: i for i, key in enumerate(KEYS)}
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(base), size=(resamples, len(base)))
    b, a = base[idx].sum(axis=1), arm[idx].sum(axis=1)
    with np.errstate(invalid="ignore", divide="ignore"):
        recall = 100 * (a[:, k["tp"]] / a[:, k["gt"]] - b[:, k["tp"]] / b[:, k["gt"]])
        share = 100 * (a[:, k["confusion"]] / a[:, k["claims"]] - b[:, k["confusion"]] / b[:, k["claims"]])
    def ci(v):
        v = v[np.isfinite(v)]
        return [float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))] if v.size else None
    return {"recall_gain_points_ci95": ci(recall), "confusion_share_rise_points_ci95": ci(share),
            "resamples": resamples, "seed": seed, "images": int(len(base))}


def gate_arm(arm: dict, base: dict, a0_reproduces: bool) -> dict:
    g0 = bool(a0_reproduces and arm["weights_verified"] and arm["live_equivalence"] == "EXACT"
              and arm["map_in_window"])
    m = arm["matched"]
    gain = m.get("recall_gain_points")
    boot = m.get("bootstrap") or {}
    rci, sci = boot.get("recall_gain_points_ci95"), boot.get("confusion_share_rise_points_ci95")
    g1 = bool(gain is not None and gain >= RECALL_GAIN_MIN and rci and rci[0] > 0)
    g2 = bool(sci and sci[1] <= CONFUSION_RISE_MAX)
    ratio = arm["latency_live_median_ms"] / base["latency_live_median_ms"]
    g3 = bool(ratio <= LATENCY_RATIO_MAX and arm["peak_rss_mb"] <= RSS_MAX_MB)
    return {"G0": g0, "G1": g1, "G2": g2, "G3": g3, "latency_ratio": ratio,
            "shortlisted": g0 and g1 and g2 and g3}


def _supervised_infer(sup_run: Path, arm: str) -> Path:
    from .x1 import _supervised_child

    _, child = _supervised_child(sup_run, RESULTS_DIR)
    manifest = json.loads((child / "manifest.json").read_text())
    if manifest["experiment"] != f"x3-infer-{arm}":
        raise ScoringError(f"{Path(sup_run).name} did not run x3-infer for {arm}")
    return child


def stage_evaluate(supervisor_runs: list[Path], results_dir: Path = RESULTS_DIR, data_dir: Path = coco.DATA_DIR) -> Path:
    from .phase1 import _gt, _images

    supervisor = require_supervised()
    require_x3_approved()
    arms = (BASELINE,) + CANDIDATES
    if len(supervisor_runs) != len(arms):
        raise ScoringError(f"x3-evaluate needs {len(arms)} supervisor runs, in arm order {arms}")
    infer_runs = {arm: _supervised_infer(sup, arm) for arm, sup in zip(arms, supervisor_runs)}
    inference = {arm: json.loads((run / "inference.json").read_text()) for arm, run in infer_runs.items()}
    for arm, inf in inference.items():
        for key in ("cache", "live"):
            if sha256_file(Path(inf[key]["path"])) != inf[key]["sha256"]:
                raise ScoringError(f"{arm}: {key} cache changed since inference")
    gt = _gt(data_dir)
    image_ids, _ = _images(gt, None)
    half_a, half_b = split_halves(image_ids)
    pos = {i: k for k, i in enumerate(image_ids)}
    mapping = inference[BASELINE]["class_map"]["model_index_to_coco_id"]
    names = {i: gt.loadCats(cid)[0]["name"] for i, cid in enumerate(mapping)}
    gts, areas = [], []
    for image_id in image_ids:
        frame = coco.lab_frames(gt, [np.zeros((0, 6), np.float32)], [image_id], names)[0]
        anns = [a for a in gt.loadAnns(gt.getAnnIds(imgIds=[image_id], iscrowd=None)) if a["bbox"][2] > 0 and a["bbox"][3] > 0]
        gts.append(frame.ground_truth)
        areas.append([a["area"] for a in anns])

    config = {"stage": "x3-evaluate", "supervisor_run": supervisor, "arms": ARMS,
              "infer_runs": {a: r.name for a, r in infer_runs.items()}, "split_seed": SPLIT_SEED,
              "half_a_sha256": sha256_json(half_a), "half_b_sha256": sha256_json(half_b),
              "threshold_grid": [THRESHOLD_GRID[0], THRESHOLD_GRID[-1], 0.01], "gates": GATES,
              "primary_classes": PRIMARY_CLASSES, "bootstrap": BOOTSTRAP, "map_window": MAP_WINDOW}
    started = _now()
    run = RunDirectory("x3-evaluate", config, results_dir)
    access = [AccessLog(Path(results_dir) / "access_log.jsonl").request(
        dataset="coco_val2017", split=DEVELOPMENT, purpose="development_report", run_id=run.run_id,
        reason="SS-PERCEPTION-001 X3 evaluation of four detector arms")]
    spec = CacheSpec(conf_floor=coco.CACHE["conf"], max_det=coco.CACHE["max_det"])

    def counts(rows_by_image, ids, threshold=None):
        out, inexact = [], 0
        for image_id in ids:
            rows = rows_by_image[pos[image_id]]
            if threshold is not None:
                rows, exact, _ = posthoc_filter(rows, spec, live_conf=threshold, live_max_det=coco.LIVE["max_det"])
                inexact += not exact
            out.append(image_counts(gts[pos[image_id]], areas[pos[image_id]], rows, names))
        return count_matrix(out), inexact

    t0 = time.perf_counter()
    results, matrices = {}, {}
    for arm in arms:
        inf = inference[arm]
        rows, live = load_cache(Path(inf["cache"]["path"])), load_cache(Path(inf["live"]["path"]))
        _, official, _ = coco.coco_eval(gt, coco.to_coco_results(rows, image_ids, inf["class_map"]["model_index_to_coco_id"]),
                                        image_ids)
        measured = official["AP"] * 100
        live_all, _ = counts(live, image_ids)
        precision_at = precision_curve([gts[pos[i]] for i in half_a], [rows[pos[i]] for i in half_a], names)
        results[arm] = {
            "weights_verified": inf["weights"]["sha256"] == ARMS[arm]["sha256"],
            "head": inf["head"], "live_equivalence": inf["live_equivalence"]["verdict"],
            "map50_95": measured, "published_map": ARMS[arm]["published_map"],
            "map_minus_published": measured - ARMS[arm]["published_map"],
            "map_in_window": MAP_WINDOW[0] <= measured - ARMS[arm]["published_map"] <= MAP_WINDOW[1],
            "live_setting_all_images": pooled(live_all),
            "half_a_precision_by_threshold": precision_at,
            "latency_live_median_ms": inf["latency_live_settings"]["total"]["median_ms"],
            "latency_cache_median_ms": inf["latency_cache_settings"]["total"]["median_ms"],
            "peak_rss_mb": inf["peak_rss_mb"], "reproduction": inf.get("reproduction"),
            "_rows": rows,
        }
        print(f"  {arm}: mAP {measured:.2f}, live recall {pooled(live_all)['recall']:.4f}", flush=True)

    target = results[BASELINE]["half_a_precision_by_threshold"][0.55]
    base_b, _ = counts(results[BASELINE]["_rows"], half_b, 0.55)
    matrices[BASELINE] = base_b
    results[BASELINE]["matched"] = {"threshold": 0.55, "half_b": pooled(base_b), "note": "baseline at the live threshold"}
    for arm in CANDIDATES:
        t = choose_threshold(results[arm]["half_a_precision_by_threshold"], target)
        if t is None:
            results[arm]["matched"] = {"threshold": None, "note": "no grid threshold reaches A0's half-A precision"}
            continue
        m, inexact_b = counts(results[arm]["_rows"], half_b, t)
        check_a, inexact_a = counts(results[arm]["_rows"], half_a, t)
        if abs(pooled(check_a)["precision"] - results[arm]["half_a_precision_by_threshold"][t]) > 1e-12:
            raise ScoringError(f"{arm}: prefix precision curve disagrees with direct scoring at t={t}")
        matrices[arm] = m
        pb, pa = pooled(m), pooled(base_b)
        results[arm]["matched"] = {
            "threshold": t, "half_b": pb, "half_b_posthoc_inexact": inexact_b, "half_a_posthoc_inexact": inexact_a,
            "recall_gain_points": 100 * (pb["recall"] - pa["recall"]),
            "confusion_share_rise_points": 100 * (pb["confusion_share"] - pa["confusion_share"]),
            "bootstrap": paired_bootstrap(base_b, m)}
    a0_ok = bool((results[BASELINE]["reproduction"] or {}).get("bitwise_identical"))
    for arm in arms:
        results[arm].pop("_rows")
    gates = {arm: gate_arm(results[arm], results[BASELINE], a0_ok) for arm in CANDIDATES}
    out = {"target_precision_half_a": target, "a0_reproduces_x1": a0_ok, "arms": results, "gates": gates,
           "shortlist": [a for a in CANDIDATES if gates[a]["shortlisted"]],
           "evaluation_s": round(time.perf_counter() - t0, 1)}
    run.write_json("metrics.json", out)
    run.write_text("report.md", render(out))
    run.finalise(build_manifest(
        experiment="x3-evaluate", config=config,
        datasets=[{"name": "coco_val2017", "image_ids_sha256": sha256_json(image_ids)}], seeds=[SPLIT_SEED, BOOTSTRAP["seed"]],
        model={a: inference[a]["weights"] for a in arms}, thresholds={"live_conf": coco.LIVE["conf"], "iou_match": 0.5},
        split_access=access, started=started, finished=_now()))
    return run.path


def render(out: dict) -> str:
    def p(v, digits=1):
        return "—" if v is None else f"{100 * v:.{digits}f}%"
    lines = ["# X3: stronger detectors at the live operating point (COCO val2017, 27 primary classes)", "",
             "Development evidence on a public benchmark; latency is the Codespace CPU, not the M2.", "",
             f"A0 reproduces X1 Stage A bitwise: {'yes' if out['a0_reproduces_x1'] else 'NO'}. "
             f"Target precision (A0 at 0.55, half A): {p(out['target_precision_half_a'])}.", "",
             "| Arm | Weights | mAP (published) | Live P / R | Live confusion / 1000 img | Matched t | Half-B R gain (CI) | "
             "Confusion-share rise (CI) | Latency ratio | Shortlisted |", "|---|---|---|---|---|---|---|---|---|---|"]
    for arm, r in out["arms"].items():
        live, m, g = r["live_setting_all_images"], r["matched"], out["gates"].get(arm)
        boot = m.get("bootstrap") or {}
        gain = "baseline" if arm == BASELINE else (
            "—" if m.get("recall_gain_points") is None else
            f"{m['recall_gain_points']:+.1f} ({boot['recall_gain_points_ci95'][0]:+.1f}, {boot['recall_gain_points_ci95'][1]:+.1f})")
        rise = "—" if arm == BASELINE or m.get("confusion_share_rise_points") is None else (
            f"{m['confusion_share_rise_points']:+.2f} ({boot['confusion_share_rise_points_ci95'][0]:+.2f}, "
            f"{boot['confusion_share_rise_points_ci95'][1]:+.2f})")
        ratio = "1.00" if g is None else f"{g['latency_ratio']:.2f}"
        listed = "—" if g is None else ("yes" if g["shortlisted"] else "no")
        lines.append(f"| {arm} | {ARMS[arm]['weights']} | {r['map50_95']:.2f} ({r['published_map']}) | "
                     f"{p(live['precision'])} / {p(live['recall'])} | {live['confusion_per_1000_images']:.1f} | "
                     f"{m.get('threshold')} | {gain} | {rise} | {ratio} | {listed} |")
    lines += ["", "| Arm | G0 valid | G1 recall | G2 confusion | G3 cost |", "|---|---|---|---|---|"]
    for arm, g in out["gates"].items():
        lines.append(f"| {arm} | {'PASS' if g['G0'] else 'FAIL'} | {'PASS' if g['G1'] else 'FAIL'} | "
                     f"{'PASS' if g['G2'] else 'FAIL'} | {'PASS' if g['G3'] else 'FAIL'} |")
    lines += ["", "Recall by size at the matched threshold, half B (small / medium / large):", ""]
    for arm, r in out["arms"].items():
        hb = r["matched"].get("half_b")
        if hb:
            lines.append(f"- {arm}: {p(hb['recall_small'])} / {p(hb['recall_medium'])} / {p(hb['recall_large'])}")
    lines += ["", f"Shortlist for SS-D1 development: {', '.join(out['shortlist']) or 'none'}."]
    return "\n".join(lines) + "\n"
