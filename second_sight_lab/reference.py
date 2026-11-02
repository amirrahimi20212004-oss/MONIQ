"""Adapters that score lab fixtures with independent reference implementations.

Used only to validate our scorers (SS-003A); never by the runtime. Requires
the pinned packages in requirements-lab.txt (pycocotools, trackeval, scipy).

Detection: pycocotools COCOeval, bbox mode. Our ignore regions become COCO
crowd annotations (iscrowd=1, matched by intersection over detection area,
reusable); a "*" region becomes one crowd box per category. Unannotated
frames are not representable in COCO and are left out of both inputs.

Tracking: TrackEval's own MOTChallenge loader, IoU, distractor
preprocessing, CLEAR and Identity metrics, run on temporary MOT-format files.
Our objects become class 1 (pedestrian); ignore regions become class 8
(distractor). Coordinates are written with repr() so they round-trip
exactly; fixtures should use integer or dyadic coordinates because MOT files
store x, y, w, h and the conversion back to corners is floating-point.
"""

from __future__ import annotations

import contextlib
import io
import tempfile
from pathlib import Path
from typing import Iterable, Optional

import numpy as np

from .detection import IGNORE_ANY_CLASS, IOU_THRESHOLDS
from .errors import ScoringError
from .schema import Frame


def _quiet():
    return contextlib.redirect_stdout(io.StringIO())


def _xywh(box) -> list[float]:
    x0, y0, x1, y1 = (float(v) for v in box)
    return [x0, y0, x1 - x0, y1 - y0]


def coco_reference(
    frames: Iterable[Frame],
    *,
    iou_thresholds: Optional[np.ndarray] = None,
    max_dets: int = 10**9,
    area_ranges: Optional[dict[str, tuple[float, float]]] = None,
) -> dict:
    """Per-class AP from pycocotools. Returns {area_label: {label: {ap50, ap50_95}}}."""
    from pycocotools.coco import COCO
    from pycocotools.cocoeval import COCOeval

    frames = [f for f in frames if f.annotated]
    labels = sorted(
        {g.label for f in frames for g in f.ground_truth if g.label != IGNORE_ANY_CLASS}
        | {p.label for f in frames for p in f.predictions}
    )
    cat = {label: k + 1 for k, label in enumerate(labels)}
    images, gts, dts = [], [], []
    for img_id, f in enumerate(frames, start=1):
        images.append({"id": img_id, "width": 10**6, "height": 10**6})
        for g in f.ground_truth:
            targets = labels if g.label == IGNORE_ANY_CLASS else [g.label]
            for label in targets:
                bbox = _xywh(g.box)
                gts.append({"id": len(gts) + 1, "image_id": img_id, "category_id": cat[label],
                            "bbox": bbox, "area": bbox[2] * bbox[3], "iscrowd": int(g.ignore)})
        for p in f.predictions:
            dts.append({"image_id": img_id, "category_id": cat[p.label],
                        "bbox": _xywh(p.box), "score": float(p.score)})
    with _quiet():
        coco_gt = COCO()
        coco_gt.dataset = {"images": images, "annotations": gts,
                           "categories": [{"id": v, "name": k} for k, v in cat.items()]}
        coco_gt.createIndex()
        if dts:
            coco_dt = coco_gt.loadRes(dts)
        else:
            coco_dt = COCO()
            coco_dt.dataset = {"images": images, "annotations": [], "categories": coco_gt.dataset["categories"]}
            coco_dt.createIndex()
        ev = COCOeval(coco_gt, coco_dt, "bbox")
        ev.params.imgIds = [im["id"] for im in images]
        ev.params.maxDets = [max_dets]
        if iou_thresholds is not None:
            ev.params.iouThrs = np.asarray(iou_thresholds, dtype=float)
        ranges = area_ranges or {"all": (0.0, 1e10)}
        ev.params.areaRng = [list(r) for r in ranges.values()]
        ev.params.areaRngLbl = list(ranges)
        ev.evaluate()
        ev.accumulate()
    precision = ev.eval["precision"]  # [T, R, K, A, M]
    thresholds = list(ev.params.iouThrs)
    i50 = next((i for i, t in enumerate(thresholds) if abs(t - 0.5) < 1e-12), None)
    out: dict = {}
    for a, area_label in enumerate(ranges):
        per_class = {}
        for label, cid in cat.items():
            k = ev.params.catIds.index(cid)
            pk = precision[:, :, k, a, 0]
            if np.all(pk == -1):
                per_class[label] = {"ap50": None, "ap50_95": None}
                continue
            per_class[label] = {
                "ap50": float(np.mean(pk[i50])) if i50 is not None else None,
                "ap50_95": float(np.mean(pk[pk > -1])),
            }
        defined = [c for c in per_class.values() if c["ap50"] is not None]
        out[area_label] = {
            "per_class": per_class,
            "map50": float(np.mean([c["ap50"] for c in defined])) if defined else None,
            "map50_95": float(np.mean([c["ap50_95"] for c in defined])) if defined else None,
        }
    return out


def trackeval_reference(frames: Iterable[Frame], *, label: Optional[str] = None) -> dict:
    """CLEAR and Identity from TrackEval's MOTChallenge pipeline on one sequence."""
    from trackeval.datasets import MotChallenge2DBox
    from trackeval.metrics import CLEAR, Identity

    frames = [f for f in frames if f.annotated]
    if not frames:
        raise ScoringError("no annotated frames in sequence")
    gt_map: dict = {}
    trk_map: dict = {}
    gt_rows, trk_rows = [], []
    distractor_id = 10**6
    for t, f in enumerate(frames, start=1):
        for g in f.ground_truth:
            if g.ignore:
                distractor_id += 1
                gt_rows.append((t, distractor_id, *_xywh(g.box), 1, 8, 1.0))
            elif label is None or g.label == label:
                gid = gt_map.setdefault(g.track_id, len(gt_map) + 1)
                gt_rows.append((t, gid, *_xywh(g.box), 1, 1, 1.0))
        for p in f.predictions:
            if label is None or p.label == label:
                tid = trk_map.setdefault(p.track_id, len(trk_map) + 1)
                trk_rows.append((t, tid, *_xywh(p.box), float(p.score), -1, -1, -1))

    def write(path: Path, rows) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(",".join(repr(v) if isinstance(v, float) else str(v) for v in r) + "\n"
                                for r in rows))

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        write(root / "gt" / "seq" / "gt" / "gt.txt", gt_rows)
        write(root / "trk" / "lab" / "data" / "seq.txt", trk_rows)
        config = {
            "GT_FOLDER": str(root / "gt"), "TRACKERS_FOLDER": str(root / "trk"),
            "OUTPUT_FOLDER": str(root / "out"), "TRACKERS_TO_EVAL": ["lab"],
            "BENCHMARK": "MOT17", "SKIP_SPLIT_FOL": True, "SEQ_INFO": {"seq": len(frames)},
            "PRINT_CONFIG": False, "DO_PREPROC": True,
        }
        with _quiet():
            dataset = MotChallenge2DBox(config)
            raw = dataset.get_raw_seq_data("lab", "seq")
            data = dataset.get_preprocessed_seq_data(raw, "pedestrian")
            clear_metric = CLEAR({"PRINT_CONFIG": False})
            clear = clear_metric.eval_sequence(data)
            # TrackEval returns early (skipping final fields such as MOTA) for a
            # sequence with no GT or no tracker boxes; its sequence combination
            # recomputes them from the summed counts (SS-003A discrepancy D5).
            combined = clear_metric.combine_sequences({"seq": clear})
            ident = Identity({"PRINT_CONFIG": False}).eval_sequence(data)
    return {
        "clear": {
            "TP": int(clear["CLR_TP"]), "FN": int(clear["CLR_FN"]), "FP": int(clear["CLR_FP"]),
            "IDSW": int(clear["IDSW"]), "Frag": int(clear["Frag"]),
            "MT": int(clear["MT"]), "PT": int(clear["PT"]), "ML": int(clear["ML"]),
            "MOTA": float(clear["MOTA"]), "MOTP": float(clear["MOTP"]),
            "MOTA_combined": float(combined["MOTA"]),
        },
        "identity": {
            "IDTP": int(ident["IDTP"]), "IDFN": int(ident["IDFN"]), "IDFP": int(ident["IDFP"]),
            "IDF1": float(ident["IDF1"]), "IDP": float(ident["IDP"]), "IDR": float(ident["IDR"]),
        },
    }


__all__ = ["coco_reference", "trackeval_reference", "IOU_THRESHOLDS"]
