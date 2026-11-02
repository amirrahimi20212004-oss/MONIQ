"""Human-readable report. Every section states what kind of evidence it is."""

from __future__ import annotations


def _fmt(value) -> str:
    if value is None:
        return "n/a"
    if isinstance(value, float):
        return f"{value:.3f}"
    return str(value)


def render_report(metrics: dict) -> str:
    s = metrics["sections"]
    det = s["detector_quality"]["result"]
    trk = s["tracking_quality"]["result"]
    mem = s["temporal_memory"]["result"]
    lines = [
        f"# Evaluation report: {metrics['experiment']}",
        "",
        "> Phase 0. All inputs are hand-constructed fixtures or synthetic streams.",
        "> **No real-world accuracy is established by this report.**",
        "",
        "## 1. Detector quality",
        f"Source: {s['detector_quality']['source']}. Evidence: {s['detector_quality']['evidence_type']}.",
        f"Fixture check: {s['detector_quality']['fixture_check']['checks']} hand-calculated values, all match.",
        "",
        f"- Frames scored: {det['summary']['frames_scored']} (skipped unannotated: {det['summary']['frames_skipped_unannotated']})",
        f"- mAP@0.5: {_fmt(det['summary']['map50'])}, mAP@0.5:0.95: {_fmt(det['summary']['map50_95'])}",
        f"- Calibration ECE: {_fmt(det['calibration']['ece'])}",
        "",
        "| Class | GT | AP50 | TP | FP | FN | Precision | Recall |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for label, c in det["per_class"].items():
        op = c["operating_point"]
        lines.append(f"| {label} | {c['ground_truth']} | {_fmt(c['ap50'])} | {op['tp']} | {op['fp']} | "
                     f"{op['fn']} | {_fmt(op['precision'])} | {_fmt(op['recall'])} |")
    lines += ["", f"Operating threshold: score > {det['per_class'][next(iter(det['per_class']))]['operating_point']['threshold']}.",
              "", "Confusion (ground truth -> predicted):", ""]
    for gt, row in det["confusion"]["cells"].items():
        lines.append(f"- {gt}: " + ", ".join(f"{p} {n}" for p, n in row.items()))
    c = trk["clear"]
    i = trk["identity"]
    lines += [
        "",
        "## 2. Tracking quality",
        f"Source: {s['tracking_quality']['source']}. Evidence: {s['tracking_quality']['evidence_type']}.",
        f"Validation level: {s['tracking_quality']['validation_level']}.",
        "",
        f"- MOTA {_fmt(c['MOTA'])}, IDF1 {_fmt(i['IDF1'])}, IDSW {c['IDSW']}, Frag {c['Frag']} "
        f"(lab Frag_strict {c['Frag_strict']}, not reference-validated), "
        f"FP {c['FP']}, FN {c['FN']}, MT/PT/ML {c['MT']}/{c['PT']}/{c['ML']}",
        "",
        "## 3. Temporal memory (V0.3)",
        f"Source: {s['temporal_memory']['source']}.",
        f"Evidence: **{s['temporal_memory']['evidence_type']}**. Scorer version {mem['scorer_version']}.",
        "",
        "| Scenario | Runs | False LOST | Missed LOST | False EXPIRED | Duplicate announcements | "
        "Re-announcements after absence | Duplicate-record frames | Stale-position claims | Identity-uncertain events |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for name, row in mem["scenarios"].items():
        lines.append(f"| {name} | {row['runs']} | {row['false_lost']} | {row['missed_lost']} | {row['false_expired']} | "
                     f"{row['duplicate_announcements']} | {row['reannouncements_after_absence']} | "
                     f"{row['duplicate_record_frames']} | {row['stale_position_violations']} | {row['identity_uncertain']} |")
    failures = mem["engineering_failures"]
    lines += ["", f"Engineering expectations: {'all met' if not failures else str(len(failures)) + ' FAILED'}.",
              f"Proposed identity-fix criteria (informational): {mem['identity_target_runs_unmet']} runs not yet met.",
              "", "## 4. Real-world validity",
              f"Established: **{s['real_world_validity']['established']}**. {s['real_world_validity']['reason']}.", ""]
    return "\n".join(lines)
