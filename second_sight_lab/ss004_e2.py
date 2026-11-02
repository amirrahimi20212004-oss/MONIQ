"""SS-004 E2: A, original B and B′ (strong-evidence-preserving) on the S1 recordings.

The B′ policy and the decision gates D1-D7 were pre-registered in
docs/SS-004-E2.md before this module existed. The policy itself lives in
`ss004.StrongEvidenceGate`. A and B run through the unchanged E1 path and
must reproduce the authoritative E1 output hashes.

The strong-support counts here are recomputed from the frame logs, not
taken from the gate's own decisions, so D2 checks the gate rather than
restating it. Visual verdicts (D4 visual part, D7) are added post hoc in
the docs and are not computed here.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
from multiprocessing import get_context
from pathlib import Path

from .errors import ScoringError
from .manifest import PROJECT_DIR, RESULTS_DIR, RunDirectory, build_manifest, sha256_file, verify_run
from .splits import DEVELOPMENT, AccessLog
from .ss004 import (ALL_CONFIGS, EVIDENCE_WINDOW_S, MIN_STRONG, RECORDINGS, STRONG, canonical, evaluate_guards,
                    load_ground_truth, run_config_job, summarise_run)

E2 = ("A", "B", "Bp")
DISPLAY = {"A": "A", "B": "B", "Bp": "B′"}
REP3 = "S1-rep3-20261101-224953"


# ----------------------------------------------------------- strong support
def strong_support(frames: list, announcement: dict, window_s: float = EVIDENCE_WINDOW_S) -> dict:
    """Observations of the announced label > STRONG on the announcing record, from the logs.

    Counts tracker outputs logged under the record's memory ID, plus V0.3's own
    history for ID-less or adopted records, one per frame, up to the announcement.
    """
    frame, label, t = announcement["frame"], announcement["label"], announcement["t"]
    tid = announcement.get("tracker_id")
    seen = {}
    if tid is not None:
        for log in frames[: frame + 1]:
            for o in log["outputs"]:
                if o[0] == tid and o[1] == label and o[2] > STRONG:
                    seen[log["frame"]] = o[2]
    for f, obs_label, conf in announcement.get("memory_history", []):
        if obs_label == label and conf > STRONG and f <= frame:
            seen.setdefault(f, conf)
    in_window = {f: s for f, s in seen.items() if frames[f]["t"] >= t - window_s}
    return {"total": len(seen), "in_window": len(in_window),
            "window_frames": [[f, s] for f, s in sorted(in_window.items())],
            "supported": len(in_window) >= MIN_STRONG}


def raw_class_changes(run: dict) -> int:
    """Class changes between consecutive admitted outputs of one memory ID (detector class, not memory label)."""
    last, changes = {}, 0
    for log in run["frames"]:
        for o in log["outputs"]:
            if o[0] is None or not o[4]:
                continue
            if o[0] in last and last[o[0]] != o[1]:
                changes += 1
            last[o[0]] = o[1]
    return changes


def summarise(run: dict, gt: dict, duration: float) -> tuple[dict, list]:
    summary, announcements = summarise_run(run, gt, duration)
    for a in announcements:
        a["strong_support"] = strong_support(run["frames"], a)
    obj = summary["object"]
    obj["wrong_label_coverage"] = None if obj["confirmed_coverage"] is None else round(
        obj["confirmed_coverage"] - obj["correct_label_coverage"], 4)
    summary["raw_class_changes_on_admitted_outputs"] = raw_class_changes(run)
    summary["unsupported_announcements"] = sum(not a["strong_support"]["supported"] for a in announcements)
    summary["min_strong_in_window"] = min((a["strong_support"]["in_window"] for a in announcements), default=None)
    summary["strong_in_window_distribution"] = dict(sorted(Counter(
        str(min(a["strong_support"]["in_window"], 3)) + ("+" if a["strong_support"]["in_window"] >= 3 else "")
        for a in announcements).items()))
    if "speech_decisions" in run:
        decisions = run["speech_decisions"]
        summary["speech_decisions"] = {"permitted": sum(d["permitted"] for d in decisions),
                                       "withheld": sum(not d["permitted"] for d in decisions),
                                       "withheld_by_event": dict(Counter(d["event"] for d in decisions
                                                                         if not d["permitted"]))}
        summary["epoch_breaks"] = len(run["epoch_breaks"])
        summary["established_class_changes"] = sum(len(t["class_changes"]) for t in run["tracks"].values())
        summary["bytetrack_ids"] = len({t["bytetrack_id"] for t in run["tracks"].values()})
    return summary, announcements


# ------------------------------------------------------------ decision gates
def decision_gates(per_rec: dict, tests_pass: bool) -> dict:
    """D1-D6 as pre-registered (D4 visual part and D7 are post hoc, in the docs)."""
    out = {}
    d1_gain, d1_ok = [], True
    for name, s in per_rec.items():
        a, b = s["configs"]["A"]["object"], s["configs"]["Bp"]["object"]
        if b["correct_label_coverage"] > a["correct_label_coverage"]:
            d1_gain.append(name)
        if b["correct_label_coverage"] < a["correct_label_coverage"]:
            d1_ok = False
        if b["identity_switches"] > a["identity_switches"] or \
                b["distinct_records_on_object"] > a["distinct_records_on_object"]:
            d1_ok = False
    out["D1"] = {"passed": bool(d1_gain) and d1_ok, "gain_on": d1_gain, "no_regression": d1_ok}
    out["D2"] = {"passed": all(s["configs"]["Bp"]["unsupported_announcements"] == 0 for s in per_rec.values()),
                 "min_strong_in_window": {n: s["configs"]["Bp"]["min_strong_in_window"] for n, s in per_rec.items()}}
    d3 = {}
    for name, s in per_rec.items():
        a, b = s["configs"]["A"], s["configs"]["Bp"]
        d3[name] = (b["unsupported_announcements"] <= a["unsupported_announcements"] and
                    b["announcements_without_strong_label_support"] <= a["announcements_without_strong_label_support"])
    out["D3"] = {"passed": all(d3.values()), "per_recording": d3}
    d4 = {}
    for name, s in per_rec.items():
        a, b = s["configs"]["A"]["object"], s["configs"]["Bp"]["object"]
        d4[name] = (b["duplicate_frames"] <= a["duplicate_frames"] and
                    b["records_drifting_off_object"] <= a["records_drifting_off_object"])
    out["D4_measured"] = {"passed": all(d4.values()), "per_recording": d4,
                          "note": "visual part (no announcement on a record spanning two objects) is post hoc"}
    d5 = {n: s["configs"]["Bp"]["class_flips_on_confirmed_records"] <= s["configs"]["A"][
        "class_flips_on_confirmed_records"] for n, s in per_rec.items()}
    out["D5"] = {"passed": all(d5.values()), "per_recording": d5}
    d6 = {n: (s["reproducible"] and s["matches_e1"] and s["tracker_outputs_identical_B_Bp"] and
              all(c["valid"] for c in s["configs"].values())) for n, s in per_rec.items()}
    out["D6"] = {"passed": all(d6.values()) and tests_pass, "per_recording": d6, "tests_pass": tests_pass}
    return out


# --------------------------------------------------------------------- stage
def run_tests() -> dict:
    """The full lab suite and the original V0.3 tests, run fresh (D6)."""
    out = {}
    for label, args in (("tests/", ["discover", "-s", "tests", "-t", "."]), ("test_second_sight_v03", ["test_second_sight_v03"])):
        proc = subprocess.run([sys.executable, "-m", "unittest", *args], cwd=PROJECT_DIR, capture_output=True,
                              text=True, env={**os.environ, "YOLO_OFFLINE": "1"})
        tail = proc.stderr.strip().splitlines()[-3:]
        out[label] = {"returncode": proc.returncode, "summary": tail}
    return out


def stage_e2(cache_run: Path, e1_run: Path, results_dir: Path = RESULTS_DIR, repeats: int = 2) -> Path:
    cache_run, e1_run = Path(cache_run), Path(e1_run)
    tests = run_tests()
    tests_pass = all(t["returncode"] == 0 for t in tests.values())
    cache_verified, e1_verified = verify_run(cache_run), verify_run(e1_run)
    cache_manifest = json.loads((cache_run / "manifest.json").read_text())
    cache = json.loads((cache_run / "cache.json").read_text())
    e1_metrics = json.loads((e1_run / "metrics.json").read_text())
    if e1_metrics["validity"]["cache_limit"] is not None or not e1_verified["authoritative"]:
        raise ScoringError("E2 needs the authoritative full-length E1 run")
    config = {"stage": "ss004-e2", "cache_run": cache_manifest["run_id"], "e1_run": e1_run.name,
              "configs": {c: ALL_CONFIGS[c] for c in E2}, "strong": STRONG, "min_strong": MIN_STRONG,
              "evidence_window_s": EVIDENCE_WINDOW_S, "repeats": repeats}
    started = datetime.now(timezone.utc).isoformat()
    run = RunDirectory("ss004-e2", config, results_dir)
    access = [AccessLog(Path(results_dir) / "access_log.jsonl").request(
        dataset="second_sight_recordings", split=DEVELOPMENT, purpose="development_report", run_id=run.run_id,
        reason="SS-004 E2 A/B/B' replay on S1 rep1-rep3 (development only; B' pre-registered, not tuned)")]
    ctx = get_context("spawn")
    per_rec, all_ann, guards, negative = {}, {}, {}, {}
    for name, rec in cache["recordings"].items():
        if sha256_file(Path(rec["cache"]["path"])) != rec["cache"]["sha256"]:
            raise ScoringError(f"{name}: cache file changed since the cache run")
        gt = load_ground_truth(name, rec["shape"][1], rec["shape"][0])
        job_gt = {**gt, "frames": {str(k): (list(v) if v is not None else None) for k, v in gt["frames"].items()}}
        results, hashes = {}, {}
        for cfg in E2:
            hashes[cfg] = []
            for _ in range(repeats):
                job = {"config": cfg, "cache_path": rec["cache"]["path"], "timestamps": rec["timestamps"],
                       "shape": rec["shape"], "names": rec["names"], "gt": job_gt}
                with ProcessPoolExecutor(max_workers=1, mp_context=ctx) as pool:
                    result = pool.submit(run_config_job, job).result()
                hashes[cfg].append(canonical(result))
                results.setdefault(cfg, result)
        e1_hash = {cfg: e1_metrics["reproducibility"][f"{name}/{cfg}"]["sha256"][0] for cfg in ("A", "B")}
        matches_e1 = {cfg: hashes[cfg][0] == e1_hash[cfg] for cfg in ("A", "B")}
        raw_b = [[o[:4] for o in log["outputs"]] for log in results["B"]["frames"]]
        raw_bp = [[[o[5], *o[1:4]] for o in log["outputs"]] for log in results["Bp"]["frames"]]
        duration = rec["timestamps"][-1] - rec["timestamps"][0]
        configs, ann = {}, {}
        for cfg, result in results.items():
            conf = str(ALL_CONFIGS[cfg]["tracker_input_conf"])
            summary, announcements = summarise(result, gt, duration)
            summary["valid"] = bool(rec["equivalence"][conf]["equivalent"]) and cache_verified["authoritative"] \
                and cache_manifest["config"]["limit"] is None
            summary["direct_model_track_ms"] = rec["equivalence"][conf]["track_call_ms"]
            summary["replay_process_peak_rss_mb"] = result["process_peak_rss_mb"]
            configs[cfg], ann[cfg] = summary, announcements
        per_rec[name] = {"protocol": RECORDINGS[name]["protocol"], "ground_truth_basis": gt["basis"],
                         "ground_truth_sha256": gt["sha256"], "duration_s": round(duration, 3),
                         "frames": rec["frames"],
                         "reproducible": all(len(set(h)) == 1 for h in hashes.values()),
                         "hashes": hashes, "e1_hashes": e1_hash, "matches_e1": all(matches_e1.values()),
                         "matches_e1_by_config": matches_e1, "tracker_outputs_identical_B_Bp": raw_b == raw_bp,
                         "configs": configs}
        guards[name] = evaluate_guards(configs, configs=("B", "Bp"))
        all_ann[name] = ann
        if name == REP3:
            for cfg in ("B", "Bp"):
                wrong = [a for a in ann[cfg] if a["verdict"] == "WRONG LABEL on annotated object"]
                negative[cfg] = {"passed": not wrong, "wrong_label_announcements_on_phone": wrong}
        for cfg, result in results.items():
            run.write_json(f"frames_{name}_{cfg}.json", {k: result[k] for k in result
                                                         if k in ("frames", "tracks", "epoch_breaks",
                                                                  "speech_decisions")})
    gates = decision_gates(per_rec, tests_pass)
    metrics = {"tests": tests, "recordings": per_rec, "guards": guards, "negative_control_rep3": negative, "decision_gates": gates,
               "evidence_types": {"measured": "pipeline outputs, events, announcements, timings, strong support",
                                  "approximate_annotation": "phone boxes (see ground_truth_basis)",
                                  "synthetic_expected": "unit tests only (tests/test_lab_ss004_e2.py)",
                                  "post_hoc_visual": "added in docs/SS-004-E2.md, not here"}}
    run.write_json("metrics.json", metrics)
    run.write_json("announcements.json", all_ann)
    run.write_text("report.md", render_e2(metrics, all_ann))
    datasets = [{"name": "second_sight_recordings", "file": f"{n}.mp4", "ground_truth_sha256": s["ground_truth_sha256"]}
                for n, s in per_rec.items()]
    manifest = build_manifest(
        experiment="ss004-e2", config=config, datasets=datasets, seeds=[], model=cache_manifest["model"],
        tracker=cache_manifest["tracker"],
        thresholds={"strong": STRONG, "min_strong": MIN_STRONG, "evidence_window_s": EVIDENCE_WINDOW_S},
        preprocessing=cache_manifest["preprocessing"], split_access=access, started=started,
        finished=datetime.now(timezone.utc).isoformat())
    run.finalise(manifest)
    return run.path


# -------------------------------------------------------------------- report
def render_e2(metrics: dict, announcements: dict) -> str:
    L = ["# SS-004 E2: A / original B / B′ on S1 (development only)", "",
         "> Three development recordings of one desk; coarse, non-independent phone annotations. "
         "**No generalisation, recognition, deployment or safety claim follows from this.**", ""]
    for name, rec in metrics["recordings"].items():
        c = rec["configs"]
        L += [f"## {name}", "", f"Protocol: {rec['protocol']}  ", f"Annotation: {rec['ground_truth_basis']}  ",
              f"Reproducible: {rec['reproducible']}; A and B match E1: {rec['matches_e1_by_config']}; "
              f"B/B′ tracker outputs identical: {rec['tracker_outputs_identical_B_Bp']}", "",
              "| Metric | A | B | B′ |", "|---|---|---|---|"]

        def row(label, get):
            L.append(f"| {label} | " + " | ".join(str(get(c[k])) for k in E2) + " |")

        row("valid", lambda s: s["valid"])
        row("detections entering tracker", lambda s: s["detections_entering_tracker"]["total"])
        row("memory IDs (admitted)", lambda s: f"{s['tracker_ids']} ({s['tracker_ids_admitted']})")
        row("confirmed records", lambda s: s["confirmed_records"])
        row("LOST / REAPPEARED", lambda s: "{} / {}".format(s["events"].get("lost", 0),
                                                           s["events"].get("reappeared", 0)))
        row("class flips (memory label)", lambda s: s["class_flips_on_confirmed_records"])
        row("raw class changes on admitted outputs", lambda s: s["raw_class_changes_on_admitted_outputs"])
        row("phone correct-label coverage", lambda s: s["object"]["correct_label_coverage"])
        row("phone wrong-label coverage", lambda s: s["object"]["wrong_label_coverage"])
        row("phone labels while covered", lambda s: s["object"]["labels_on_object_frames"])
        row("phone records / switches", lambda s: "{} / {}".format(s["object"]["distinct_records_on_object"],
                                                                  s["object"]["identity_switches"]))
        row("phone LOST / REAPPEARED", lambda s: "{} / {}".format(s["object"]["lost_events_on_object_records"],
                                                                 s["object"]["reappeared_events_on_object_records"]))
        row("phone duplicate frames / drifting records", lambda s: "{} / {}".format(
            s["object"]["duplicate_frames"], s["object"]["records_drifting_off_object"]))
        row("phone miss attribution", lambda s: s["object"]["miss_attribution"])
        row("announcements", lambda s: f"{s['announcements']} {s['announcement_labels']}")
        row("announcement verdicts (annotation)", lambda s: s["object"]["announcement_verdicts"])
        row("strong same-label obs in 1.0 s (0/1/2/3+)", lambda s: s["strong_in_window_distribution"])
        row("unsupported (< 3 in 1.0 s) / never > 0.55", lambda s: "{} / {}".format(
            s["unsupported_announcements"], s["announcements_without_strong_label_support"]))
        row("first correct phone announcement (s)", lambda s: s["object"]["first_correct_announcement_s"])
        row("speech decisions (B′)", lambda s: s.get("speech_decisions", "-"))
        row("epoch breaks / established-class changes (B′)", lambda s: "{} / {}".format(
            s.get("epoch_breaks", "-"), s.get("established_class_changes", "-")))
        row("model.track median ms", lambda s: s["direct_model_track_ms"]["median"])
        row("replay tracker / gate / core median ms", lambda s: " / ".join(
            str(s["timing_ms"][k]["median"]) for k in ("tracker_ms", "gate_ms", "core_ms")))
        row("replay peak RSS MB", lambda s: s["replay_process_peak_rss_mb"])
        failed = [g for g in metrics["guards"][name] if g["failed"]]
        L += ["", "E1 guards failed vs A: " + ("none" if not failed else ""), ""]
        for g in failed:
            L.append(f"- {g['guard']} {DISPLAY[g['config']]}: {g['metric']}: A {g['A']} -> {g[g['config']]}")
        L += ["", "Announcement evidence (strong same-label observations in the 1.0 s window, frame:score):", "",
              "| Config | Frame | t | Message | Record | Strong in window / total | Window evidence | Verdict |",
              "|---|---|---|---|---|---|---|---|"]
        for cfg in E2:
            for a in announcements[name][cfg]:
                ss = a["strong_support"]
                ev = " ".join(f"{f}:{s:.2f}" for f, s in ss["window_frames"]) or "-"
                L.append(f"| {DISPLAY[cfg]} | {a['frame']} | {a['t']} | {a['message']} | {a['track_id']} | "
                         f"{ss['in_window']} / {ss['total']} | {ev} | {a['verdict']} |")
        L.append("")
    L += ["## rep3 negative control", ""]
    for cfg, r in metrics["negative_control_rep3"].items():
        L.append(f"- {DISPLAY[cfg]}: **{'PASSED' if r['passed'] else 'FAILED'}**")
    L += ["", "## Decision gates (measured part)", ""]
    for gid, g in metrics["decision_gates"].items():
        L.append(f"- **{gid}: {'pass' if g['passed'] else 'FAIL'}** {json.dumps({k: v for k, v in g.items() if k != 'passed'})}")
    return "\n".join(L) + "\n"
