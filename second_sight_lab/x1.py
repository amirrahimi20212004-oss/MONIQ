"""SS-PERCEPTION-001 X1: crop-verifier error independence on COCO val2017.

Pre-registered in docs/SS-PERCEPTION-001.md (section 8, frozen before any
output). Lab only: nothing here is imported by the Second Sight runtime.

Stages (CLI in __main__.py):
  x1-run <stage> [args]   run a lab stage as a child process under the X1
                          Linux memory rule; writes an x1-supervisor run
  x1-gate <infer_sup> <evaluate_sup>
                          Stage A: the Phase 1 detector path reproduced on
                          Linux (mAP within 0.3 of the Mac's 38.68)
  x1-verify <gate_run>    Stage B: OpenCLIP zero-shot verdict on every
                          live-setting YOLO11n claim; refuses to run unless
                          supervised and unless Stage A passed

The X1 rule is the SS-CLOUD-002 Linux rule with the free-memory floor raised
from 10% to 20% (decision recorded 2026-11-10). It applies to X1 only: E3's
LINUX_AMENDMENT_APPROVED is not touched.
"""

from __future__ import annotations

import collections
import json
import os
import signal
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Optional

import numpy as np

from . import coco, resources_linux
from .errors import ScoringError
from .manifest import PROJECT_DIR, RESULTS_DIR, RunDirectory, build_manifest, sha256_file, sha256_json, verify_run
from .splits import DEVELOPMENT, AccessLog
from .ss005_e3 import MAX_SIDE, MIN_SIDE, PAD, crop_box, rate

# ------------------------------------------------------------ resource rule
X1_RULE = {**resources_linux.LINUX_RULE, "min_free_percent": 20}
X1_RULE_APPROVED = True  # 2026-11-10: "X1 only, 20% floor" (docs/SS-PERCEPTION-001.md section 8.1)
SAMPLE_INTERVAL_S = 1.0
SUPERVISOR_ENV = "SS_X1_SUPERVISOR_RUN"
SUPERVISED_STAGES = ("coco-prepare", "coco-infer", "coco-evaluate", "x1-verify")

# ------------------------------------------------------------- Stage A gate
# Mac reference: SS-003 Phase 1 run 20261102T084412243896Z-coco-evaluate-bf0956fb
# (docs/SS-003-phase1.md sections 3 and 4). Per class: (gt, fp, missed) at the live setting.
MAC_PHASE1 = {
    "run": "20261102T084412243896Z-coco-evaluate-bf0956fb",
    "map50_95": 38.68,
    "household": {
        "person": (10777, 203, 5728), "chair": (1771, 58, 1453), "couch": (261, 21, 164),
        "bed": (163, 10, 91), "dining table": (695, 39, 539), "bottle": (1013, 22, 798),
        "cup": (895, 54, 665), "cell phone": (262, 14, 199), "laptop": (231, 14, 99),
        "keyboard": (153, 10, 87), "mouse": (106, 8, 42), "book": (1129, 7, 1111),
        "backpack": (371, 6, 358),
    },
}
GATE_TOLERANCE = 0.3  # mAP points, the Phase 1 agreement tolerance

# ---------------------------------------------------------- Stage B verifier
VERIFIER = {
    "library": "open_clip_torch 3.3.0",
    "arch": "ViT-B-32",
    "pretrained_tag": "laion2b_s34b_b79k",
    "hf_repo": "laion/CLIP-ViT-B-32-laion2B-s34B-b79K",
    "revision": "1a25a446712ba5ee05982a381eed697ef9b435cf",
    "file": "open_clip_model.safetensors",
    "sha256": "ac4f8c4b88af6d963118cbf40ad93176d092abbedfcb752601ae1866352656e6",
    "bytes": 605143316,
    "licence": "MIT (Hugging Face model card)",
    "preprocess": {"mean": (0.48145466, 0.4578275, 0.40821073), "std": (0.26862954, 0.26130258, 0.27577711),
                   "interpolation": "bicubic", "resize_mode": "shortest", "image_size": 224},
}
VERIFIER_DIR = Path.home() / "Second-Sight-data" / "models" / "openclip-vit-b-32-laion2b-s34b-b79k"
TEMPLATE = "a photo of a {label}."
SUPPORT_MAX_RANK = 1  # claimed label is the verifier's top 1 -> SUPPORTED
REJECT_MIN_RANK = 4   # claimed label outside the verifier's top 3 -> REJECTED
SUPPORTED, REJECTED, UNCERTAIN = "SUPPORTED", "REJECTED", "UNCERTAIN"
BATCH = 64

# Claim categories (the Phase 1 false-positive cause logic, first applicable).
TP, CONFUSION, DUPLICATE, LOCALISATION, BACKGROUND, IGNORED = (
    "tp", "confusion", "duplicate", "localisation", "background", "ignored")
CATEGORIES = (TP, CONFUSION, DUPLICATE, LOCALISATION, BACKGROUND, IGNORED)
PRIMARY_CLASSES = coco.HOUSEHOLD + coco.HOUSEHOLD_EXTRA  # the 27 Phase 1 indoor classes
CONFIDENT = 0.75
S1_PAIRS = (("cell phone", "remote"), ("remote", "cell phone"), ("cup", "bowl"), ("bowl", "cup"),
            ("chair", "couch"), ("couch", "chair"), ("laptop", "tv"), ("laptop", "book"),
            ("bed", "couch"), ("couch", "bed"))  # (claimed label, true label)
GATES = {
    "V1": "REJECTED >= 40% of CONFUSION claims (27 primary classes pooled), Wilson 95% lower bound >= 30%",
    "V2": "REJECTED <= 10% of TP claims (27 primary classes pooled)",
    "V3": "AUROC(verifier p_claim) - AUROC(detector score), TP vs CONFUSION, image-level bootstrap 95% CI lower > 0",
    "V4": "the X1 memory rule never triggered (assessed from the x1-supervisor run)",
}
BOOTSTRAP = {"resamples": 2000, "seed": 0}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


# ================================================================ supervisor
def require_x1_monitoring(platform: Optional[str] = None, approved: Optional[bool] = None,
                          check: Optional[Callable[[], dict]] = None) -> dict:
    """X1 runs only in the Linux Codespace, only with monitoring established and the rule approved."""
    platform = platform or sys.platform
    approved = X1_RULE_APPROVED if approved is None else approved
    if not platform.startswith("linux"):
        raise ScoringError(f"X1 is registered for the Linux Codespace only, not {platform}")
    state = (check or (lambda: resources_linux.readiness(lambda: memory_sample(None))))()
    if not state["ready"]:
        raise ScoringError("cannot establish X1 resource monitoring: " + "; ".join(state["problems"]))
    if not approved:
        raise ScoringError("the X1 resource rule is not approved; X1 will not run")
    return state


def _proc_kb(pid: Optional[int], key: str) -> float:
    if pid is None:
        return 0.0
    text = resources_linux.read_file(f"/proc/{pid}/status")
    if not text:
        return 0.0
    for line in text.splitlines():
        if line.startswith(key + ":"):
            return round(int(line.split()[1]) / 1024, 1)
    return 0.0


def memory_sample(child_pid: Optional[int]) -> dict:
    sample = resources_linux.linux_memory_sample(
        ollama_rss=lambda: 0.0, lab_peak_rss_mb=lambda: _proc_kb(child_pid, "VmHWM"), now=time.time)
    sample["child_rss_mb"] = _proc_kb(child_pid, "VmRSS")
    return sample


def supervise(command: list[str], *, label: str, results_dir: Path = RESULTS_DIR,
              sample: Callable[[Optional[int]], dict] = memory_sample, interval: float = SAMPLE_INTERVAL_S,
              ready: Optional[Callable[[], dict]] = None, echo: bool = True) -> tuple[Path, dict]:
    """Run `command` as a child process, sampling memory every `interval` seconds under X1_RULE.

    The child is terminated on an abort. Every sample is kept. The supervisor's
    own run directory records the child's command, exit code and run directory.
    """
    require_x1_monitoring(check=ready)
    baseline = sample(None)
    monitor = resources_linux.LinuxResourceMonitor(baseline, X1_RULE)
    config = {"stage": "x1-supervisor", "label": label, "command": command, "rule": X1_RULE,
              "interval_s": interval}
    started = _now()
    run = RunDirectory("x1-supervisor", config, results_dir)
    env = dict(os.environ, YOLO_OFFLINE="1", HF_HUB_OFFLINE="1", PYTHONUNBUFFERED="1",
               **{SUPERVISOR_ENV: run.run_id})
    proc = subprocess.Popen(command, cwd=PROJECT_DIR, env=env, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True)
    tail: collections.deque = collections.deque(maxlen=200)
    child_run: list[str] = []

    def pump() -> None:
        for line in proc.stdout:
            tail.append(line.rstrip("\n"))
            if line.startswith("Run complete: "):
                child_run.append(line[len("Run complete: "):].strip())
            if echo:
                print(line, end="", flush=True)

    reader = threading.Thread(target=pump, daemon=True)
    reader.start()
    abort, t0 = None, time.monotonic()
    while proc.poll() is None:
        time.sleep(interval)
        if proc.poll() is not None:
            break
        try:
            s = sample(proc.pid)
        except resources_linux.MonitoringUnavailable as error:
            s = {"error": str(error)}
        reason = monitor.check(s)
        if reason:
            abort = reason
            proc.send_signal(signal.SIGTERM)
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
            break
    reader.join(timeout=10)
    proc.stdout.close()
    duration = time.monotonic() - t0
    try:
        final = sample(None)
    except resources_linux.MonitoringUnavailable as error:
        final = {"error": str(error)}
    samples = monitor.samples + [final]
    valid = [s for s in samples if "free_percent" in s]
    summary = {
        "label": label, "command": command, "exit_code": proc.returncode, "aborted": abort is not None,
        "abort_reason": abort, "child_run": child_run[-1] if child_run else None,
        "duration_s": round(duration, 1), "samples": len(samples),
        "min_free_percent": min(s["free_percent"] for s in valid) if valid else None,
        "max_child_peak_rss_mb": max(s.get("lab_peak_rss_mb", 0.0) for s in valid) if valid else None,
        "max_psi_full_avg10": max((((s.get("psi") or {}).get("full") or {}).get("avg10") or 0.0) for s in valid)
        if valid else None,
        "oom_kills_since_baseline": (valid[-1]["cgroup"]["events"].get("oom_kill", 0)
                                     - baseline["cgroup"]["events"].get("oom_kill", 0)) if valid else None,
        "rule": X1_RULE, "output_tail": list(tail)[-40:],
    }
    run.write_json("supervisor.json", summary)
    run.write_json("samples.json", samples)
    run.finalise(build_manifest(experiment="x1-supervisor", config=config, datasets=[], seeds=[],
                                started=started, finished=_now()))
    return run.path, summary


def require_supervised() -> str:
    run_id = os.environ.get(SUPERVISOR_ENV)
    if not run_id:
        raise ScoringError("x1-verify runs only under the X1 supervisor (python -m second_sight_lab x1-run x1-verify ...)")
    return run_id


def _supervised_child(sup_run: Path, results_dir: Path) -> tuple[dict, Path]:
    verify_run(sup_run)
    sup = json.loads((Path(sup_run) / "supervisor.json").read_text())
    if sup["aborted"] or sup["exit_code"] != 0 or not sup["child_run"]:
        raise ScoringError(f"{Path(sup_run).name}: child did not complete cleanly under the X1 rule")
    child = Path(sup["child_run"])
    manifest = json.loads((child / "manifest.json").read_text())
    verify_run(child)
    if not manifest["authoritative"]:
        raise ScoringError(f"{child.name} is not authoritative (dirty Git tree)")
    return sup, child


# ============================================================ Stage A: gate
def gate_decision(linux_map: float, reference: float = MAC_PHASE1["map50_95"],
                  tolerance: float = GATE_TOLERANCE) -> dict:
    diff = linux_map - reference
    return {"linux_map50_95": round(linux_map, 4), "mac_map50_95": reference, "difference": round(diff, 4),
            "tolerance": tolerance, "pass": abs(diff) <= tolerance + 1e-12}


def household_comparison(table: dict) -> dict:
    out = {}
    for label, (gt, fp, missed) in MAC_PHASE1["household"].items():
        row = table[label]["at_0.55"]
        tp_mac = gt - missed
        out[label] = {
            "gt": {"mac": gt, "linux": table[label]["gt_instances"]},
            "tp": {"mac": tp_mac, "linux": row["tp"]}, "fp": {"mac": fp, "linux": row["fp"]},
            "precision": {"mac": tp_mac / (tp_mac + fp), "linux": row["precision"], "linux_ci95": row["ci95"]["precision"]},
            "recall": {"mac": tp_mac / gt, "linux": row["recall"], "linux_ci95": row["ci95"]["recall"]},
            "identical_counts": (tp_mac, fp) == (row["tp"], row["fp"]),
        }
    return out


def stage_gate(infer_sup: Path, evaluate_sup: Path, results_dir: Path = RESULTS_DIR) -> Path:
    _, infer_run = _supervised_child(infer_sup, results_dir)
    _, eval_run = _supervised_child(evaluate_sup, results_dir)
    infer_manifest = json.loads((infer_run / "manifest.json").read_text())
    eval_manifest = json.loads((eval_run / "manifest.json").read_text())
    if infer_manifest["experiment"] != "coco-infer" or eval_manifest["experiment"] != "coco-evaluate":
        raise ScoringError("x1-gate needs a supervised coco-infer run and a supervised coco-evaluate run")
    if eval_manifest["config"]["infer_run"] != infer_manifest["run_id"]:
        raise ScoringError("the evaluate run did not evaluate this infer run")
    if infer_manifest["model"]["sha256"] != "0ebbc80d4a7680d14987a577cd21342b65ecfd94632bd9a8da63ae6417644ee1":
        raise ScoringError("infer run used a different yolo11n.pt")
    metrics = json.loads((eval_run / "metrics.json").read_text())
    decision = gate_decision(metrics["official_coco"]["AP"])
    comparison = household_comparison(metrics["household"])
    config = {"stage": "x1-gate", "infer_run": infer_manifest["run_id"], "evaluate_run": eval_manifest["run_id"],
              "infer_supervisor": Path(infer_sup).name, "evaluate_supervisor": Path(evaluate_sup).name,
              "reference": {"run": MAC_PHASE1["run"], "map50_95": MAC_PHASE1["map50_95"]}, "tolerance": GATE_TOLERANCE}
    started = _now()
    run = RunDirectory("x1-gate", config, results_dir)
    result = {"decision": decision, "household_vs_mac": comparison,
              "live_equivalence": metrics["inference"]["live_equivalence"],
              "latency_linux": metrics["inference"]["latency_cache_settings"],
              "infer_run_path": str(infer_run), "evaluate_run_path": str(eval_run)}
    run.write_json("gate.json", result)
    lines = [f"# X1 Stage A: Linux reproduction gate — {'PASS' if decision['pass'] else 'FAIL'}", "",
             f"mAP@0.5:0.95 Linux {decision['linux_map50_95']:.2f} vs Mac {decision['mac_map50_95']:.2f} "
             f"(difference {decision['difference']:+.2f}, tolerance ±{GATE_TOLERANCE})", "",
             "| Class | TP Mac / Linux | FP Mac / Linux | Precision Mac / Linux | Recall Mac / Linux | Identical |",
             "|---|---|---|---|---|---|"]
    for label, c in comparison.items():
        lines.append(f"| {label} | {c['tp']['mac']} / {c['tp']['linux']} | {c['fp']['mac']} / {c['fp']['linux']} | "
                     f"{c['precision']['mac']:.3f} / {c['precision']['linux']:.3f} | "
                     f"{c['recall']['mac']:.3f} / {c['recall']['linux']:.3f} | {'yes' if c['identical_counts'] else 'no'} |")
    run.write_text("report.md", "\n".join(lines) + "\n")
    run.finalise(build_manifest(experiment="x1-gate", config=config, datasets=[], seeds=[],
                                started=started, finished=_now()))
    return run.path


# ======================================================== Stage B: verifier
def classify_claims(frame, iou_threshold: float = 0.5) -> list[dict]:
    """Each live-setting prediction -> one category, using the Phase 1 rules.

    TP: matched one-to-one to same-class ground truth (match_frame). Otherwise
    ignored (inside a crowd region), or a false positive whose cause is, first
    applicable: duplicate (same-class IoU >= 0.5), confusion (another class's
    box at IoU >= 0.5; its label is the true label), localisation (same-class
    IoU >= 0.1), background.
    """
    from .detection import FP, IGNORED as M_IGNORED, TP as M_TP, match_frame
    from .schema import iou

    out = []
    for m in match_frame(frame, iou_threshold):
        pred = frame.predictions[m.index]
        true_label = None
        if m.outcome == M_TP:
            category, true_label = TP, pred.label
        elif m.outcome == M_IGNORED:
            category = IGNORED
        else:
            assert m.outcome == FP
            overlaps = [(iou(pred.box, g.box), g) for g in frame.ground_truth if not g.ignore]
            same = max((o for o, g in overlaps if g.label == pred.label), default=0.0)
            other = max(((o, g.label) for o, g in overlaps if g.label != pred.label), default=(0.0, None))
            if same >= 0.5:
                category = DUPLICATE
            elif other[0] >= 0.5:
                category, true_label = CONFUSION, other[1]
            elif same >= 0.1:
                category = LOCALISATION
            else:
                category = BACKGROUND
        out.append({"index": m.index, "label": pred.label, "score": pred.score, "box": list(pred.box),
                    "category": category, "true_label": true_label})
    return out


def decision(rank: int) -> str:
    if rank <= SUPPORT_MAX_RANK:
        return SUPPORTED
    if rank >= REJECT_MIN_RANK:
        return REJECTED
    return UNCERTAIN


def crop_rgb(image_bgr: np.ndarray, box) -> np.ndarray:
    """The E3 crop rule (20% pad, 64 px minimum side, clip, area downscale above 768 px), RGB, no JPEG."""
    import cv2

    h, w = image_bgr.shape[:2]
    x1, y1, x2, y2 = crop_box(box, w, h)
    if x2 <= x1 or y2 <= y1:
        raise ScoringError(f"empty crop for box {box}")
    crop = image_bgr[y1:y2, x1:x2]
    longest = max(crop.shape[:2])
    if longest > MAX_SIDE:
        scale = MAX_SIDE / longest
        crop = cv2.resize(crop, (max(1, round(crop.shape[1] * scale)), max(1, round(crop.shape[0] * scale))),
                          interpolation=cv2.INTER_AREA)
    return cv2.cvtColor(crop, cv2.COLOR_BGR2RGB)


class ClipVerifier:
    """Zero-shot OpenCLIP over a fixed label list; local weights only, verified by SHA-256."""

    def __init__(self, labels: list[str], model_dir: Path = VERIFIER_DIR) -> None:
        import open_clip
        import torch

        path = Path(model_dir) / VERIFIER["file"]
        if not path.exists() or path.stat().st_size != VERIFIER["bytes"] or sha256_file(path) != VERIFIER["sha256"]:
            raise ScoringError(f"verifier weights missing or altered: {path}")
        p = VERIFIER["preprocess"]
        self.torch = torch
        self.model, _, self.preprocess = open_clip.create_model_and_transforms(
            VERIFIER["arch"], pretrained=str(path), image_mean=p["mean"], image_std=p["std"],
            image_interpolation=p["interpolation"], image_resize_mode=p["resize_mode"])
        self.model.eval()
        self.labels = list(labels)
        tokenizer = open_clip.get_tokenizer(VERIFIER["arch"])
        with torch.no_grad():
            text = self.model.encode_text(tokenizer([TEMPLATE.format(label=l) for l in self.labels]))
            self.text = text / text.norm(dim=-1, keepdim=True)
            self.scale = float(self.model.logit_scale.exp())

    def probabilities(self, crops: list[np.ndarray]) -> np.ndarray:
        from PIL import Image

        torch = self.torch
        with torch.no_grad():
            batch = torch.stack([self.preprocess(Image.fromarray(c)) for c in crops])
            feats = self.model.encode_image(batch)
            feats = feats / feats.norm(dim=-1, keepdim=True)
            return torch.softmax(self.scale * feats @ self.text.T, dim=-1).numpy().astype(np.float64)


def verdict(probs: np.ndarray, labels: list[str], claimed: str) -> dict:
    order = np.argsort(-probs, kind="stable")
    k = labels.index(claimed)
    rank = int(np.where(order == k)[0][0]) + 1
    return {"rank": rank, "p_claim": float(probs[k]), "decision": decision(rank),
            "top5": [[labels[i], round(float(probs[i]), 4)] for i in order[:5]]}


def auroc(pos, neg) -> Optional[float]:
    """P(score of a positive > score of a negative), ties counted half (Mann-Whitney)."""
    from scipy.stats import rankdata

    pos, neg = np.asarray(pos, dtype=float), np.asarray(neg, dtype=float)
    if not len(pos) or not len(neg):
        return None
    ranks = rankdata(np.concatenate([pos, neg]))
    return float((ranks[: len(pos)].sum() - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg)))


def bootstrap_auroc_difference(claims: list[dict], resamples: int = BOOTSTRAP["resamples"],
                               seed: int = BOOTSTRAP["seed"]) -> dict:
    """Image-level bootstrap of AUROC(verifier p_claim) - AUROC(detector score), TP vs CONFUSION."""
    by_image: dict = collections.defaultdict(list)
    for c in claims:
        by_image[c["image_id"]].append(c)
    images = sorted(by_image)
    pv = [np.array([c["p_claim"] for c in by_image[i]]) for i in images]
    ps = [np.array([c["score"] for c in by_image[i]]) for i in images]
    py = [np.array([c["category"] == TP for c in by_image[i]]) for i in images]
    rng = np.random.default_rng(seed)
    diffs = []
    for _ in range(resamples):
        idx = rng.integers(0, len(images), size=len(images))
        v, s, y = (np.concatenate([a[i] for i in idx]) for a in (pv, ps, py))
        av, ad = auroc(v[y], v[~y]), auroc(s[y], s[~y])
        if av is not None and ad is not None:
            diffs.append(av - ad)
    diffs = np.array(diffs)
    return {"resamples": len(diffs), "seed": seed, "images": len(images),
            "ci95": [float(np.percentile(diffs, 2.5)), float(np.percentile(diffs, 97.5))] if len(diffs) else None}


def evaluate_claims(claims: list[dict]) -> dict:
    """All X1 metrics from per-claim records (pure; no model, no images)."""
    primary = [c for c in claims if c["label"] in PRIMARY_CLASSES]

    def table(rows):
        out = {}
        for cat in CATEGORIES:
            members = [c for c in rows if c["category"] == cat]
            n = len(members)
            out[cat] = {d.lower(): rate(sum(c["decision"] == d for c in members), n)
                        for d in (SUPPORTED, REJECTED, UNCERTAIN)}
        return out

    tp = [c for c in primary if c["category"] == TP]
    conf = [c for c in primary if c["category"] == CONFUSION]
    rej_conf = rate(sum(c["decision"] == REJECTED for c in conf), len(conf))
    rej_tp = rate(sum(c["decision"] == REJECTED for c in tp), len(tp))
    av = auroc([c["p_claim"] for c in tp], [c["p_claim"] for c in conf])
    ad = auroc([c["score"] for c in tp], [c["score"] for c in conf])
    boot = bootstrap_auroc_difference(tp + conf)
    gates = {
        "V1": {"pass": bool(rej_conf["n"] and rej_conf["rate"] >= 0.40 and rej_conf["wilson95"][0] >= 0.30),
               "rejected_among_confusion": rej_conf},
        "V2": {"pass": bool(rej_tp["n"] and rej_tp["rate"] <= 0.10), "rejected_among_tp": rej_tp},
        "V3": {"pass": bool(boot["ci95"] and boot["ci95"][0] > 0), "auroc_verifier": av, "auroc_detector": ad,
               "difference": None if av is None or ad is None else av - ad, "bootstrap": boot},
        "V4": {"pass": None, "note": "assessed from the x1-supervisor run"},
    }
    hi_tp = [c for c in tp if c["score"] >= CONFIDENT]
    hi_conf = [c for c in conf if c["score"] >= CONFIDENT]
    pairs = {}
    for claimed, true in S1_PAIRS:
        members = [c for c in conf if c["label"] == claimed and c["true_label"] == true]
        pairs[f"{claimed} (true: {true})"] = {
            "n": len(members), "rejected": rate(sum(c["decision"] == REJECTED for c in members), len(members)),
            "verifier_top1_is_true_label": sum(c["top5"][0][0] == true for c in members)}
    per_class = {}
    for label in PRIMARY_CLASSES:
        t = [c for c in tp if c["label"] == label]
        f = [c for c in conf if c["label"] == label]
        per_class[label] = {"tp": len(t), "tp_rejected": rate(sum(c["decision"] == REJECTED for c in t), len(t)),
                            "confusion": len(f),
                            "confusion_rejected": rate(sum(c["decision"] == REJECTED for c in f), len(f))}
    return {
        "claims": {"all": len(claims), "primary": len(primary),
                   "by_category_primary": {cat: sum(c["category"] == cat for c in primary) for cat in CATEGORIES}},
        "decisions_by_category_primary": table(primary),
        "decisions_by_category_all_classes": table(claims),
        "gates": gates,
        "confident_regime": {"min_score": CONFIDENT,
                             "rejected_among_tp": rate(sum(c["decision"] == REJECTED for c in hi_tp), len(hi_tp)),
                             "rejected_among_confusion": rate(sum(c["decision"] == REJECTED for c in hi_conf), len(hi_conf))},
        "verifier_top1_is_true_label_among_confusion": rate(sum(c["top5"][0][0] == c["true_label"] for c in conf), len(conf)),
        "s1_like_pairs": pairs,
        "per_class": per_class,
    }


def _consistency(claims: list[dict], household: dict) -> list[str]:
    """Our claim categories must reproduce the evaluate run's own TP and FP-cause counts."""
    problems = []
    names = {"duplicate": DUPLICATE, "wrong_class": CONFUSION, "localisation": LOCALISATION, "background": BACKGROUND}
    for label, row in household.items():
        mine = collections.Counter(c["category"] for c in claims if c["label"] == label)
        if mine[TP] != row["at_0.55"]["tp"]:
            problems.append(f"{label}: tp {mine[TP]} != {row['at_0.55']['tp']}")
        for key, cat in names.items():
            if mine[cat] != row["false_positives_by_cause"].get(key, 0):
                problems.append(f"{label}: {cat} {mine[cat]} != {row['false_positives_by_cause'].get(key, 0)}")
    return problems


def stage_verify(gate_run: Path, results_dir: Path = RESULTS_DIR, data_dir: Path = coco.DATA_DIR,
                 model_dir: Path = VERIFIER_DIR) -> Path:
    import cv2

    from .detcache import load_cache
    from .phase1 import _gt, _images

    supervisor = require_supervised()
    verify_run(gate_run)
    gate = json.loads((Path(gate_run) / "gate.json").read_text())
    if not gate["decision"]["pass"]:
        raise ScoringError("Stage A failed: X1 Stage B does not run")
    infer_run, eval_run = Path(gate["infer_run_path"]), Path(gate["evaluate_run_path"])
    verify_run(infer_run)
    verify_run(eval_run)
    inference = json.loads((infer_run / "inference.json").read_text())
    live_path = Path(inference["live"]["path"])
    if sha256_file(live_path) != inference["live"]["sha256"]:
        raise ScoringError(f"{live_path} changed since inference")
    live_rows = load_cache(live_path)
    gt = _gt(data_dir)
    image_ids, file_names = _images(gt, None)
    if len(image_ids) != len(live_rows):
        raise ScoringError("live cache and image list differ in length")
    mapping = inference["class_map"]["model_index_to_coco_id"]
    names = {i: gt.loadCats(cid)[0]["name"] for i, cid in enumerate(mapping)}
    labels = [names[i] for i in range(len(names))]
    household = json.loads((eval_run / "metrics.json").read_text())["household"]

    config = {"stage": "x1-verify", "gate_run": Path(gate_run).name, "infer_run": infer_run.name,
              "supervisor_run": supervisor, "verifier": VERIFIER, "template": TEMPLATE, "labels": labels,
              "decision_rule": {"supported_max_rank": SUPPORT_MAX_RANK, "rejected_min_rank": REJECT_MIN_RANK},
              "crop": {"pad": PAD, "min_side": MIN_SIDE, "max_side": MAX_SIDE, "jpeg": False, "colour": "RGB"},
              "primary_classes": PRIMARY_CLASSES, "gates": GATES, "bootstrap": BOOTSTRAP, "batch": BATCH,
              "confident_min_score": CONFIDENT}
    started = _now()
    run = RunDirectory("x1-verify", config, results_dir)
    access = [AccessLog(Path(results_dir) / "access_log.jsonl").request(
        dataset="coco_val2017", split=DEVELOPMENT, purpose="development_report", run_id=run.run_id,
        reason="SS-PERCEPTION-001 X1 Stage B: crop verifier on live-setting claims")]

    t_load = time.perf_counter()
    verifier = ClipVerifier(labels, model_dir)
    load_s = time.perf_counter() - t_load
    claims, pending, batch_ms = [], [], []

    def flush() -> None:
        if not pending:
            return
        t = time.perf_counter()
        probs = verifier.probabilities([p[1] for p in pending])
        batch_ms.append(((time.perf_counter() - t) * 1000, len(pending)))
        for (claim, _), row in zip(pending, probs):
            claim.update(verdict(row, labels, claim["label"]))
            claims.append(claim)
        pending.clear()

    for k, (image_id, file_name, rows) in enumerate(zip(image_ids, file_names, live_rows)):
        if not len(rows):
            continue
        frame = coco.lab_frames(gt, [rows], [image_id], names)[0]
        image = cv2.imread(str(data_dir / "raw" / "val2017" / file_name))
        if image is None:
            raise ScoringError(f"could not decode {file_name}")
        for c in classify_claims(frame):
            c["image_id"] = int(image_id)
            pending.append((c, crop_rgb(image, c["box"])))
            if len(pending) >= BATCH:
                flush()
        if (k + 1) % 500 == 0:
            print(f"  {k + 1}/{len(image_ids)} images, {len(claims) + len(pending)} claims", flush=True)
    flush()
    problems = _consistency(claims, household)
    if problems:
        raise ScoringError("claim categories disagree with the evaluate run: " + "; ".join(problems[:10]))
    metrics = evaluate_claims(claims)
    per_crop = [ms / n for ms, n in batch_ms]
    metrics["cost"] = {"verifier_load_s": round(load_s, 2), "crops": len(claims),
                       "per_crop_ms": {"median": float(np.median(per_crop)), "p95": float(np.percentile(per_crop, 95))},
                       "verifier_total_s": round(sum(ms for ms, _ in batch_ms) / 1000, 1),
                       "torch_threads": verifier.torch.get_num_threads()}
    metrics["consistency_with_evaluate_run"] = "identical TP and FP-cause counts for all 27 primary classes"
    run.write_json("claims.json", claims)
    run.write_json("metrics.json", metrics)
    run.write_text("report.md", render(metrics))
    run.finalise(build_manifest(
        experiment="x1-verify", config=config,
        datasets=[{"name": "coco_val2017", "image_ids_sha256": sha256_json(image_ids),
                   "live_sha256": inference["live"]["sha256"]}],
        seeds=[BOOTSTRAP["seed"]], model={"detector": json.loads((infer_run / "manifest.json").read_text())["model"],
                                         "verifier": VERIFIER},
        thresholds={"live_conf": coco.LIVE["conf"], "iou_match": 0.5}, split_access=access,
        started=started, finished=_now()))
    return run.path


def _pct(r: dict) -> str:
    if not r["n"]:
        return "—"
    lo, hi = r["wilson95"]
    return f"{100 * r['rate']:.1f}% ({r['k']}/{r['n']}; {100 * lo:.1f}–{100 * hi:.1f})"


def render(m: dict) -> str:
    g = m["gates"]
    lines = ["# X1 Stage B: OpenCLIP crop verifier on YOLO11n live-setting claims (COCO val2017)", "",
             "Development evidence on a public benchmark. Not Second Sight data; no runtime implication.", "",
             "## Gates", "", "| Gate | Result | Value |", "|---|---|---|",
             f"| V1 | {'PASS' if g['V1']['pass'] else 'FAIL'} | REJECTED among CONFUSION {_pct(g['V1']['rejected_among_confusion'])} |",
             f"| V2 | {'PASS' if g['V2']['pass'] else 'FAIL'} | REJECTED among TP {_pct(g['V2']['rejected_among_tp'])} |",
             f"| V3 | {'PASS' if g['V3']['pass'] else 'FAIL'} | AUROC verifier {g['V3']['auroc_verifier']:.3f} vs detector "
             f"{g['V3']['auroc_detector']:.3f}; difference CI {g['V3']['bootstrap']['ci95']} |",
             "| V4 | see supervisor run | |", "",
             "## Decisions by claim category (27 primary classes)", "",
             "| Category | n | SUPPORTED | UNCERTAIN | REJECTED |", "|---|---|---|---|---|"]
    for cat, row in m["decisions_by_category_primary"].items():
        lines.append(f"| {cat} | {row['supported']['n']} | {_pct(row['supported'])} | {_pct(row['uncertain'])} | "
                     f"{_pct(row['rejected'])} |")
    cr = m["confident_regime"]
    lines += ["", f"Detector score ≥ {cr['min_score']}: REJECTED among TP {_pct(cr['rejected_among_tp'])}; "
                  f"among CONFUSION {_pct(cr['rejected_among_confusion'])}.",
              f"Verifier top 1 equals the true label among CONFUSION: {_pct(m['verifier_top1_is_true_label_among_confusion'])}.",
              "", "## S1-like confusion pairs", "", "| Claimed (true) | n | REJECTED | Verifier top 1 = true |",
              "|---|---|---|---|"]
    for k, v in m["s1_like_pairs"].items():
        lines.append(f"| {k} | {v['n']} | {_pct(v['rejected'])} | {v['verifier_top1_is_true_label']} |")
    lines += ["", "## Per class (primary)", "", "| Class | TP | TP rejected | Confusion | Confusion rejected |",
              "|---|---|---|---|---|"]
    for k, v in m["per_class"].items():
        lines.append(f"| {k} | {v['tp']} | {_pct(v['tp_rejected'])} | {v['confusion']} | {_pct(v['confusion_rejected'])} |")
    c = m.get("cost")
    if c:
        lines += ["", f"Cost: {c['crops']} crops, median {c['per_crop_ms']['median']:.1f} ms per crop "
                      f"(p95 {c['per_crop_ms']['p95']:.1f}), {c['verifier_total_s']} s total, "
                      f"{c['torch_threads']} torch threads, model load {c['verifier_load_s']} s."]
    return "\n".join(lines) + "\n"
