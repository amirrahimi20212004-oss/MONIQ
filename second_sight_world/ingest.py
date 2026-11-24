"""Validate detector output BEFORE it reaches TrackMemory, and say why anything is refused.

TrackMemory already drops non-finite or zero-area detections silently
(second_sight_core.memory._valid_detection). The world model needs the
reasons for its provenance, so this module checks the same things, and a few
more, and reports every rejection. It never alters an accepted detection:
accepted items are passed on as the original RawDetection objects.
"""

from __future__ import annotations

import math
from typing import Iterable

from second_sight_core import RawDetection

from .coords import EDGE_TOLERANCE_PX, FrameSize

_DICT_KEYS = {"label", "confidence", "bbox", "tracker_id"}


def _reason(item: object, size: FrameSize, tolerance: float):
    """Return (RawDetection, None) if valid, else (None, reason)."""
    if isinstance(item, dict):
        if "confidence" not in item:
            return None, "missing confidence (never defaulted)"
        missing = {"label", "bbox"} - set(item)
        if missing:
            return None, f"missing field(s) {sorted(missing)}"
        extra = set(item) - _DICT_KEYS
        if extra:
            return None, f"unexpected field(s) {sorted(extra)}"
        label, confidence, bbox, tracker_id = item["label"], item["confidence"], item["bbox"], item.get("tracker_id")
    elif isinstance(item, RawDetection):
        label, confidence, bbox, tracker_id = item.label, item.confidence, item.bbox, item.tracker_id
    else:
        return None, f"unsupported detection type {type(item).__name__}"
    if not isinstance(label, str) or not label.strip():
        return None, "label must be a non-empty string"
    if confidence is None:
        return None, "missing confidence (never defaulted)"
    if isinstance(confidence, bool) or not isinstance(confidence, (int, float)) or not math.isfinite(confidence):
        return None, f"confidence must be a finite number, got {confidence!r}"
    if not 0.0 <= confidence <= 1.0:
        return None, f"confidence {confidence} outside [0, 1]"
    try:
        values = tuple(bbox)
    except TypeError:
        return None, f"bbox must be four numbers, got {bbox!r}"
    if len(values) != 4 or any(isinstance(v, bool) or not isinstance(v, (int, float)) for v in values):
        return None, f"bbox must be four numbers, got {bbox!r}"
    if not all(math.isfinite(v) for v in values):
        return None, "bbox contains a non-finite value"
    x1, y1, x2, y2 = values
    if not (x2 > x1 and y2 > y1):
        return None, "bbox has no area"
    if x1 < -tolerance or y1 < -tolerance or x2 > size.width + tolerance or y2 > size.height + tolerance:
        return None, f"bbox lies outside the {size.width}x{size.height} frame"
    if tracker_id is not None and (isinstance(tracker_id, bool) or not isinstance(tracker_id, int)):
        return None, f"tracker_id must be an integer or absent, got {tracker_id!r}"
    if isinstance(item, RawDetection):
        return item, None
    return RawDetection(label, float(confidence), (float(x1), float(y1), float(x2), float(y2)), tracker_id), None


def validate_detections(items: Iterable[object], size: FrameSize,
                        tolerance: float = EDGE_TOLERANCE_PX) -> tuple[list, tuple]:
    """Return (accepted RawDetections in input order, ((index, reason), ...)).

    Exact duplicates (same label, confidence, box and tracker id within one
    frame) are kept once; the repeats are reported as rejected.
    """
    accepted: list = []
    rejected: list = []
    seen: set = set()
    if items is None:
        return [], ((-1, "detector produced no output object (None)"),)
    for index, item in enumerate(items):
        detection, reason = _reason(item, size, tolerance)
        if detection is None:
            rejected.append((index, reason))
            continue
        key = (detection.label, detection.confidence, tuple(detection.bbox), detection.tracker_id)
        if key in seen:
            rejected.append((index, "exact duplicate of an earlier detection in this frame"))
            continue
        seen.add(key)
        accepted.append(detection)
    return accepted, tuple(rejected)
