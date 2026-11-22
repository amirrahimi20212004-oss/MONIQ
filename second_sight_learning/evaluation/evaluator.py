"""Evaluate a student on a blind, exhaustively annotated snapshot.

Scoring reuses `second_sight_lab.detection` (COCO matching and AP validated
against pycocotools 2.0.11 in SS-003A). Everything is computed on validation
or sealed snapshots only; training metrics are never reported as evaluation.

Reported: overall precision, recall and F1 at the operating threshold, mAP50,
per-class AP and operating point, false positives per image, ECE, recall
slices (small objects, occluded, per room, per lighting, per class, retained
classes), latency and Python heap peak, and per-session counts for paired
bootstrap comparisons (sessions are the independent units).
"""

from __future__ import annotations

import time
import tracemalloc
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from second_sight_lab.detection import TP, evaluate_detection, match_frame
from second_sight_lab.manifest import RunDirectory, build_manifest
from second_sight_lab.schema import Frame, GroundTruth, Prediction

from ..dataset.snapshot import load_manifest
from ..store import Store, new_id
from ..training.runs import load_student, model_artifact
from ..util import EngineError, GovernanceError, sha256_file

OPERATING_THRESHOLD = 0.5
SMALL_AREA = 32 * 32


def _lighting(tags: list) -> str:
    for tag in ("low_light", "overexposed", "motion_blur"):
        if tag in tags:
            return tag
    return "normal"


def score_predictions(snapshot: dict, predictions: dict, retained: Optional[set] = None) -> dict:
    """predictions: item_id -> [(label, box, score)]. Pure function (tested directly)."""
    frames, meta = [], {}
    for it in snapshot["items"]:
        gts = tuple(GroundTruth(o["label"], tuple(o["box"])) for o in it["objects"])
        preds = tuple(Prediction(lab, tuple(box), float(sc)) for lab, box, sc in predictions.get(it["item_id"], []))
        frames.append(Frame(it["item_id"], gts, preds))
        meta[it["item_id"]] = it
    if not frames:
        raise EngineError("snapshot has no evaluable items")
    report = evaluate_detection(frames, operating_threshold=OPERATING_THRESHOLD)
    slices: dict = defaultdict(lambda: [0, 0])     # slice -> [matched, total]
    sessions: dict = defaultdict(lambda: {"tp": 0, "fp": 0, "gt": 0})
    per_class_sessions: dict = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    fp_total = 0
    for frame in frames:
        it = meta[frame.frame_id]
        kept = Frame(frame.frame_id, frame.ground_truth,
                     tuple(p for p in frame.predictions if p.score > OPERATING_THRESHOLD))
        matched = match_frame(kept, 0.5)
        hit = {m.gt_index for m in matched if m.outcome == TP}
        fp = sum(m.outcome != TP for m in matched)
        fp_total += fp
        sess = sessions[it["session_id"]]
        sess["tp"] += len(hit)
        sess["fp"] += fp
        sess["gt"] += len(frame.ground_truth)
        light = _lighting(it["environment"].get("quality_tags", []))
        for k, gt in enumerate(frame.ground_truth):
            obj = it["objects"][k]
            area = (gt.box[2] - gt.box[0]) * (gt.box[3] - gt.box[1])
            keys = ["all", f"class:{gt.label}", f"room:{it['environment'].get('room', 'unknown')}", f"lighting:{light}"]
            if area < SMALL_AREA:
                keys.append("small")
            if obj.get("flags", {}).get("occluded"):
                keys.append("occluded")
            if retained and gt.label in retained:
                keys.append("retained")
            for key in keys:
                slices[key][0] += k in hit
                slices[key][1] += 1
            per_class_sessions[gt.label][it["session_id"]][0] += k in hit
            per_class_sessions[gt.label][it["session_id"]][1] += 1
    tp = sum(s["tp"] for s in sessions.values())
    fp = sum(s["fp"] for s in sessions.values())
    gt = sum(s["gt"] for s in sessions.values())
    precision = tp / (tp + fp) if tp + fp else None
    recall = tp / gt if gt else None
    f1 = (2 * precision * recall / (precision + recall)) if precision and recall else 0.0
    return {
        "overall": {"precision": precision, "recall": recall, "f1": f1, "map50": report["summary"]["map50"],
                    "fp_per_image": fp_total / len(frames), "ece": report["calibration"]["ece"],
                    "images": len(frames), "objects": gt, "sessions": len(sessions)},
        "per_class": report["per_class"],
        "recall_slices": {k: {"recall": (v[0] / v[1]) if v[1] else None, "objects": v[1]} for k, v in sorted(slices.items())},
        "units": {s: [v["tp"], v["fp"], v["gt"]] for s, v in sorted(sessions.items())},
        "class_units": {c: {s: v for s, v in sorted(u.items())} for c, u in sorted(per_class_sessions.items())},
    }


def predict_snapshot(store: Store, model_id: str, snapshot: dict) -> tuple:
    student = load_student(store, model_id)
    predictions, times = {}, []
    tracemalloc.start()
    try:
        for it in snapshot["items"]:
            t0 = time.perf_counter()
            predictions[it["item_id"]] = student.predict(it["path"])
            times.append(time.perf_counter() - t0)
        _, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    times.sort()
    resources = {"latency_median_s": times[len(times) // 2] if times else None,
                 "latency_p95_s": times[min(len(times) - 1, int(0.95 * len(times)))] if times else None,
                 "python_heap_peak_mb": round(peak / 2**20, 3),
                 "note": "reference student on this machine; not runtime hardware evidence"}
    return predictions, resources


def evaluate(store: Store, cfg: dict, home: Path, model_id: str, snapshot_id: str,
             access: Optional[dict] = None) -> dict:
    snapshot = load_manifest(store, snapshot_id)
    if snapshot["purpose"] not in ("validation", "sealed"):
        raise GovernanceError("models are evaluated only on validation or sealed snapshots, never on training data")
    if snapshot["purpose"] == "sealed" and not (access and access.get("purpose") == "holdout_final"):
        raise GovernanceError("sealed evaluation needs a logged holdout_final access entry")
    model = model_artifact(store, model_id)
    retained = set()
    if model["parent_model_id"]:
        retained = set(store.one("SELECT details FROM models WHERE model_id = ?",
                                 (model["parent_model_id"],))["details"].get("classes", []))
    predictions, resources = predict_snapshot(store, model_id, snapshot)
    report = score_predictions(snapshot, predictions, retained)
    uses = store.scalar("SELECT COUNT(*) FROM evaluations WHERE snapshot_id = ?", (snapshot_id,)) or 0
    report.update({"model_id": model_id, "model_sha256": model["sha256"], "snapshot_id": snapshot_id,
                   "role": snapshot["purpose"], "resources": resources, "retained_classes": sorted(retained),
                   "evidence": "independent evaluation on blind, exhaustive human annotation" +
                               (" (SYNTHETIC world: engineering evidence only)"
                                if model["kind"] == "reference-nearest-centroid" else ""),
                   "validation_uses_before": uses,
                   "validation_reuse_warning": snapshot["purpose"] == "validation"
                   and uses >= cfg["gates"]["validation_reuse_warning"]})
    started = datetime.now(timezone.utc).isoformat()
    run = RunDirectory("evaluate", {"model": model_id, "snapshot": snapshot_id}, results_dir=Path(home) / "evaluations")
    path = run.write_json("report.json", report)
    run.finalise(build_manifest(experiment="ss-learning-evaluate", config={"model": model_id, "snapshot": snapshot_id},
                                datasets=[snapshot_id], seeds=[], split_access=[access] if access else [],
                                started=started, finished=datetime.now(timezone.utc).isoformat()))
    eval_id = new_id("eval")
    store.insert("evaluations", {"eval_id": eval_id, "model_id": model_id, "baseline_id": None, "snapshot_id": snapshot_id,
                                 "role": snapshot["purpose"], "report_path": str(path),
                                 "report_sha256": sha256_file(path), "verdict": "measured", "access": access,
                                 "created_utc": store.clock.iso()})
    return {**report, "eval_id": eval_id, "report_path": str(path)}
