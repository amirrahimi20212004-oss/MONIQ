"""Cached detections, post-hoc thresholding and offline ByteTrack replay.

Why a cache can reproduce live inference (ultralytics 8.4.192, utils/nms.py):
candidates are filtered with a strict `score > conf`, NMS is per class
(class offset, greedy by score), class filtering happens before NMS, and the
top `max_det` survivors are returned in descending score order. A box above
the live threshold can only be suppressed by a higher-scoring box of the same
class, which is also above the threshold, so running at a low floor and
filtering afterwards selects the same boxes, provided that:

  1. the cache floor <= live threshold;
  2. NMS is class-aware (agnostic=False);
  3. the cache was not truncated above the live threshold
     (fewer than cache max_det boxes, or its lowest score < live threshold);
  4. no score tie straddles the live max_det cut;
  5. NMS did not hit its time limit;
  6. identical model weights, image size, preprocessing and decoded frame.

`posthoc_filter` checks 1-4 and returns `exact=False` with reasons when it
cannot prove equivalence; such comparisons are labelled approximate.
5 and 6 are checked empirically by `compare_live_and_cached`, which is the
authoritative end-to-end test. Cached arrays are stored losslessly (float32
`.npz`), never rounded.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import numpy as np

from .errors import ScoringError


@dataclass(frozen=True)
class CacheSpec:
    conf_floor: float = 0.001
    max_det: int = 300
    agnostic: bool = False


def posthoc_filter(
    cached: np.ndarray,
    spec: CacheSpec,
    *,
    live_conf: float,
    live_max_det: int,
    live_classes: Optional[list[int]] = None,
    nms_time_limit_hit: bool = False,
) -> tuple[np.ndarray, bool, list[str]]:
    """Rows [x1, y1, x2, y2, score, cls] -> live-equivalent rows, exactness, reasons."""
    cached = np.asarray(cached, dtype=np.float32).reshape(-1, 6)
    reasons = []
    if spec.conf_floor > live_conf:
        reasons.append("cache floor above live threshold")
    if spec.agnostic:
        reasons.append("class-agnostic NMS: post-hoc class filtering not equivalent")
    if len(cached) >= spec.max_det and len(cached) and cached[:, 4].min() > live_conf:
        reasons.append("cache truncated at max_det above live threshold")
    if nms_time_limit_hit:
        reasons.append("NMS time limit hit while caching")
    if len(cached) > 1 and np.any(np.diff(cached[:, 4]) > 0):
        raise ScoringError("cached rows are not in NMS output order (descending score)")
    keep = cached[cached[:, 4] > live_conf]
    if live_classes is not None:
        keep = keep[np.isin(keep[:, 5], np.asarray(live_classes, dtype=np.float32))]
    if len(keep) > live_max_det and keep[live_max_det - 1, 4] == keep[live_max_det, 4]:
        reasons.append("score tie at the live max_det cut")
    keep = keep[:live_max_det]
    return keep, not reasons, reasons


class ByteTrackReplay:
    """Run Ultralytics' BYTETracker on cached detections, reproducing the
    `on_predict_postprocess_end` callback that `model.track` uses."""

    def __init__(self, tracker_yaml: str = "bytetrack.yaml") -> None:
        from ultralytics.trackers.byte_tracker import BYTETracker
        from ultralytics.utils import IterableSimpleNamespace, YAML
        from ultralytics.utils.checks import check_yaml

        cfg = IterableSimpleNamespace(**YAML.load(check_yaml(tracker_yaml)))
        if cfg.tracker_type != "bytetrack":
            raise ScoringError("only ByteTrack is supported in Phase 0")
        self.config = dict(vars(cfg))
        self.tracker = BYTETracker(args=cfg)

    def step(self, rows: np.ndarray, orig_shape: tuple[int, int]) -> list[tuple]:
        """Rows after post-hoc filtering -> what V0.3 would receive:
        list of (cls, score, (x1, y1, x2, y2), tracker_id or None)."""
        from ultralytics.engine.results import Boxes

        rows = np.asarray(rows, dtype=np.float32).reshape(-1, 6)
        boxes = Boxes(rows.copy(), orig_shape)
        tracks = self.tracker.update(boxes, None)
        if len(tracks) == 0:
            # Callback: hide everything while new tracks await confirmation,
            # otherwise pass the raw detections through without ids.
            if any(not t.is_activated for t in self.tracker.tracked_stracks):
                return []
            return [(int(box.cls[0]), float(box.conf[0]), tuple(float(v) for v in box.xyxy[0]), None)
                    for box in Boxes(torch_rows(rows), orig_shape)]
        # The callback writes tracker rows back through Results.update, which
        # clips boxes to the image with ops.clip_boxes on a float32 tensor.
        # Use the same functions so the arithmetic is identical.
        import torch
        from ultralytics.utils import ops

        rows_out = ops.clip_boxes(torch.as_tensor(tracks[:, :-1]), orig_shape)
        result_boxes = Boxes(rows_out, orig_shape)
        out = []
        for box in result_boxes:
            out.append((int(box.cls[0]), float(box.conf[0]),
                        tuple(float(v) for v in box.xyxy[0]), int(box.id[0])))
        return out


def torch_rows(rows: np.ndarray):
    import torch

    return torch.as_tensor(np.asarray(rows, dtype=np.float32))


def save_cache(path: Path, frames: list[np.ndarray], meta: dict) -> None:
    path = Path(path)
    if path.exists():
        raise ScoringError(f"cache exists: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    arrays = {f"f{i:06d}": np.asarray(a, dtype=np.float32).reshape(-1, 6) for i, a in enumerate(frames)}
    np.savez(path, **arrays, meta=np.array(repr(meta)))


def load_cache(path: Path) -> list[np.ndarray]:
    with np.load(path) as data:
        keys = sorted(k for k in data.files if k.startswith("f"))
        return [data[k] for k in keys]


def compare_live_and_cached(video: Path, model_path: Path, frames: int, *, live_conf: float = 0.55,
                            live_max_det: int = 10, imgsz: int = 640, spec: CacheSpec = CacheSpec()) -> dict:
    """Authoritative end-to-end equivalence test on decoded video frames.

    Path A (live): model.track exactly as second_sight_v03 calls it.
    Path B (cached): model.predict at the cache floor -> posthoc_filter ->
    ByteTrackReplay. Compared exactly (bitwise floats, ids, classes).
    """
    import cv2
    from ultralytics import YOLO

    live_model, cache_model = YOLO(str(model_path)), YOLO(str(model_path))
    replay = ByteTrackReplay()
    capture = cv2.VideoCapture(str(video))
    if not capture.isOpened():
        raise ScoringError(f"cannot open {video}")
    stats = {"frames": 0, "detector_exact": 0, "pipeline_exact": 0, "posthoc_provably_exact": 0,
             "first_mismatches": [], "boxes_compared": 0}
    try:
        for index in range(frames):
            ok, frame = capture.read()
            if not ok:
                break
            live = live_model.track(frame, persist=True, verbose=False, conf=live_conf,
                                    tracker="bytetrack.yaml", imgsz=imgsz, max_det=live_max_det)[0]
            live_rows = []
            for box in live.boxes:
                tid = int(box.id[0]) if box.id is not None else None
                live_rows.append((int(box.cls[0]), float(box.conf[0]),
                                  tuple(float(v) for v in box.xyxy[0]), tid))
            cached = cache_model.predict(frame, verbose=False, conf=spec.conf_floor,
                                         imgsz=imgsz, max_det=spec.max_det)[0].boxes.data.cpu().numpy()
            rows, exact, reasons = posthoc_filter(cached, spec, live_conf=live_conf, live_max_det=live_max_det)
            detector_only = live_model.predict(frame, verbose=False, conf=live_conf, imgsz=imgsz,
                                               max_det=live_max_det)[0].boxes.data.cpu().numpy()
            replayed = replay.step(rows, frame.shape[:2])
            stats["frames"] += 1
            stats["boxes_compared"] += len(live_rows)
            stats["posthoc_provably_exact"] += exact
            det_same = detector_only.shape == rows.shape and np.array_equal(detector_only, rows)
            pipe_same = live_rows == replayed
            stats["detector_exact"] += det_same
            stats["pipeline_exact"] += pipe_same
            if (not det_same or not pipe_same) and len(stats["first_mismatches"]) < 5:
                stats["first_mismatches"].append({"frame": index, "detector_same": det_same,
                                                  "pipeline_same": pipe_same, "reasons": reasons,
                                                  "live": live_rows[:3], "replayed": replayed[:3]})
    finally:
        capture.release()
    stats["tracker_config"] = replay.config
    stats["equivalent"] = (stats["frames"] > 0 and stats["detector_exact"] == stats["frames"]
                           and stats["pipeline_exact"] == stats["frames"])
    return stats
