"""SS-003 Phase 1 stage runners: each stage writes one verified run directory."""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import numpy as np

from . import coco
from .detcache import load_cache, save_cache
from .errors import ScoringError
from .manifest import PROJECT_DIR, RESULTS_DIR, RunDirectory, build_manifest, sha256_file, sha256_json
from .registry import require_registered
from .splits import DEVELOPMENT, AccessLog

MODEL = PROJECT_DIR / "yolo11n.pt"
CACHE_DIR = PROJECT_DIR / "lab_cache" / "coco_val2017"
# Fixed before measuring (SS-003 Phase 1): the published YOLO11n COCO val2017
# mAP@0.5:0.95 and the largest difference still treated as agreement
# (0.05 rounding of the published value, FP16-GPU vs FP32-CPU numerics and
# pycocotools vs faster-coco-eval).
PUBLISHED = {"model": "YOLO11n", "mAP50_95": 39.5, "imgsz": 640,
             "source": "https://docs.ultralytics.com/models/yolo11/ (Detection (COCO) table)",
             "stated_method": "docs/tasks/detect: 'Reproduce with yolo detect val data=coco.yaml device=0'"}
AGREEMENT_TOLERANCE = 0.3  # mAP points


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _model_info(model: Path) -> dict:
    return {"path": model.name, "sha256": sha256_file(model), "bytes": model.stat().st_size,
            "official_asset": "github.com/ultralytics/assets releases v8.4.0 yolo11n.pt "
                              "(digest sha256:0ebbc80d4a76…44ee1, same size as v8.3.0)"}


def _gt(data_dir: Path):
    import contextlib
    import io

    from pycocotools.coco import COCO

    with contextlib.redirect_stdout(io.StringIO()):
        return COCO(str(data_dir / "raw" / "annotations" / "instances_val2017.json"))


def _images(gt, limit: Optional[int]) -> tuple[list[int], list[str]]:
    ids = sorted(gt.getImgIds())[: limit or None]
    return ids, [gt.loadImgs(i)[0]["file_name"] for i in ids]


def _log(results_dir: Path, run_id: str, reason: str) -> dict:
    # COCO val2017 is a public benchmark, never a Second Sight holdout; every
    # access is still logged so repeated use is visible.
    return AccessLog(Path(results_dir) / "access_log.jsonl").request(
        dataset="coco_val2017", split=DEVELOPMENT, purpose="development_report", run_id=run_id, reason=reason)


# ------------------------------------------------------------------ stages
def stage_prepare(data_dir: Path = coco.DATA_DIR, results_dir: Path = RESULTS_DIR) -> Path:
    require_registered("coco_val2017")
    started = _now()
    run = RunDirectory("coco-prepare", {"data_dir": str(data_dir)}, results_dir)
    info = coco.prepare(data_dir)
    run.write_json("provenance.json", {k: v for k, v in info.items() if k != "image_hashes"})
    run.write_json("image_sha256.json", info["image_hashes"])
    run.finalise(build_manifest(
        experiment="coco-prepare", config={"data_dir": str(data_dir)},
        datasets=[{"name": "coco_val2017", "images_aggregate_sha256": info["images"]["aggregate_sha256"],
                   "annotations_sha256": info["annotations"]["sha256"]}],
        seeds=[], started=started, finished=_now()))
    return run.path


def stage_infer(data_dir: Path = coco.DATA_DIR, results_dir: Path = RESULTS_DIR, model: Path = MODEL,
                limit: Optional[int] = None, cache_dir: Path = CACHE_DIR) -> Path:
    require_registered("coco_val2017")
    gt = _gt(data_dir)
    image_ids, names = _images(gt, limit)
    config = {"stage": "infer", "images": len(image_ids), "cache_settings": coco.CACHE, "live_settings": coco.LIVE,
              "device": "cpu", "decode": "cv2.imread (BGR array, as live frames)", "call": "YOLO.predict"}
    started = _now()
    run = RunDirectory("coco-infer", config, results_dir)
    access = [_log(results_dir, run.run_id, "inference for Phase 1 baseline")]
    out = coco.infer(model, data_dir / "raw" / "val2017", names)
    mapping = coco.class_map(out["names"], gt.loadCats(gt.getCatIds()))
    cache_path = cache_dir / f"{run.run_id}.npz"
    live_path = cache_dir / f"{run.run_id}-live.npz"
    meta = {"run_id": run.run_id, "image_ids": image_ids, **config}
    save_cache(cache_path, out["rows"], meta)
    save_cache(live_path, out["live_rows"], meta)
    summary = {
        "images": len(image_ids),
        "cache": {"path": str(cache_path), "sha256": sha256_file(cache_path),
                  "detections": int(sum(len(r) for r in out["rows"])),
                  "images_at_300_cap": int(sum(len(r) == coco.CACHE["max_det"] for r in out["rows"]))},
        "live": {"path": str(live_path), "sha256": sha256_file(live_path),
                 "detections": int(sum(len(r) for r in out["live_rows"])),
                 "images_at_10_cap": int(sum(len(r) == coco.LIVE["max_det"] for r in out["live_rows"]))},
        "live_equivalence": {"images": len(image_ids), "bitwise_mismatches": len(out["live_mismatches"]),
                             "mismatch_examples": out["live_mismatches"][:10],
                             "posthoc_rule_not_provably_exact": len(out["posthoc_inexact"]),
                             "inexact_examples": out["posthoc_inexact"][:10],
                             "verdict": "EXACT" if not out["live_mismatches"] else "NOT EQUIVALENT"},
        "class_map": {"verified_by_name": True, "model_index_to_coco_id": mapping},
        "latency_cache_settings": coco.latency_summary(out["speeds"], out["wall_ms"]),
        "latency_live_settings": coco.latency_summary(out["live_speeds"]) if out["live_speeds"] else None,
        "image_shapes": {"most_common": [list(map(int, s.split("x"))) + [n] for s, n in
                                         __import__("collections").Counter(
                                             f"{sp['shape'][0]}x{sp['shape'][1]}" for sp in out["speeds"]).most_common(3)]},
        "peak_rss_mb": out["peak_rss_mb"],
    }
    run.write_json("inference.json", summary)
    run.finalise(build_manifest(
        experiment="coco-infer", config=config,
        datasets=[{"name": "coco_val2017", "image_ids_sha256": sha256_json(image_ids)}],
        seeds=[], model=_model_info(model), thresholds={"cache": coco.CACHE, "live": coco.LIVE},
        preprocessing={"imgsz": 640, "letterbox": "Ultralytics LetterBox(auto=True, stride 32) via predict",
                       "decode": "cv2.imread", "device": "cpu", "half": False},
        split_access=access, started=started, finished=_now()))
    return run.path


def stage_reference(data_dir: Path = coco.DATA_DIR, results_dir: Path = RESULTS_DIR, model: Path = MODEL,
                    batch: int = 32, limit: Optional[int] = None, multi_label: bool = True) -> Path:
    """Ultralytics' DetectionValidator (rect batches, multi-label NMS, conf 0.001, iou 0.7,
    max_det 300) on labels converted locally from the official annotations by
    Ultralytics' own convert_coco; predictions also scored by pycocotools."""
    import ultralytics.data.utils as data_utils
    import ultralytics.models.yolo.detect.val as val_module
    import ultralytics.utils.checks as checks
    from ultralytics import YOLO
    from ultralytics.data import converter
    from ultralytics.models.yolo.detect import DetectionValidator
    from ultralytics.utils import nms

    require_registered("coco_val2017")

    def refuse(*args, **kwargs):
        raise ScoringError(f"Ultralytics tried to check/install requirements {args}; refused (no new dependencies)")

    checks.check_requirements = refuse
    val_module.check_requirements = refuse
    data_utils.check_font = lambda *a, **k: None  # plots are off; never download fonts

    derived = data_dir / "derived" / "ultralytics_val2017"
    if not (derived / "labels" / "val2017").exists():
        converter.convert_coco(labels_dir=str(data_dir / "raw" / "annotations"), save_dir=str(derived),
                               use_segments=False, cls91to80=True)
        (derived / "images").mkdir(exist_ok=True)
        os.symlink(data_dir / "raw" / "val2017", derived / "images" / "val2017")
    gt = _gt(data_dir)
    image_ids, names = _images(gt, limit)
    # Always an explicit image list: Ultralytics resolves a directory path
    # through the images symlink, losing the /images/ -> /labels/ mapping, so
    # it finds no labels (first full run, native metric 0). List entries are
    # not resolved. Deliberately not named *val2017.txt (Ultralytics' COCO
    # path, which would try to install faster-coco-eval).
    listing = derived / f"images_{len(names)}.list"
    listing.write_text("".join(f"./images/val2017/{n}\n" for n in names))
    val_target = listing.name
    yolo = YOLO(str(model))
    data_yaml = derived / "dataset.yaml"
    data_yaml.write_text(json.dumps({"path": str(derived), "train": val_target, "val": val_target,
                                     "names": {int(k): v for k, v in yolo.names.items()}}))

    class CapturingValidator(DetectionValidator):
        """Ultralytics' validator unchanged, except predictions are kept in COCO
        format (official category ids) and Ultralytics' own JSON evaluation,
        which would install faster-coco-eval, is skipped."""

        def init_metrics(self, model_):
            super().init_metrics(model_)
            self.class_map = converter.coco80_to_coco91_class()
            self.is_custom_json = self.build_gdict = False
            self.gdict = self.eval_ids = None

        def eval_json(self, stats):
            return stats

        def postprocess(self, preds):
            if multi_label:
                return super().postprocess(preds)
            # Diagnostic variant: single-label NMS as in YOLO.predict (live path).
            outputs = nms.non_max_suppression(preds, self.args.conf, self.args.iou, nc=0, multi_label=False,
                                              agnostic=False, max_det=self.args.max_det, end2end=self.end2end)
            return [{"bboxes": x[:, :4], "conf": x[:, 4], "cls": x[:, 5], "extra": x[:, 6:]} for x in outputs]

    config = {"stage": "reference" if multi_label else "reference-diagnostic-single-label-nms",
              "multi_label_nms": multi_label, "images": len(image_ids), "batch": batch, "imgsz": 640, "conf": 0.001,
              "iou": 0.7, "max_det": 300, "rect": True, "device": "cpu", "half": False, "workers": 0,
              "labels": "ultralytics.data.converter.convert_coco(cls91to80=True) of instances_val2017.json"}
    started = _now()
    run = RunDirectory("coco-reference", config, results_dir)
    access = [_log(results_dir, run.run_id, "Ultralytics validator replication of published mAP")]
    work = data_dir / "derived" / "ultralytics_runs"
    metrics = yolo.val(validator=CapturingValidator, data=str(data_yaml), imgsz=640, batch=batch, conf=0.001,
                       iou=0.7, max_det=300, device="cpu", half=False, plots=False, save_json=True, workers=0,
                       project=str(work), name=run.run_id, exist_ok=False, verbose=False)
    expected_labels = len(gt.getAnnIds(imgIds=image_ids, iscrowd=False))
    found_labels = int(metrics.nt_per_class.sum())
    if found_labels != expected_labels:
        raise ScoringError(f"Ultralytics validator saw {found_labels} labelled objects, "
                           f"annotations have {expected_labels} non-crowd objects")
    predictions = json.loads((work / run.run_id / "predictions.json").read_text())
    for p in predictions:
        p["image_id"] = int(p["image_id"])
    ev, official, _ = coco.coco_eval(gt, predictions, image_ids)
    native = {"mAP50_95": float(metrics.box.map) * 100, "mAP50": float(metrics.box.map50) * 100}
    measured = official["AP"] * 100
    result = {
        "published": PUBLISHED, "agreement_tolerance_points": AGREEMENT_TOLERANCE,
        "ultralytics_native_metric": native,
        "pycocotools_on_ultralytics_predictions": {k: v * 100 for k, v in official.items()},
        "difference_vs_published_points": measured - PUBLISHED["mAP50_95"],
        "agrees": (abs(measured - PUBLISHED["mAP50_95"]) <= AGREEMENT_TOLERANCE
                   if not limit and multi_label and batch == 32 else None),
        "speed_ms_per_image": dict(metrics.speed),
        "validator_label_instances": found_labels,
        "predictions": len(predictions), "peak_rss_mb": coco.peak_rss_mb(),
        "predictions_sha256": sha256_file(work / run.run_id / "predictions.json"),
    }
    run.write_json("reference.json", result)
    run.finalise(build_manifest(
        experiment="coco-reference", config=config,
        datasets=[{"name": "coco_val2017", "image_ids_sha256": sha256_json(image_ids),
                   "derived_labels": str(derived / "labels" / "val2017")}],
        seeds=[], model=_model_info(model), thresholds={"conf": 0.001, "iou": 0.7, "max_det": 300},
        preprocessing={"imgsz": 640, "rect": True, "batch": batch, "letterbox": "Ultralytics val dataloader"},
        split_access=access, started=started, finished=_now()))
    return run.path


def stage_evaluate(infer_run: Path, data_dir: Path = coco.DATA_DIR, results_dir: Path = RESULTS_DIR) -> Path:
    from .detection import evaluate_detection
    from .manifest import verify_run

    verify_run(infer_run)
    inference = json.loads((Path(infer_run) / "inference.json").read_text())
    infer_manifest = json.loads((Path(infer_run) / "manifest.json").read_text())
    if inference["live_equivalence"]["verdict"] != "EXACT":
        raise ScoringError("live-setting inference did not match the cache rule; refusing cached evaluation")
    cache_path, live_path = Path(inference["cache"]["path"]), Path(inference["live"]["path"])
    for path, key in ((cache_path, "cache"), (live_path, "live")):
        if sha256_file(path) != inference[key]["sha256"]:
            raise ScoringError(f"{path} changed since inference")
    rows, live_rows = load_cache(cache_path), load_cache(live_path)
    gt = _gt(data_dir)
    image_ids, _ = _images(gt, inference["images"] if inference["images"] < 5000 else None)
    if len(image_ids) != len(rows):
        raise ScoringError("cache and image list differ in length")
    mapping = inference["class_map"]["model_index_to_coco_id"]
    names = {i: gt.loadCats(cid)[0]["name"] for i, cid in enumerate(mapping)}
    started = _now()
    config = {"stage": "evaluate", "infer_run": infer_manifest["run_id"], "household": coco.HOUSEHOLD,
              "household_extra": coco.HOUSEHOLD_EXTRA, "operating_point": coco.LIVE}
    run = RunDirectory("coco-evaluate", config, results_dir)
    access = [_log(results_dir, run.run_id, "single Phase 1 evaluation of cached inference")]

    # 1. Official COCO metrics (pycocotools, standard parameters).
    ev, official, summary_text = coco.coco_eval(gt, coco.to_coco_results(rows, image_ids, mapping), image_ids)
    per_class = coco.per_class_ap(ev, mapping)

    # 2. Independent cross-check: lab scorer on identical inputs (top 100 per image per class).
    lab = evaluate_detection(coco.lab_frames(gt, rows, image_ids, names, top_per_class=100),
                             operating_threshold=coco.LIVE["conf"])
    diffs = []
    for i, cid in enumerate(mapping):
        ours, ref = lab["per_class"].get(names[i]), per_class[cid]
        if ours is None:
            continue
        for key in ("ap50", "ap50_95"):
            if ours[key] is None or ref[key] is None:
                if ours[key] != ref[key]:
                    diffs.append({"class": names[i], "metric": key, "lab": ours[key], "pycocotools": ref[key]})
            elif abs(ours[key] - ref[key]) > 1e-9:
                diffs.append({"class": names[i], "metric": key, "lab": ours[key], "pycocotools": ref[key],
                              "abs_diff": abs(ours[key] - ref[key])})
    cross_check = {"classes_compared": len(mapping), "differences_over_1e-9": diffs,
                   "lab_map50_95": lab["summary"]["map50_95"], "pycocotools_map50_95": official["AP"]}

    # 3. Household classes at the live operating point (direct live-setting inference).
    classes = coco.HOUSEHOLD + coco.HOUSEHOLD_EXTRA
    op = coco.operating_point_analysis(gt, rows, live_rows, image_ids, names, classes)
    name_to_id = {v: mapping[k] for k, v in names.items()}
    table = {}
    for label in classes:
        cid = name_to_id[label]
        s = op["stats"][label]
        n, tp, fp = s.get("gt", 0), s.get("tp", 0), s.get("fp", 0)
        anns = gt.loadAnns(gt.getAnnIds(imgIds=image_ids, catIds=[cid], iscrowd=False))
        by_size = {}
        for b in coco.SIZE_BINS:
            g = s.get(f"gt_{b}", 0)
            ap = per_class[cid][f"ap50_95_{b}"]
            by_size[b] = {"gt": g, "recall_at_0.55": (s.get(f"tp_{b}", 0) / g) if g >= coco.MIN_REPORTABLE else None,
                          "ap50_95": ap if g >= coco.MIN_REPORTABLE else None,
                          "status": "ok" if g >= coco.MIN_REPORTABLE else f"insufficient (n<{coco.MIN_REPORTABLE})"}
        table[label] = {
            "group": "requested" if label in coco.HOUSEHOLD else "additional",
            "gt_instances": len(anns), "gt_images": len({a["image_id"] for a in anns}),
            "crowd_regions": len(gt.getAnnIds(imgIds=image_ids, catIds=[cid], iscrowd=True)),
            "ap50": per_class[cid]["ap50"], "ap50_95": per_class[cid]["ap50_95"],
            "at_0.55": {"tp": tp, "fp": fp, "missed": n - tp,
                        "precision": tp / (tp + fp) if tp + fp else None, "recall": tp / n if n else None,
                        "ci95": coco.bootstrap_pr(op["per_image"][label], len(image_ids))},
            "missed_by_cause": {k[5:]: v for k, v in s.items() if k.startswith("miss_")},
            "false_positives_by_cause": {k[3:]: v for k, v in s.items() if k.startswith("fp_")},
            "confusions": op["confusions"][label],
            "by_size": by_size,
            "calibration_at_live_setting": coco.calibration_table(op["scores"][label]),
        }
        if n != len(anns):
            raise ScoringError(f"{label}: matched {n} ground-truth objects but annotations list {len(anns)}")
    pooled = [x for c in coco.HOUSEHOLD for x in op["scores"][c]]
    result = {
        "official_coco": {k: v * 100 for k, v in official.items()},
        "official_summary_text": summary_text,
        "per_class_all": {names[i]: per_class[cid] for i, cid in enumerate(mapping)},
        "cross_check_lab_scorer": cross_check,
        "household": table,
        "household_pooled_calibration": coco.calibration_table(pooled),
        "not_in_coco": coco.NOT_IN_COCO,
        "inference": {k: inference[k] for k in ("latency_cache_settings", "latency_live_settings",
                                                 "peak_rss_mb", "live_equivalence", "image_shapes")},
    }
    run.write_json("metrics.json", result)
    run.write_json("failure_examples.json", op["examples"])
    run.write_text("household.csv", _csv(table))
    run.write_text("report.md", render(result, infer_manifest))
    run.finalise(build_manifest(
        experiment="coco-evaluate", config=config,
        datasets=[{"name": "coco_val2017", "image_ids_sha256": sha256_json(image_ids),
                   "cache_sha256": inference["cache"]["sha256"], "live_sha256": inference["live"]["sha256"]}],
        seeds=[0], model=infer_manifest["model"], thresholds={"operating_conf": 0.55, "iou_match": 0.5},
        preprocessing=infer_manifest["preprocessing"], split_access=access, started=started, finished=_now()))
    return run.path


def _csv(table: dict) -> str:
    head = ["class", "group", "gt_instances", "gt_images", "ap50", "ap50_95", "precision_0.55", "recall_0.55",
            "tp", "fp", "missed", "ap50_95_small", "ap50_95_medium", "ap50_95_large"]
    lines = [",".join(head)]
    for label, r in table.items():
        op = r["at_0.55"]
        vals = [label, r["group"], r["gt_instances"], r["gt_images"], r["ap50"], r["ap50_95"], op["precision"],
                op["recall"], op["tp"], op["fp"], op["missed"]] + [r["by_size"][b]["ap50_95"] for b in coco.SIZE_BINS]
        lines.append(",".join("" if v is None else (f"{v:.4f}" if isinstance(v, float) else f'"{v}"' if " " in str(v) else str(v)) for v in vals))
    return "\n".join(lines) + "\n"


def _f(v, pct=False):
    if v is None:
        return "n/a"
    return f"{v * 100:.1f}" if pct else f"{v:.3f}"


def render(r: dict, infer_manifest: dict) -> str:
    o = r["official_coco"]
    lines = [
        "# Phase 1: YOLO11n on COCO val2017 (Second Sight detector path)", "",
        "> Public benchmark (5,000 images, 80 classes). Not a Second Sight holdout, not Second Sight's camera,",
        "> scenes or users. **Not evidence of safety or navigation fitness.**", "",
        f"Model `{infer_manifest['model']['path']}` sha256 `{infer_manifest['model']['sha256'][:16]}…`, "
        f"ultralytics {infer_manifest['environment']['ultralytics']}, CPU, imgsz 640.", "",
        "## Official COCO metrics (pycocotools, conf 0.001, max_det 300)", "",
        f"mAP@0.5:0.95 **{o['AP']:.1f}**, mAP@0.5 {o['AP50']:.1f}, mAP@0.75 {o['AP75']:.1f}, "
        f"small/medium/large {o['AP_small']:.1f}/{o['AP_medium']:.1f}/{o['AP_large']:.1f}, AR@100 {o['AR100']:.1f}", "",
        f"Lab scorer cross-check: {len(r['cross_check_lab_scorer']['differences_over_1e-9'])} per-class "
        f"differences > 1e-9 over {r['cross_check_lab_scorer']['classes_compared']} classes.", "",
        "## Household classes at the live setting (conf > 0.55, max 10 per image, IoU 0.5)", "",
        "| Class | GT inst. | GT img | AP50 | AP50:95 | Precision | Recall | Recall 95% CI | FP | Missed |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for label, t in r["household"].items():
        op = t["at_0.55"]
        ci = op["ci95"]["recall"]
        few = " †" if t["gt_instances"] < coco.MIN_REPORTABLE else ""
        lines.append(f"| {label}{'' if t['group'] == 'requested' else ' *'}{few} | {t['gt_instances']} | {t['gt_images']} | "
                     f"{_f(t['ap50'], True)} | {_f(t['ap50_95'], True)} | {_f(op['precision'], True)} | "
                     f"{_f(op['recall'], True)} | {('%.0f–%.0f' % (ci[0] * 100, ci[1] * 100)) if ci else 'n/a'} | "
                     f"{op['fp']} | {op['missed']} |")
    lines += ["", "\\* additional indoor class, not in the requested list. † fewer than "
              f"{coco.MIN_REPORTABLE} instances: not interpretable. Percentages; CIs are 95% image-level bootstrap.", "",
              "## Why objects were missed at the live setting (first applicable cause)", "",
              "| Class | not recognised | small, not detected | low confidence | wrong class | localisation | 10-detection cap |",
              "|---|---|---|---|---|---|---|"]
    for label, t in r["household"].items():
        m = t["missed_by_cause"]
        lines.append(f"| {label} | {m.get('not_recognised', 0)} | {m.get('small_not_detected', 0)} | "
                     f"{m.get('low_confidence', 0)} | {m.get('wrong_class', 0)} | {m.get('localisation', 0)} | "
                     f"{m.get('dropped_by_10_detection_cap', 0)} |")
    lines += ["", "## Pooled calibration of announced detections (requested classes)", "",
              "| Score range | Detections | Mean score | Precision |", "|---|---|---|---|"]
    for row in r["household_pooled_calibration"]:
        lines.append(f"| {row['score_range'][0]:.2f}–{row['score_range'][1]:.2f} | {row['detections']} | "
                     f"{_f(row['mean_score'])} | {_f(row['precision'])} |")
    lines += ["", "## Not represented in COCO (no inference possible)", "", ", ".join(r["not_in_coco"]) + ".", ""]
    return "\n".join(lines)
