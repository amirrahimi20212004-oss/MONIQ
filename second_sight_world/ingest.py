"""Inspect detector output and REPORT on it, without changing what TrackMemory receives (SS-SPATIAL-002).

The original pipeline (second_sight_v03.Pipeline) passes every RawDetection from
extract_raw_detections straight to TrackMemory.update, which applies its own rule
(second_sight_core.memory._valid_detection: finite box and confidence, positive
area, confidence in [0, 1]) and silently drops the rest.

To preserve that behaviour exactly, `inspect_detections`:
- passes EVERY RawDetection through unchanged, in order, to TrackMemory (including
  ones the core will drop, duplicates, and boxes past the frame edge);
- reports, as structured diagnostics, what the core will drop and why, exact
  duplicates, boxes that extend past the frame, and irregular types the core
  tolerates (for example an integer-valued float tracker id);
- converts well-formed dict detections (a convenience format the original pipeline
  never produces) to RawDetection; malformed dicts and non-detection objects are
  refused with a diagnostic and not passed on (the original pipeline would raise on
  them inside TrackMemory).

The core's own validity rule is imported, not re-implemented, so the report cannot
disagree with what the core does.
"""

from __future__ import annotations

import math
from typing import Iterable

from second_sight_core import RawDetection
from second_sight_core.memory import _valid_detection as core_accepts

from .coords import FrameSize
from .schema import Diagnostic

_DICT_KEYS = {"label", "confidence", "bbox", "tracker_id"}


def _number(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _dict_to_detection(item: dict):
    if "confidence" not in item:
        return None, "missing confidence (never defaulted)"
    missing = {"label", "bbox"} - set(item)
    if missing:
        return None, f"missing field(s) {sorted(missing)}"
    extra = set(item) - _DICT_KEYS
    if extra:
        return None, f"unexpected field(s) {sorted(extra)}"
    label, confidence, bbox, tracker_id = item["label"], item["confidence"], item["bbox"], item.get("tracker_id")
    if not isinstance(label, str) or not label.strip():
        return None, "label must be a non-empty string"
    if not _number(confidence) or not math.isfinite(confidence) or not 0.0 <= confidence <= 1.0:
        return None, f"confidence must be a finite number in [0, 1], got {confidence!r}"
    try:
        values = tuple(bbox)
    except TypeError:
        return None, f"bbox must be four numbers, got {bbox!r}"
    if len(values) != 4 or not all(_number(v) and math.isfinite(v) for v in values):
        return None, f"bbox must be four finite numbers, got {bbox!r}"
    if tracker_id is not None and (isinstance(tracker_id, bool) or not isinstance(tracker_id, int)):
        return None, f"tracker_id must be an integer or absent, got {tracker_id!r}"
    return RawDetection(label, float(confidence), tuple(float(v) for v in values), tracker_id), None


def _core_drop_reason(d: RawDetection) -> str:
    try:
        x1, y1, x2, y2 = d.bbox
        values = (x1, y1, x2, y2, d.confidence)
    except (TypeError, ValueError):
        return "bbox is not four values"
    if any(not _number(v) and not isinstance(v, bool) for v in values):
        return "non-numeric box or confidence"
    if any(isinstance(v, float) and not math.isfinite(v) for v in values):
        return "non-finite box or confidence"
    if not (x2 > x1 and y2 > y1):
        return "box has no area"
    return f"confidence {d.confidence} outside [0, 1]"


def inspect_detections(items: Iterable[object], size: FrameSize) -> tuple:
    """Return (detections for TrackMemory, diagnostics). RawDetections are passed through unchanged."""
    if items is None:
        return [], (Diagnostic("input_rejected", "input", "detector produced no output object (None)"),)
    passed: list = []
    diags: list = []
    seen: set = set()
    for index, item in enumerate(items):
        subject = f"input[{index}]"
        if isinstance(item, dict):
            detection, reason = _dict_to_detection(item)
            if detection is None:
                diags.append(Diagnostic("input_rejected", subject, reason))
                continue
        elif isinstance(item, RawDetection):
            detection = item
        else:
            diags.append(Diagnostic("input_rejected", subject,
                                    f"unsupported detection type {type(item).__name__}; not passed to TrackMemory"))
            continue
        passed.append(detection)
        try:
            accepted = core_accepts(detection)
        except (TypeError, ValueError):
            accepted = False
        if not accepted:
            diags.append(Diagnostic("input_dropped_by_core", subject,
                                    f"TrackMemory will drop this detection: {_core_drop_reason(detection)}"))
            continue
        irregular = []
        if not isinstance(detection.label, str) or not detection.label.strip():
            irregular.append(f"label {detection.label!r} is not a non-empty string")
        if isinstance(detection.confidence, bool):
            irregular.append("confidence is a boolean")
        if detection.tracker_id is not None and (isinstance(detection.tracker_id, bool)
                                                 or not isinstance(detection.tracker_id, int)):
            irregular.append(f"tracker_id {detection.tracker_id!r} is not an integer")
        if irregular:
            diags.append(Diagnostic("input_irregular", subject, "accepted by TrackMemory but irregular: "
                                    + "; ".join(irregular)))
        x1, y1, x2, y2 = detection.bbox
        overshoot = max(0.0, -x1, -y1, x2 - size.width, y2 - size.height)
        if overshoot > 0:
            overlaps = min(x2, size.width) > max(x1, 0.0) and min(y2, size.height) > max(y1, 0.0)
            diags.append(Diagnostic("input_out_of_frame", subject,
                                    f"box extends {overshoot:.3g} px past the {size.width}x{size.height} frame"
                                    + ("; it will be clipped and flagged" if overlaps
                                       else "; it has no overlap with the frame and cannot be placed")))
        try:
            key = (detection.label, detection.confidence, tuple(detection.bbox), detection.tracker_id)
            hash(key)
        except TypeError:
            continue
        if key in seen:
            diags.append(Diagnostic("input_duplicate", subject,
                                    "exact duplicate of an earlier detection in this frame (passed to TrackMemory, "
                                    "which reports duplicate tracker ids itself)"))
        seen.add(key)
    return passed, tuple(diags)


def validate_detections(items: Iterable[object], size: FrameSize) -> tuple:
    """Compatibility wrapper: (detections for TrackMemory, ((index, detail), ...)) from inspect_detections."""
    passed, diags = inspect_detections(items, size)
    return passed, tuple((d.subject, f"{d.kind}: {d.detail}") for d in diags)
