"""SS-003 Phase 1: COCO val2017 baseline for the existing YOLO11n detector.

Stages (each writes a verified run directory):
  prepare   - verify the official archives, extract read-only, hash every image
  infer     - Second Sight detector path on every image: a full-recall cache
              (conf 0.001, max_det 300) plus direct live-setting inference
              (conf 0.55, max_det 10) checked bitwise against the cache rule
  reference - Ultralytics' own validator (the method behind published mAP),
              predictions scored with pycocotools on the official annotations
  evaluate  - official COCO metrics, independent cross-check with the lab
              scorer, household-class operating point, failure analysis

Data lives outside Git under ~/Second-Sight-data/coco. COCO val2017 is a
public benchmark: it is never a Second Sight holdout, and nothing here is
tuned on it.
"""

from __future__ import annotations

import hashlib
import json
import os
import resource
import stat
import time
import zipfile
from collections import Counter, defaultdict
from pathlib import Path
from typing import Optional

import numpy as np

from .errors import ScoringError

DATA_DIR = Path.home() / "Second-Sight-data" / "coco"
S3 = "https://s3.amazonaws.com/images.cocodataset.org"
ARCHIVES = {
    "val2017.zip": {
        "official_url": "http://images.cocodataset.org/zips/val2017.zip",
        "fetched_from": f"{S3}/zips/val2017.zip",
        "bytes": 815585330,
        "s3_etag": "d366be60d3dc737327160d62453e3973-98",
        "extract": ("val2017/",),
    },
    "annotations_trainval2017.zip": {
        "official_url": "http://images.cocodataset.org/annotations/annotations_trainval2017.zip",
        "fetched_from": f"{S3}/annotations/annotations_trainval2017.zip",
        "bytes": 252907541,
        "s3_etag": "f4bbac642086de4f52a3fdda2de5fa2c",
        "extract": ("annotations/instances_val2017.json",),
    },
}
LICENCE = {
    "annotations": "CC BY 4.0 (COCO Consortium)",
    "images": "per-image Flickr licences listed in instances_val2017.json 'licenses'; not redistributed",
}

# Live Second Sight detector settings (second_sight.py / second_sight_v03.py).
LIVE = {"conf": 0.55, "max_det": 10, "imgsz": 640, "iou": 0.7}
# Full-recall cache used for AP (Ultralytics' validation settings).
CACHE = {"conf": 0.001, "max_det": 300, "imgsz": 640, "iou": 0.7}

# Household-relevant COCO classes requested in the Phase 1 directive, plus
# extra COCO classes relevant to indoor use (reported separately).
HOUSEHOLD = ("person", "chair", "couch", "bed", "dining table", "bottle", "cup", "cell phone",
             "laptop", "keyboard", "mouse", "book", "backpack")
HOUSEHOLD_EXTRA = ("remote", "tv", "toilet", "sink", "refrigerator", "microwave", "oven", "bowl",
                   "handbag", "potted plant", "clock", "scissors", "toothbrush", "vase")
# Objects relevant to Second Sight that COCO has no category for: the model
# was never trained on them and COCO says nothing about them.
NOT_IN_COCO = ("toilet roll (SS-002 recordings)", "keys", "wallet", "glasses", "door", "stairs",
               "medicine packaging", "charger / cable", "shoes", "coat", "pen", "plate", "light switch")
SIZE_BINS = {"small": (0, 32 ** 2), "medium": (32 ** 2, 96 ** 2), "large": (96 ** 2, 1e10)}
MIN_REPORTABLE = 20  # fewer ground-truth instances: report counts, mark metric "insufficient"


# ------------------------------------------------------------------ prepare
def s3_etag(path: Path, part_size: int = 8 * 1024 * 1024) -> str:
    """S3 ETag: plain MD5 for single-part uploads, MD5-of-part-MD5s + '-N' otherwise."""
    digests = []
    with open(path, "rb") as handle:
        while chunk := handle.read(part_size):
            digests.append(hashlib.md5(chunk).digest())
    if len(digests) == 1:
        return digests[0].hex()
    return hashlib.md5(b"".join(digests)).hexdigest() + f"-{len(digests)}"


def _hashes(path: Path) -> dict:
    sha, md5 = hashlib.sha256(), hashlib.md5()
    with open(path, "rb") as handle:
        while chunk := handle.read(1 << 20):
            sha.update(chunk)
            md5.update(chunk)
    return {"sha256": sha.hexdigest(), "md5": md5.hexdigest()}


def verify_archive(path: Path, spec: dict) -> dict:
    size = path.stat().st_size
    info = {"file": path.name, "bytes": size, **_hashes(path)}
    single = "-" not in spec["s3_etag"]
    info["s3_etag"] = info["md5"] if single else s3_etag(path)
    info["bytes_match"] = size == spec["bytes"]
    info["etag_match"] = info["s3_etag"] == spec["s3_etag"]
    with zipfile.ZipFile(path) as archive:
        bad = archive.testzip()
    info["zip_crc_ok"] = bad is None
    if not (info["bytes_match"] and info["etag_match"] and info["zip_crc_ok"]):
        raise ScoringError(f"archive integrity check failed: {info}")
    return info


def _safe_extract(archive: Path, members: tuple[str, ...], dest: Path) -> list[Path]:
    out = []
    with zipfile.ZipFile(archive) as z:
        for name in z.namelist():
            if not any(name == m or (m.endswith("/") and name.startswith(m)) for m in members):
                continue
            target = (dest / name).resolve()
            if dest.resolve() not in target.parents:
                raise ScoringError(f"unsafe path in archive: {name}")
            if name.endswith("/"):
                continue
            if target.exists():
                raise ScoringError(f"refusing to overwrite {target}")
            target.parent.mkdir(parents=True, exist_ok=True)
            with z.open(name) as src, open(target, "xb") as dst:
                while chunk := src.read(1 << 20):
                    dst.write(chunk)
            target.chmod(stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH)
            out.append(target)
    return out


def image_manifest(images_dir: Path) -> dict:
    files = sorted(images_dir.glob("*.jpg"))
    per = {f.name: _hashes(f)["sha256"] for f in files}
    return {"count": len(per), "bytes": sum(f.stat().st_size for f in files),
            "aggregate_sha256": hashlib.sha256(json.dumps(per, sort_keys=True).encode()).hexdigest(),
            "files": per}


def prepare(data_dir: Path = DATA_DIR) -> dict:
    downloads, raw = data_dir / "downloads", data_dir / "raw"
    archives = {name: verify_archive(downloads / name, spec) for name, spec in ARCHIVES.items()}
    for name, spec in ARCHIVES.items():
        if not all((raw / m).exists() for m in spec["extract"]):
            _safe_extract(downloads / name, spec["extract"], raw)
    images = image_manifest(raw / "val2017")
    annotations = raw / "annotations" / "instances_val2017.json"
    gt = json.loads(annotations.read_text())
    if images["count"] != 5000 or len(gt["images"]) != 5000:
        raise ScoringError(f"expected 5000 images, found {images['count']} files / {len(gt['images'])} records")
    missing = {im["file_name"] for im in gt["images"]} - set(images["files"])
    if missing:
        raise ScoringError(f"{len(missing)} annotated images missing on disk")
    return {
        "archives": {n: dict(a, **{k: ARCHIVES[n][k] for k in ("official_url", "fetched_from")})
                     for n, a in archives.items()},
        "extraction": {"images": str(raw / "val2017"), "annotations": str(annotations)},
        "images": {k: v for k, v in images.items() if k != "files"},
        "image_hashes": images["files"],
        "annotations": {"sha256": _hashes(annotations)["sha256"], "bytes": annotations.stat().st_size,
                        "images": len(gt["images"]), "instances": len(gt["annotations"]),
                        "crowd": sum(a["iscrowd"] for a in gt["annotations"]),
                        "categories": len(gt["categories"]), "info": gt.get("info", {})},
        "licences": LICENCE,
        "image_licence_counts": dict(Counter(
            next(l["name"] for l in gt["licenses"] if l["id"] == im["license"]) for im in gt["images"])),
    }


# --------------------------------------------------------------- class map
def class_map(model_names: dict, categories: list[dict]) -> list[int]:
    """Model class index -> COCO category id, verified by name (fails on any mismatch)."""
    cats = sorted(categories, key=lambda c: c["id"])
    if len(cats) != len(model_names):
        raise ScoringError(f"model has {len(model_names)} classes, annotations {len(cats)}")
    mapping = []
    for index in range(len(model_names)):
        if model_names[index] != cats[index]["name"]:
            raise ScoringError(f"class {index}: model '{model_names[index]}' != COCO '{cats[index]['name']}'")
        mapping.append(cats[index]["id"])
    return mapping


# -------------------------------------------------------------------- infer
def peak_rss_mb() -> float:
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return peak / (1024 * 1024) if os.uname().sysname == "Darwin" else peak / 1024


def infer(model_path: Path, images_dir: Path, file_names: list[str], *, live_check: bool = True,
          warmup: int = 5) -> dict:
    """Second Sight detector path (model.predict on decoded BGR arrays, as the
    detector stage of the live model.track call) on every image, sequentially, CPU."""
    import cv2
    import torch
    from ultralytics import YOLO

    from .detcache import CacheSpec, posthoc_filter

    torch.set_num_threads(max(1, torch.get_num_threads()))
    model = YOLO(str(model_path))
    spec = CacheSpec(conf_floor=CACHE["conf"], max_det=CACHE["max_det"])
    rows, live_rows, speeds, live_speeds, wall = [], [], [], [], []
    mismatches, inexact = [], []
    first = cv2.imread(str(images_dir / file_names[0]))
    for _ in range(warmup):
        model.predict(first, verbose=False, **CACHE)
        model.predict(first, verbose=False, **LIVE)
    for k, name in enumerate(file_names):
        image = cv2.imread(str(images_dir / name))
        if image is None:
            raise ScoringError(f"could not decode {name}")
        start = time.perf_counter()
        result = model.predict(image, verbose=False, **CACHE)[0]
        wall.append((time.perf_counter() - start) * 1000)
        data = result.boxes.data.cpu().numpy().astype(np.float32)
        rows.append(data)
        speeds.append(dict(result.speed, shape=list(image.shape[:2])))
        if live_check:
            live = model.predict(image, verbose=False, **LIVE)[0]
            live_speeds.append(dict(live.speed))
            expected, exact, reasons = posthoc_filter(data, spec, live_conf=LIVE["conf"],
                                                      live_max_det=LIVE["max_det"])
            got = live.boxes.data.cpu().numpy().astype(np.float32)
            live_rows.append(got)
            if not exact:
                inexact.append({"image": name, "reasons": reasons})
            if expected.shape != got.shape or not np.array_equal(expected, got):
                mismatches.append(name)
        if (k + 1) % 500 == 0:
            print(f"  {k + 1}/{len(file_names)} images", flush=True)
    return {"rows": rows, "live_rows": live_rows, "speeds": speeds, "live_speeds": live_speeds, "wall_ms": wall,
            "live_mismatches": mismatches, "posthoc_inexact": inexact, "peak_rss_mb": peak_rss_mb(),
            "names": dict(model.names)}


def latency_summary(speeds: list[dict], wall_ms: Optional[list[float]] = None) -> dict:
    out = {}
    for key in ("preprocess", "inference", "postprocess"):
        values = np.array([s[key] for s in speeds])
        out[key] = {"median_ms": float(np.median(values)), "p95_ms": float(np.percentile(values, 95)),
                    "mean_ms": float(values.mean())}
    total = np.array([s["preprocess"] + s["inference"] + s["postprocess"] for s in speeds])
    out["total"] = {"median_ms": float(np.median(total)), "p95_ms": float(np.percentile(total, 95)),
                    "max_ms": float(total.max())}
    if wall_ms:
        w = np.array(wall_ms)
        out["wall_per_call"] = {"median_ms": float(np.median(w)), "p95_ms": float(np.percentile(w, 95))}
    return out


# ---------------------------------------------------------------- evaluate
def to_coco_results(rows: list[np.ndarray], image_ids: list[int], cat_map: list[int]) -> list[dict]:
    """Detections in COCO results format; float32 corners -> float64 xywh is exact."""
    out = []
    for image_id, data in zip(image_ids, rows):
        for x1, y1, x2, y2, score, cls in data.astype(np.float64):
            out.append({"image_id": int(image_id), "category_id": cat_map[int(cls)],
                        "bbox": [x1, y1, x2 - x1, y2 - y1], "score": score})
    return out


def coco_eval(gt, results: list[dict], image_ids: list[int]):
    """Official COCOeval with standard parameters (maxDets 1/10/100, four area ranges)."""
    import contextlib
    import io

    from pycocotools.cocoeval import COCOeval

    with contextlib.redirect_stdout(io.StringIO()) as log:
        dt = gt.loadRes(results)
        ev = COCOeval(gt, dt, "bbox")
        ev.params.imgIds = list(image_ids)
        ev.evaluate()
        ev.accumulate()
        ev.summarize()
    names = ["AP", "AP50", "AP75", "AP_small", "AP_medium", "AP_large",
             "AR1", "AR10", "AR100", "AR_small", "AR_medium", "AR_large"]
    return ev, dict(zip(names, map(float, ev.stats))), log.getvalue()


def per_class_ap(ev, cat_ids: list[int]) -> dict:
    """Per-category AP from COCOeval precision [T, R, K, A, M] at maxDets=100."""
    p = ev.eval["precision"]
    areas = ev.params.areaRngLbl
    m = ev.params.maxDets.index(100)
    out = {}
    for cid in cat_ids:
        k = ev.params.catIds.index(cid)
        row = {}
        for a, label in enumerate(areas):
            pk = p[:, :, k, a, m]
            key = "" if label == "all" else f"_{label}"
            row[f"ap50_95{key}"] = float(np.mean(pk[pk > -1])) if np.any(pk > -1) else None
            p50 = pk[0]
            row[f"ap50{key}"] = float(np.mean(p50[p50 > -1])) if np.any(p50 > -1) else None
        out[cid] = row
    return out


def lab_frames(gt, rows: list[np.ndarray], image_ids: list[int], names: dict, *, top_per_class: Optional[int] = None):
    """Lab-scorer frames: crowd annotations become same-class ignore regions."""
    from .schema import Frame, GroundTruth, Prediction

    cat_name = {c["id"]: c["name"] for c in gt.loadCats(gt.getCatIds())}
    frames = []
    for image_id, data in zip(image_ids, rows):
        gts = []
        for ann in gt.loadAnns(gt.getAnnIds(imgIds=[image_id], iscrowd=None)):
            x, y, w, h = ann["bbox"]
            if w <= 0 or h <= 0:
                continue
            gts.append(GroundTruth(cat_name[ann["category_id"]], (x, y, x + w, y + h), ignore=bool(ann["iscrowd"])))
        preds = [Prediction(names[int(c)], (float(a), float(b), float(cc), float(d)), float(s))
                 for a, b, cc, d, s, c in data]
        if top_per_class is not None:
            keep, count = [], Counter()
            for p in sorted(preds, key=lambda p: -p.score):  # stable, as COCO's mergesort
                if count[p.label] < top_per_class:
                    keep.append(p)
                    count[p.label] += 1
            order = {id(p): i for i, p in enumerate(preds)}
            preds = sorted(keep, key=lambda p: order[id(p)])
        frames.append(Frame(str(image_id), tuple(gts), tuple(preds)))
    return frames


def size_bin(area: float) -> str:
    for label, (lo, hi) in SIZE_BINS.items():
        if lo <= area < hi:
            return label
    return "large"


def operating_point_analysis(gt, cache_rows, live_rows, image_ids, names, classes) -> dict:
    """Per class at the live setting: TP/FP/FN, recall by size, miss and FP causes, calibration."""
    from .detection import FP, IGNORED, TP, match_frame
    from .schema import iou

    cat_name = {c["id"]: c["name"] for c in gt.loadCats(gt.getCatIds())}
    stats = {c: defaultdict(int) for c in classes}
    per_image = {c: [] for c in classes}  # (tp, fp, gt) per image, for bootstrap
    confusions = {c: {"missed_as": Counter(), "false_from": Counter()} for c in classes}
    scores = {c: [] for c in classes}  # (score, is_tp) of live detections
    examples = {c: defaultdict(list) for c in classes}
    for image_id, full, live in zip(image_ids, cache_rows, live_rows):
        anns = [a for a in gt.loadAnns(gt.getAnnIds(imgIds=[image_id], iscrowd=None))
                if a["bbox"][2] > 0 and a["bbox"][3] > 0]
        frame = lab_frames(gt, [live], [image_id], names)[0]
        matches = match_frame(frame, 0.5)
        matched_gt = {m.gt_index for m in matches if m.outcome == TP}
        live_boxes = [(names[int(r[5])], tuple(map(float, r[:4])), float(r[4])) for r in live]
        full_boxes = [(names[int(r[5])], tuple(map(float, r[:4])), float(r[4])) for r in full]
        image_counts = {c: [0, 0, 0] for c in classes}
        for m in matches:
            label = frame.predictions[m.index].label
            if label not in stats:
                continue
            scores[label].append((m.score, m.outcome == TP))
            if m.outcome == TP:
                stats[label]["tp"] += 1
                image_counts[label][0] += 1
            elif m.outcome == FP:
                stats[label]["fp"] += 1
                image_counts[label][1] += 1
                box = frame.predictions[m.index].box
                overlaps = [(iou(box, g.box), g) for g in frame.ground_truth if not g.ignore]
                same = max((o for o, g in overlaps if g.label == label), default=0.0)
                other = max(((o, g.label) for o, g in overlaps if g.label != label), default=(0.0, None))
                if same >= 0.5:
                    cause = "duplicate"
                elif other[0] >= 0.5:
                    cause = "wrong_class"
                    confusions[label]["false_from"][other[1]] += 1
                elif same >= 0.1:
                    cause = "localisation"
                else:
                    cause = "background"
                stats[label][f"fp_{cause}"] += 1
                if len(examples[label][f"fp_{cause}"]) < 40:
                    examples[label][f"fp_{cause}"].append({"image_id": image_id, "box": list(box),
                                                          "score": round(m.score, 3)})
            else:
                stats[label]["ignored_in_crowd"] += 1
        for g_index, (g, ann) in enumerate(zip(frame.ground_truth, anns)):
            if g.ignore or g.label not in stats:
                continue
            label, bucket = g.label, size_bin(ann["area"])
            stats[label]["gt"] += 1
            stats[label][f"gt_{bucket}"] += 1
            image_counts[label][2] += 1
            if g_index in matched_gt:
                stats[label][f"tp_{bucket}"] += 1
                continue
            # Why was this object missed at the live setting? First applicable cause.
            same_full = [s for l, b, s in full_boxes if l == label and iou(b, g.box) >= 0.5]
            wrong = [(l, s) for l, b, s in live_boxes if l != label and iou(b, g.box) >= 0.5]
            near = [s for l, b, s in live_boxes if l == label and 0.1 <= iou(b, g.box) < 0.5]
            if any(s > LIVE["conf"] for s in same_full):
                cause = "dropped_by_10_detection_cap"
            elif same_full:
                cause = "low_confidence"
            elif wrong:
                cause = "wrong_class"
                confusions[label]["missed_as"][max(wrong, key=lambda w: w[1])[0]] += 1
            elif near:
                cause = "localisation"
            elif bucket == "small":
                cause = "small_not_detected"
            else:
                cause = "not_recognised"
            stats[label][f"miss_{cause}"] += 1
            if len(examples[label][f"miss_{cause}"]) < 40:
                examples[label][f"miss_{cause}"].append({
                    "image_id": image_id, "box": list(g.box), "area": ann["area"],
                    "best_same_class_score": round(max(same_full), 3) if same_full else None})
        for c in classes:
            if any(image_counts[c]):
                per_image[c].append(tuple(image_counts[c]))
    return {"stats": {c: dict(v) for c, v in stats.items()}, "per_image": per_image,
            "confusions": {c: {k: dict(v.most_common(5)) for k, v in d.items()} for c, d in confusions.items()},
            "scores": scores, "examples": {c: dict(v) for c, v in examples.items()}}


def bootstrap_pr(per_image: list[tuple[int, int, int]], n_images: int, seed: int = 0,
                 resamples: int = 2000) -> dict:
    """95% image-level bootstrap intervals for precision and recall (images without the class count as zeros)."""
    if not per_image:
        return {"precision": None, "recall": None}
    arr = np.zeros((n_images, 3))
    arr[: len(per_image)] = np.array(per_image, dtype=float)
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, n_images, size=(resamples, n_images))
    sums = arr[idx].sum(axis=1)
    tp, fp, g = sums[:, 0], sums[:, 1], sums[:, 2]
    with np.errstate(invalid="ignore", divide="ignore"):
        prec = np.where(tp + fp > 0, tp / (tp + fp), np.nan)
        rec = np.where(g > 0, tp / g, np.nan)
    def ci(v):
        v = v[~np.isnan(v)]
        return [float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))] if v.size else None
    return {"precision": ci(prec), "recall": ci(rec)}


def calibration_table(scores: list[tuple[float, bool]], edges=(0.55, 0.65, 0.75, 0.85, 0.95, 1.0001)) -> list[dict]:
    rows = []
    for lo, hi in zip(edges[:-1], edges[1:]):
        members = [(s, t) for s, t in scores if lo < s <= hi or (lo == edges[0] and s == lo)]
        rows.append({"score_range": [lo, min(hi, 1.0)], "detections": len(members),
                     "mean_score": float(np.mean([s for s, _ in members])) if members else None,
                     "precision": float(np.mean([t for _, t in members])) if members else None})
    return rows
