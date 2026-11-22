"""Non-inferiority gates: candidate against the approved model (directive §9).

A better average never suffices. Every check below must pass; the paired
checks use `second_sight_lab.stats.paired_bootstrap` over recording sessions
(the independent units) and require the lower bound of (candidate - approved)
to stay above -margin. Too few units is a failure, not a pass.

Checks: overall recall and precision; recall of each critical class and of
small objects and retained classes; false positives per image; ECE; latency
and memory ratios; and an optional minimum F1 gain. Passing leads only to
`awaiting_approval`; a human approves any promotion.
"""

from __future__ import annotations

from typing import Optional

from second_sight_lab.errors import ScoringError
from second_sight_lab.stats import paired_bootstrap


def _paired(a_units: dict, b_units: dict, num: int, den: str, cfg: dict, margin: float, name: str) -> dict:
    """num/den select fields from per-session [tp, fp, gt] rows. den: 'gt' (recall) or 'pred' (precision)."""
    common = sorted(set(a_units) & set(b_units))
    def pair(row):
        tp, fp, gt = row
        return (tp, gt) if den == "gt" else (tp, tp + fp)
    a = {u: pair(a_units[u]) for u in common}
    b = {u: pair(b_units[u]) for u in common}
    usable = [u for u in common if a[u][1] > 0 and b[u][1] > 0] if den == "pred" else [u for u in common if a[u][1] > 0]
    if len(usable) < cfg["min_eval_units"]:
        return {"check": name, "passed": False, "reason": f"insufficient units ({len(usable)} < {cfg['min_eval_units']})"}
    try:
        boot = paired_bootstrap({u: a[u] for u in usable}, {u: b[u] for u in usable}, seed=7,
                                resamples=cfg["bootstrap_resamples"], confidence=cfg["bootstrap_confidence"])
    except ScoringError as error:
        return {"check": name, "passed": False, "reason": f"bootstrap failed: {error}"}
    lower = boot["ci"][0]
    return {"check": name, "passed": lower >= -margin, "difference": boot["observed_difference"], "ci": boot["ci"],
            "margin": margin, "units": boot["units"]}


def _class_units(report: dict, label: str) -> dict:
    return {s: [m, 0, n] for s, (m, n) in report["class_units"].get(label, {}).items()}


def compare(candidate: dict, approved: Optional[dict], cfg: dict) -> dict:
    g = cfg["gates"]
    checks = []
    if candidate["overall"]["sessions"] < g["min_eval_units"]:
        checks.append({"check": "evaluation_size", "passed": False,
                       "reason": f"{candidate['overall']['sessions']} sessions < {g['min_eval_units']}"})
    if approved is None:
        checks.append({"check": "baseline", "passed": True, "reason": "no approved model yet: first approval is "
                       "a human decision on absolute evidence"})
        verdict = "awaiting_approval" if all(c["passed"] for c in checks) else "rejected"
        return {"verdict": verdict, "checks": checks}
    if approved["snapshot_id"] != candidate["snapshot_id"]:
        return {"verdict": "rejected", "checks": [{"check": "same_snapshot", "passed": False,
                                                   "reason": "candidate and approved model were scored on different data"}]}
    cu, au = candidate["units"], approved["units"]
    checks.append(_paired(au, cu, 0, "gt", g, g["per_class_recall_margin"], "overall_recall"))
    checks.append(_paired(au, cu, 0, "pred", g, g["per_class_precision_margin"], "overall_precision"))
    for label in g["critical_classes"]:
        checks.append(_paired(_class_units(approved, label), _class_units(candidate, label), 0, "gt", g,
                              g["per_class_recall_margin"], f"critical_recall:{label}"))
    for key, margin in (("small", g["small_object_recall_margin"]), ("retained", g["retained_class_recall_margin"])):
        a = approved["recall_slices"].get(key, {}).get("recall")
        c = candidate["recall_slices"].get(key, {}).get("recall")
        if a is not None and c is not None:
            checks.append({"check": f"{key}_recall", "passed": c - a >= -margin, "difference": c - a, "margin": margin})
    if candidate["retained_classes"]:
        for label in candidate["retained_classes"]:
            a = approved["recall_slices"].get(f"class:{label}", {}).get("recall")
            c = candidate["recall_slices"].get(f"class:{label}", {}).get("recall")
            if a is not None and c is not None and c - a < -g["retained_class_recall_margin"]:
                checks.append({"check": f"forgetting:{label}", "passed": False, "difference": c - a})
    d_fp = candidate["overall"]["fp_per_image"] - approved["overall"]["fp_per_image"]
    checks.append({"check": "fp_per_image", "passed": d_fp <= g["fp_per_image_margin"], "difference": d_fp})
    ce, ae = candidate["overall"]["ece"], approved["overall"]["ece"]
    if ce is not None and ae is not None:
        checks.append({"check": "ece", "passed": ce - ae <= g["ece_margin"], "difference": ce - ae})
    for key, limit in (("latency_median_s", g["latency_ratio_max"]), ("python_heap_peak_mb", g["memory_ratio_max"])):
        a, c = approved["resources"].get(key), candidate["resources"].get(key)
        if a and c:
            checks.append({"check": key, "passed": c / a <= limit, "ratio": c / a, "limit": limit})
    d_f1 = candidate["overall"]["f1"] - approved["overall"]["f1"]
    checks.append({"check": "f1_gain", "passed": d_f1 >= g["min_overall_f1_gain"], "difference": d_f1})
    verdict = "awaiting_approval" if all(c["passed"] for c in checks) else "rejected"
    return {"verdict": verdict, "checks": checks}
