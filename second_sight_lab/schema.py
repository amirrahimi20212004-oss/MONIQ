"""Common annotation and prediction records, validated on construction."""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Optional

from .errors import ScoringError

Box = tuple[float, float, float, float]  # x1, y1, x2, y2 in pixels


def check_box(box: Box, where: str, allow_empty: bool = False) -> Box:
    """Validate a corner box. Predictions may be zero-area (detectors emit them
    after clipping to the image edge; they overlap nothing, as in pycocotools);
    ground truth must have positive area; inverted boxes are always errors."""
    if len(box) != 4:
        raise ScoringError(f"{where}: box must have 4 values, got {box!r}")
    x1, y1, x2, y2 = (float(v) for v in box)
    if not all(math.isfinite(v) for v in (x1, y1, x2, y2)):
        raise ScoringError(f"{where}: non-finite box {box!r}")
    if x2 < x1 or y2 < y1 or (not allow_empty and (x2 == x1 or y2 == y1)):
        raise ScoringError(f"{where}: empty or inverted box {box!r}")
    return (x1, y1, x2, y2)


@dataclass(frozen=True)
class GroundTruth:
    label: str
    box: Box
    track_id: Optional[str] = None
    # Ignore regions (crowds, unannotatable areas): predictions matched to
    # them are neither true nor false positives, and they need no match.
    ignore: bool = False

    def __post_init__(self) -> None:
        object.__setattr__(self, "box", check_box(self.box, f"ground truth {self.label}"))
        if not self.label:
            raise ScoringError("ground truth without a label")


@dataclass(frozen=True)
class Prediction:
    label: str
    box: Box
    score: float
    track_id: Optional[str] = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "box", check_box(self.box, f"prediction {self.label}", allow_empty=True))
        if not (0.0 <= self.score <= 1.0) or not math.isfinite(self.score):
            raise ScoringError(f"prediction score out of range: {self.score!r}")


@dataclass(frozen=True)
class Frame:
    """One annotated image or video frame.

    `annotated=False` marks a frame with no ground truth at all (e.g. sparse
    video annotation). Such frames are excluded from scoring, which is
    different from an annotated frame that contains no objects.
    """

    frame_id: str
    ground_truth: tuple[GroundTruth, ...] = ()
    predictions: tuple[Prediction, ...] = ()
    annotated: bool = True
    timestamp: Optional[float] = None
    meta: dict = field(default_factory=dict, compare=False, hash=False)

    def __post_init__(self) -> None:
        if not self.annotated and self.ground_truth:
            raise ScoringError(f"frame {self.frame_id}: unannotated frame has ground truth")


def iou(a: Box, b: Box) -> float:
    ix = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = ix * iy
    union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / union if union > 0 else 0.0


def ioa(pred: Box, region: Box) -> float:
    """Fraction of the prediction's area inside the region (for ignore regions)."""
    ix = max(0.0, min(pred[2], region[2]) - max(pred[0], region[0]))
    iy = max(0.0, min(pred[3], region[3]) - max(pred[1], region[1]))
    area = (pred[2] - pred[0]) * (pred[3] - pred[1])
    return ix * iy / area if area > 0 else 0.0
