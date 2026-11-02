"""Detector scoring: one-to-one matching, AP, operating point, confusion, calibration.

Matching (per frame, per class, COCO-style greedy):
  predictions in descending score order (ties: original order) each claim
  the unmatched, non-ignored ground truth of the same class with the highest
  IoU >= threshold (equal IoU: the later ground truth, as pycocotools does).
  A prediction that matches nothing
  but lies inside an ignore region of its class (IoA >= threshold) is
  ignored: neither true nor false positive. Everything else is a false
  positive. Ignored ground truth never counts as a miss.

AP is the COCO 101-point interpolated average precision over COCO's exact
IoU thresholds (np.linspace(0.5, 0.95, 10); its 0.90 is 0.8999999999999999).
Classes with no non-ignored ground truth have no AP (reported as None, not 0).
Validated against pycocotools 2.0.11 (SS-003A) for area range "all" with no
detection limit. COCO area ranges and maxDets are not implemented here.

Frames with `annotated=False` are skipped and counted; their predictions are
not scored, because absence of labels is not evidence of absence of objects.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from typing import Iterable, Optional

import numpy as np

from .assignment import maximise
from .errors import ScoringError
from .schema import Frame, ioa, iou

IGNORE_ANY_CLASS = "*"
TP, FP, IGNORED = "tp", "fp", "ignored"
# Exactly pycocotools' Params.iouThrs (SS-003A discrepancy D2).
IOU_THRESHOLDS = tuple(float(t) for t in np.linspace(0.5, 0.95, 10))


@dataclass(frozen=True)
class MatchedPrediction:
    frame_id: str
    index: int
    label: str
    score: float
    outcome: str  # tp | fp | ignored
    gt_index: Optional[int]
    iou: float


def match_frame(frame: Frame, iou_threshold: float = 0.5) -> list[MatchedPrediction]:
    if not 0.0 < iou_threshold <= 1.0:
        raise ScoringError(f"IoU threshold out of range: {iou_threshold}")
    results: list[MatchedPrediction] = []
    by_class: dict[str, list[int]] = defaultdict(list)
    for i, p in enumerate(frame.predictions):
        by_class[p.label].append(i)
    for label, indices in by_class.items():
        order = sorted(indices, key=lambda i: (-frame.predictions[i].score, i))
        candidates = [
            g for g, gt in enumerate(frame.ground_truth)
            if gt.label == label and not gt.ignore
        ]
        regions = [
            gt for gt in frame.ground_truth
            if gt.ignore and gt.label in (label, IGNORE_ANY_CLASS)
        ]
        taken: set[int] = set()
        for i in order:
            pred = frame.predictions[i]
            best, best_iou = None, iou_threshold
            for g in candidates:
                if g in taken:
                    continue
                overlap = iou(pred.box, frame.ground_truth[g].box)
                # ">=" lets a later equal-IoU ground truth win, as in
                # pycocotools (SS-003A discrepancy D1).
                if overlap >= best_iou:
                    best, best_iou = g, overlap
            if best is not None:
                taken.add(best)
                results.append(MatchedPrediction(frame.frame_id, i, label, pred.score, TP, best, best_iou))
            elif any(ioa(pred.box, r.box) >= iou_threshold for r in regions):
                results.append(MatchedPrediction(frame.frame_id, i, label, pred.score, IGNORED, None, 0.0))
            else:
                results.append(MatchedPrediction(frame.frame_id, i, label, pred.score, FP, None, 0.0))
    results.sort(key=lambda m: m.index)
    return results


def average_precision(outcomes: list[tuple[float, bool]], positives: int) -> Optional[float]:
    """COCO 101-point AP from (score, is_tp) pairs; None when no positives."""
    if positives < 0:
        raise ScoringError("negative positive count")
    if positives == 0:
        return None
    ordered = sorted(enumerate(outcomes), key=lambda e: (-e[1][0], e[0]))
    tp = np.cumsum([1 if o[1][1] else 0 for o in ordered], dtype=np.float64)
    fp = np.cumsum([0 if o[1][1] else 1 for o in ordered], dtype=np.float64)
    if tp.size and tp[-1] > positives:
        raise ScoringError("more true positives than ground truth")
    recall = tp / positives if tp.size else np.array([])
    precision = tp / np.maximum(tp + fp, np.finfo(np.float64).eps) if tp.size else np.array([])
    # Precision envelope: max precision at any recall >= r.
    for k in range(precision.size - 2, -1, -1):
        precision[k] = max(precision[k], precision[k + 1])
    total = 0.0
    for r in np.linspace(0.0, 1.0, 101):
        k = int(np.searchsorted(recall, r, side="left"))
        total += precision[k] if k < precision.size else 0.0
    return total / 101.0


def _scored_frames(frames: Iterable[Frame]) -> tuple[list[Frame], int]:
    scored, skipped = [], 0
    seen: set[str] = set()
    for frame in frames:
        if frame.frame_id in seen:
            raise ScoringError(f"duplicate frame id {frame.frame_id}")
        seen.add(frame.frame_id)
        if frame.annotated:
            scored.append(frame)
        else:
            skipped += 1
    return scored, skipped


def evaluate_detection(
    frames: Iterable[Frame],
    *,
    operating_threshold: float,
    iou_thresholds: tuple[float, ...] = IOU_THRESHOLDS,
    calibration_bins: int = 10,
) -> dict:
    """Full detector report. `operating_threshold` uses strict '>' like Ultralytics."""
    scored, skipped = _scored_frames(frames)
    if not scored:
        raise ScoringError("no annotated frames to score")
    labels = sorted(
        {gt.label for f in scored for gt in f.ground_truth if not gt.ignore and gt.label != IGNORE_ANY_CLASS}
        | {p.label for f in scored for p in f.predictions}
    )
    positives = defaultdict(int)
    for f in scored:
        for gt in f.ground_truth:
            if not gt.ignore:
                positives[gt.label] += 1

    per_threshold: dict[float, list[MatchedPrediction]] = {
        t: [m for f in scored for m in match_frame(f, t)] for t in iou_thresholds
    }
    if 0.5 not in per_threshold:
        per_threshold[0.5] = [m for f in scored for m in match_frame(f, 0.5)]
    at50 = per_threshold[0.5]

    per_class = {}
    for label in labels:
        ap_by_t = {}
        for t in iou_thresholds:
            outcomes = [(m.score, m.outcome == TP) for m in per_threshold[t]
                        if m.label == label and m.outcome != IGNORED]
            ap_by_t[t] = average_precision(outcomes, positives[label])
        operating = [m for m in at50 if m.label == label and m.score > operating_threshold]
        tp = sum(m.outcome == TP for m in operating)
        fp = sum(m.outcome == FP for m in operating)
        n = positives[label]
        defined = [v for v in ap_by_t.values() if v is not None]
        per_class[label] = {
            "ground_truth": n,
            "ap50": ap_by_t.get(0.5),
            "ap50_95": (sum(defined) / len(defined)) if len(defined) == len(ap_by_t) and defined else None,
            "operating_point": {
                "threshold": operating_threshold,
                "tp": tp, "fp": fp, "fn": n - tp,
                "precision": tp / (tp + fp) if tp + fp else None,
                "recall": tp / n if n else None,
            },
        }

    with_ap = [c for c in per_class.values() if c["ap50"] is not None]
    summary = {
        "frames_scored": len(scored),
        "frames_skipped_unannotated": skipped,
        "classes_with_ground_truth": len(with_ap),
        "map50": float(np.mean([c["ap50"] for c in with_ap])) if with_ap else None,
        "map50_95": (
            float(np.mean([c["ap50_95"] for c in with_ap]))
            if with_ap and all(c["ap50_95"] is not None for c in with_ap) else None
        ),
        "ignored_predictions": sum(m.outcome == IGNORED for m in at50),
    }
    return {
        "summary": summary,
        "per_class": per_class,
        "confusion": confusion_matrix(scored, operating_threshold),
        "calibration": calibration(at50, calibration_bins),
    }


def confusion_matrix(frames: list[Frame], threshold: float, iou_threshold: float = 0.5) -> dict:
    """Class-agnostic optimal matching at the operating threshold.

    Cells are (ground-truth label -> predicted label). 'background' rows are
    false detections; 'background' columns are missed objects. Predictions
    inside ignore regions are excluded.
    """
    cells: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    for f in frames:
        preds = [p for p in f.predictions if p.score > threshold]
        gts = [g for g in f.ground_truth if not g.ignore]
        regions = [g for g in f.ground_truth if g.ignore]
        score = np.zeros((len(gts), len(preds)))
        for a, g in enumerate(gts):
            for b, p in enumerate(preds):
                o = iou(g.box, p.box)
                if o >= iou_threshold:
                    score[a, b] = o
        pairs, _ = maximise(score)
        used_g = {a for a, _ in pairs}
        used_p = {b for _, b in pairs}
        for a, b in pairs:
            cells[gts[a].label][preds[b].label] += 1
        for a, g in enumerate(gts):
            if a not in used_g:
                cells[g.label]["background"] += 1
        for b, p in enumerate(preds):
            if b in used_p:
                continue
            if any(r.label in (p.label, IGNORE_ANY_CLASS) and ioa(p.box, r.box) >= iou_threshold for r in regions):
                continue
            cells["background"][p.label] += 1
    return {"threshold": threshold, "cells": {k: dict(v) for k, v in sorted(cells.items())}}


def calibration(matched: list[MatchedPrediction], bins: int) -> dict:
    """Reliability of scores as P(true positive at IoU 0.5); ignored excluded."""
    if bins < 1:
        raise ScoringError("calibration needs at least one bin")
    usable = [m for m in matched if m.outcome != IGNORED]
    rows = []
    ece = 0.0
    for k in range(bins):
        lo, hi = k / bins, (k + 1) / bins
        members = [m for m in usable if lo <= m.score < hi or (k == bins - 1 and m.score == 1.0)]
        if not members:
            rows.append({"bin": [lo, hi], "count": 0, "mean_score": None, "tp_rate": None})
            continue
        mean_score = sum(m.score for m in members) / len(members)
        tp_rate = sum(m.outcome == TP for m in members) / len(members)
        ece += len(members) / len(usable) * abs(tp_rate - mean_score)
        rows.append({"bin": [lo, hi], "count": len(members), "mean_score": mean_score, "tp_rate": tp_rate})
    return {"bins": rows, "ece": ece if usable else None, "predictions": len(usable)}
