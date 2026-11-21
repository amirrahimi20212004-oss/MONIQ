"""Uncertainty signals for one region.

- calibrated confidence: the highest *calibrated* score for the top label.
  Teachers are not assumed independent, so scores are never multiplied
  together (no noisy-OR). Uncalibrated teachers contribute no confidence.
- class ambiguity: normalised entropy of the label votes, plus contradiction.
- spatial uncertainty: 1 - mean pairwise IoU of member boxes.
- existence disagreement: weighted share of teachers that saw nothing there.
- novelty / out-of-distribution: region found only by class-agnostic teachers;
  image statistics far from the training images (z-score).
- temporal instability: the label changes against the previous frame of the
  same session. Persistence is never treated as correctness (directive §11):
  stability lowers no uncertainty, instability raises it.
- difficulty tags: low light, over-exposure, blur, small, occluded.
"""

from __future__ import annotations

import math
from typing import Optional

from second_sight_lab.schema import ioa, iou

from ..store import Store
from .consensus import disagreement


def quality_reference(store: Store) -> Optional[dict]:
    rows = store.all("SELECT quality FROM items WHERE role = 'train'")
    if len(rows) < 10:
        return None
    ref = {}
    for key, transform in (("laplacian_var", lambda v: math.log1p(max(v, 0.0))), ("mean", float), ("contrast", float)):
        vals = [transform(r["quality"][key]) for r in rows]
        mean = sum(vals) / len(vals)
        std = math.sqrt(sum((v - mean) ** 2 for v in vals) / len(vals)) or 1e-6
        ref[key] = (mean, std)
    return ref


def image_ood(quality: dict, ref: Optional[dict], z_limit: float) -> tuple:
    if ref is None:
        return False, None
    values = {"laplacian_var": math.log1p(max(quality["laplacian_var"], 0.0)), "mean": quality["mean"],
              "contrast": quality["contrast"]}
    z = max(abs(values[k] - ref[k][0]) / ref[k][1] for k in ref)
    return z > z_limit, round(z, 4)


def combined_confidence(summary: dict) -> tuple:
    if summary["top_label"] is None:
        return None, False
    calibrated = [m["score"] for m in summary["members"] if m["label"] == summary["top_label"] and m["calibrated"]]
    return (max(calibrated), True) if calibrated else (None, False)


def temporal_instability(box: list, top_label: Optional[str], previous: Optional[list]) -> Optional[float]:
    """1.0 label flip, 0.5 no counterpart in the previous frame, 0.0 same label; None without a previous frame."""
    if previous is None:
        return None
    best, best_iou = None, 0.3
    for region in previous:
        overlap = iou(tuple(box), tuple(region["box"]))
        if overlap >= best_iou:
            best, best_iou = region, overlap
    if best is None:
        return 0.5
    return 0.0 if best.get("top_label") == top_label else 1.0


def signals(summary: dict, *, item: dict, all_boxes: list, previous: Optional[list], quality_ref: Optional[dict],
            cfg: dict) -> dict:
    u = cfg["uncertainty"]
    box = summary["box"]
    area = (box[2] - box[0]) * (box[3] - box[1])
    confidence, calibrated = combined_confidence(summary)
    occluded = any(other is not box and other != box and ioa(tuple(box), tuple(other)) > 0.3 for other in all_boxes)
    ood, z = image_ood(item["quality"], quality_ref, u["ood_quality_z"])
    instability = temporal_instability(box, summary["top_label"], previous)
    tags = list(item["environment"].get("quality_tags", []))
    if area < u["small_object_px"]:
        tags.append("small")
    if occluded:
        tags.append("occluded")
    novelty = 1.0 if summary["agnostic_only"] else (0.5 if summary["single_teacher"] and not summary["named_teachers"] else 0.0)
    return {
        "confidence": None if confidence is None else round(confidence, 6),
        "calibrated": calibrated,
        "class_ambiguity": round(max(summary["label_entropy"], 0.75 if summary["contradiction"] else 0.0), 6),
        "spatial_uncertainty": None if summary["mean_pair_iou"] is None else round(1.0 - summary["mean_pair_iou"], 6),
        "existence_disagreement": round(1.0 - summary["existence_agreement"], 6),
        "disagreement": disagreement(summary),
        "novelty": novelty,
        "ood_image": bool(ood),
        "quality_z": z,
        "temporal_instability": instability,
        "area_px": round(area, 2),
        "difficulty_tags": sorted(set(tags)),
    }
