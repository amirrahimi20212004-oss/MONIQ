"""Risk-based routing (directive §4D). Thresholds are experimental parameters.

Categories describe the evidence band; actions describe what happens:

| category | action        | condition |
|----------|---------------|-----------|
| high     | pseudo_label  | HIGH-eligible, train item, approved unexpired certificate for (label, room, lighting) and this teacher set |
| high     | review        | HIGH-eligible but no certificate, or a calibration item (never pseudo-labelled) |
| medium   | review        | calibrated confidence >= medium threshold, or uncalibrated with a non-trivial raw score |
| low      | quarantine    | below the medium threshold (kept, never deleted, can be audited) |
| unknown  | discovery     | no named teacher, or only class-agnostic support: an unknown-object discovery |

With no approved certificate (the default), nothing is ever pseudo-labelled.
"""

from __future__ import annotations

from typing import Optional


def high_eligible(sig: dict, cfg: dict) -> tuple:
    d = cfg["decision"]
    reasons = []
    if sig["confidence"] is None:
        reasons.append("uncalibrated")
    elif sig["confidence"] < d["high_min_calibrated"]:
        reasons.append("confidence_below_high")
    if sig["n_teachers"] < d["min_teachers_for_high"]:
        reasons.append("too_few_teachers")
    if sig["contradiction"]:
        reasons.append("contradiction")
    if sig["class_ambiguity"] >= 0.5:
        reasons.append("class_ambiguity")
    if sig["ood_image"]:
        reasons.append("ood_image")
    if sig["temporal_instability"] == 1.0:
        reasons.append("label_flip")
    return not reasons, reasons


def route(sig: dict, *, top_label: Optional[str], item_role: str, certificate: Optional[dict], cfg: dict) -> dict:
    d = cfg["decision"]
    if top_label is None and d["unknown_if_only_class_agnostic"]:
        return {"category": "unknown", "action": "discovery", "reasons": ["no_named_teacher"], "certificate_id": None}
    if sig["novelty"] >= 1.0:
        return {"category": "unknown", "action": "discovery", "reasons": ["class_agnostic_only"], "certificate_id": None}
    eligible, why = high_eligible(sig, cfg)
    if eligible:
        if item_role != "train":
            return {"category": "high", "action": "review", "reasons": ["calibration_item_never_pseudo_labelled"],
                    "certificate_id": None}
        if certificate is None:
            return {"category": "high", "action": "review", "reasons": ["no_approved_certificate"],
                    "certificate_id": None}
        return {"category": "high", "action": "pseudo_label", "reasons": ["certificate:" + certificate["cert_id"]],
                "certificate_id": certificate["cert_id"]}
    if sig["confidence"] is None:
        raw = sig.get("max_raw_score", 0.0)
        if raw >= d["medium_min_calibrated"]:
            return {"category": "medium", "action": "review", "reasons": why, "certificate_id": None}
        return {"category": "low", "action": "quarantine", "reasons": why + ["uncalibrated_low_raw"],
                "certificate_id": None}
    if sig["confidence"] >= d["medium_min_calibrated"]:
        return {"category": "medium", "action": "review", "reasons": why, "certificate_id": None}
    return {"category": "low", "action": "quarantine", "reasons": why, "certificate_id": None}
