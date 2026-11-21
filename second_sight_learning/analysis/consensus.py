"""Cross-teacher consensus: regions, votes and disagreement for one image.

Proposals are grouped greedily (highest score first; ties broken by teacher
and proposal id, so the result is deterministic). A proposal joins the region
whose box it overlaps most at IoU >= match_iou, provided that region has no
proposal from the same teacher yet; otherwise it opens a new region.

Agreement is not verification. Votes from additional teachers of the *same
family* (shared training ancestry) count `same_family_weight`, and nothing
here can make a label authoritative.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Optional

from second_sight_lab.schema import iou


@dataclass
class Region:
    members: list = field(default_factory=list)   # proposal dicts (with "score": calibrated or raw)

    @property
    def box(self) -> list:
        weights = [max(m["score"], 1e-6) for m in self.members]
        total = sum(weights)
        return [round(sum(w * m["box"][k] for w, m in zip(weights, self.members)) / total, 3) for k in range(4)]

    @property
    def teachers(self) -> set:
        return {m["teacher_id"] for m in self.members}


def _family_weights(members: list, same_family_weight: float) -> dict:
    """Weight per member: the first (highest scoring) member of each family counts 1, others count less."""
    weights, seen = {}, set()
    for m in sorted(members, key=lambda m: (-m["score"], m["teacher_id"])):
        weights[m["proposal_id"]] = 1.0 if m["family"] not in seen else same_family_weight
        seen.add(m["family"])
    return weights


def group(proposals: list, match_iou: float) -> list:
    order = sorted(proposals, key=lambda p: (-p["score"], p["teacher_id"], p["proposal_id"]))
    regions: list[Region] = []
    for p in order:
        best, best_iou = None, 0.0
        for region in regions:
            if p["teacher_id"] in region.teachers:
                continue
            overlap = iou(tuple(p["box"]), tuple(region.box))
            if overlap >= match_iou and overlap > best_iou:
                best, best_iou = region, overlap
        if best is None:
            regions.append(Region([p]))
        else:
            best.members.append(p)
    return regions


def summarise(region: Region, ran: dict, cfg: dict) -> dict:
    """Votes, agreement and disagreement measures for one region.

    `ran` maps every teacher that processed the image to its family and whether
    it is class-agnostic, so "teacher X saw nothing here" is measurable.
    """
    c = cfg["consensus"]
    members = region.members
    weights = _family_weights(members, c["same_family_weight"])
    named = [m for m in members if m["label"] is not None]
    votes: dict = {}
    for m in named:
        votes[m["label"]] = votes.get(m["label"], 0.0) + weights[m["proposal_id"]] * m["score"]
    ranked = sorted(votes.items(), key=lambda kv: (-kv[1], kv[0]))
    top_label = ranked[0][0] if ranked else None
    total_vote = sum(votes.values())
    if len(ranked) >= 2 and total_vote > 0:
        probs = [v / total_vote for _, v in ranked]
        entropy = -sum(p * math.log(p) for p in probs if p > 0) / math.log(len(probs))
        margin = (ranked[0][1] - ranked[1][1]) / total_vote
    else:
        entropy, margin = 0.0, 1.0 if ranked else 0.0
    strong = {}
    for m in named:
        if m["raw_score"] >= c["contradiction_score"]:
            strong.setdefault(m["label"], set()).add(m["teacher_id"])
    contradiction = len(strong) >= 2 and len(set().union(*strong.values())) >= 2
    boxes = [m["box"] for m in members]
    pairwise = [iou(tuple(a), tuple(b)) for i, a in enumerate(boxes) for b in boxes[i + 1:]]
    mean_pair_iou = sum(pairwise) / len(pairwise) if pairwise else None
    present_w = sum(weights.values())
    families_ran: dict = {}
    for teacher, info in ran.items():
        families_ran.setdefault(info["family"], []).append(teacher)
    possible_w = sum(1.0 + c["same_family_weight"] * (len(t) - 1) for t in families_ran.values()) or 1.0
    named_ran = [t for t, info in ran.items() if not info["class_agnostic"]]
    silent = sorted(t for t in ran if t not in region.teachers)
    return {
        "box": region.box,
        "members": [{"proposal_id": m["proposal_id"], "teacher_id": m["teacher_id"], "family": m["family"],
                     "label": m["label"], "raw_score": m["raw_score"], "score": round(m["score"], 6),
                     "calibrated": m.get("calibrated", False), "calib_id": m.get("calib_id")} for m in members],
        "votes": {k: round(v, 6) for k, v in ranked},
        "top_label": top_label,
        "label_entropy": round(entropy, 6),
        "label_margin": round(margin, 6),
        "n_teachers": len(region.teachers),
        "n_families": len({m["family"] for m in members}),
        "named_teachers": sorted({m["teacher_id"] for m in named}),
        "agnostic_support": sorted({m["teacher_id"] for m in members if m["label"] is None}),
        "silent_teachers": silent,
        "silent_named_teachers": sorted(t for t in silent if t in named_ran),
        "single_teacher": len(region.teachers) == 1,
        "agnostic_only": not named and bool(members),
        "contradiction": contradiction,
        "mean_pair_iou": None if mean_pair_iou is None else round(mean_pair_iou, 6),
        "existence_agreement": round(min(1.0, present_w / possible_w), 6),
    }


def consensus(proposals: list, ran: dict, cfg: dict) -> list:
    regions = group(proposals, cfg["consensus"]["match_iou"])
    return [summarise(r, ran, cfg) for r in regions]


def disagreement(summary: dict) -> float:
    """One number in [0, 1]: existence, class and spatial disagreement, the largest wins."""
    existence = 1.0 - summary["existence_agreement"]
    spatial = 0.0 if summary["mean_pair_iou"] is None else 1.0 - summary["mean_pair_iou"]
    klass = summary["label_entropy"] if len(summary["votes"]) > 1 else 0.0
    if summary["contradiction"]:
        klass = max(klass, 0.75)
    return round(max(existence, klass, spatial), 6)


def best_match(box: list, others: list, threshold: float) -> Optional[int]:
    """Index of the box in `others` with the highest IoU >= threshold."""
    best, best_iou = None, threshold
    for i, other in enumerate(others):
        overlap = iou(tuple(box), tuple(other))
        if overlap >= best_iou:
            best, best_iou = i, overlap
    return best
