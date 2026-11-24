"""Coordinate frames, explicitly tagged. Nothing here converts between frames implicitly.

Frames (see docs/SS-SPATIAL-001-IMPLEMENTATION.md, "Coordinate conventions"):

IMAGE        pixels; origin at the top-left corner of the top-left pixel;
             +x right, +y down; valid range x in [0, width], y in [0, height].
NORMALISED   unitless; u = x / width, v = y / height; origin top-left;
             +u right, +v down; valid range [0, 1].
ANGULAR      camera-relative directions in degrees from the optical axis:
             azimuth  + = right of the optical axis (wearer's right if the camera faces forward)
             elevation + = above the optical axis.
             An angle is a direction, never a distance.
CAMERA_3D    metres; origin at the camera's optical centre; +x right, +y up,
             +z forward along the optical axis (right-handed). Requires depth.
WORLD        reserved. Requires a camera pose (for example an IMU); no
             transformation exists in this milestone, so nothing is ever
             produced in this frame.

Every value type carries its frame. Functions that combine two values check
that the frames match and raise CoordinateFrameError otherwise.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from enum import Enum
from typing import Optional

from .errors import CoordinateFrameError, ValidationError

#: Overshoot (pixels) that input validation reports as "marginal" rather than "out of frame".
EDGE_TOLERANCE_PX = 1.0
#: The angular convention used by every AngularPosition and AngularExtent (see calibration.py).
ANGLE_CONVENTION = "azimuth=atan2(dx,1); elevation=atan2(dy,sqrt(dx^2+1)) (spherical, azimuth first)"


class Frame(str, Enum):
    IMAGE = "image"
    NORMALISED = "normalised"
    ANGULAR = "angular"
    CAMERA_3D = "camera_3d"
    WORLD = "world"


UNITS = {
    Frame.IMAGE: "px",
    Frame.NORMALISED: "1",
    Frame.ANGULAR: "deg",
    Frame.CAMERA_3D: "m",
    Frame.WORLD: "m",
}


def finite(value: object, name: str) -> float:
    """Return value as a finite float, or raise ValidationError."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValidationError(f"{name} must be a number, got {type(value).__name__}")
    value = float(value)
    if not math.isfinite(value):
        raise ValidationError(f"{name} must be finite, got {value!r}")
    return value


def require_frame(expected: Frame, *values: object) -> None:
    for value in values:
        frame = getattr(value, "frame", None)
        if frame is not expected:
            raise CoordinateFrameError(
                f"expected a value in the {expected.value!r} frame, got {getattr(frame, 'value', frame)!r}")


@dataclass(frozen=True)
class Interval:
    """A closed interval [low, high]. A point value has low == high, stated explicitly."""

    low: float
    high: float

    def __post_init__(self) -> None:
        low, high = finite(self.low, "interval low"), finite(self.high, "interval high")
        if low > high:
            raise ValidationError(f"interval low {low} exceeds high {high}")
        object.__setattr__(self, "low", low)
        object.__setattr__(self, "high", high)

    @property
    def width(self) -> float:
        return self.high - self.low

    def contains(self, value: float) -> bool:
        return self.low <= value <= self.high

    def as_dict(self) -> dict:
        return {"low": self.low, "high": self.high}


@dataclass(frozen=True)
class FrameSize:
    width: int
    height: int

    def __post_init__(self) -> None:
        for name in ("width", "height"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
                raise ValidationError(f"frame {name} must be a positive integer, got {value!r}")

    def as_dict(self) -> dict:
        return {"width": self.width, "height": self.height}


@dataclass(frozen=True)
class ImageBox:
    """An axis-aligned box in IMAGE pixels, tied to the frame size it was measured in."""

    x1: float
    y1: float
    x2: float
    y2: float
    size: FrameSize
    clipped: bool = False      # True if the detector box extended past the frame and was clipped
    overshoot_px: float = 0.0  # how far the detector box extended past the frame (0 if not clipped)
    frame: Frame = Frame.IMAGE

    def __post_init__(self) -> None:
        if self.frame is not Frame.IMAGE:
            raise CoordinateFrameError("ImageBox is always in the image frame")
        if finite(self.overshoot_px, "overshoot_px") < 0 or (self.overshoot_px > 0) != bool(self.clipped):
            raise ValidationError("overshoot_px must be > 0 exactly when the box is clipped")
        x1, y1, x2, y2 = (finite(getattr(self, k), f"box {k}") for k in ("x1", "y1", "x2", "y2"))
        if not (x2 > x1 and y2 > y1):
            raise ValidationError(f"box must have positive area: {(x1, y1, x2, y2)}")
        w, h = self.size.width, self.size.height
        if x1 < 0 or y1 < 0 or x2 > w or y2 > h:
            raise ValidationError(f"box {(x1, y1, x2, y2)} lies outside the {w}x{h} frame")
        for k, v in zip(("x1", "y1", "x2", "y2"), (x1, y1, x2, y2)):
            object.__setattr__(self, k, v)

    @classmethod
    def from_detector(cls, bbox, size: FrameSize, tolerance: float = EDGE_TOLERANCE_PX) -> "ImageBox":
        """Geometry for a detector box that second_sight_core accepted.

        The core accepts any finite, positive-area box, including boxes that extend past
        the frame. Such a box is CLIPPED to the frame for geometry and FLAGGED: `clipped`
        is True and `overshoot_px` records how far it extended (the raw box is kept in
        provenance). A box with no overlap with the frame at all is refused. `tolerance`
        is kept for compatibility: overshoot up to it is still flagged, never hidden.
        """
        try:
            x1, y1, x2, y2 = (finite(v, "box coordinate") for v in bbox)
        except (TypeError, ValueError) as error:
            if isinstance(error, ValidationError):
                raise
            raise ValidationError(f"box must be four numbers, got {bbox!r}") from error
        if not (x2 > x1 and y2 > y1):
            raise ValidationError(f"box must have positive area: {(x1, y1, x2, y2)}")
        w, h = size.width, size.height
        cx1, cy1, cx2, cy2 = max(0.0, x1), max(0.0, y1), min(float(w), x2), min(float(h), y2)
        if not (cx2 > cx1 and cy2 > cy1):
            raise ValidationError(f"box {(x1, y1, x2, y2)} does not overlap the {w}x{h} frame")
        overshoot = max(0.0, -x1, -y1, x2 - w, y2 - h)
        return cls(cx1, cy1, cx2, cy2, size, clipped=overshoot > 0, overshoot_px=overshoot)

    @property
    def centre(self) -> tuple[float, float]:
        return ((self.x1 + self.x2) / 2.0, (self.y1 + self.y2) / 2.0)

    @property
    def width(self) -> float:
        return self.x2 - self.x1

    @property
    def height(self) -> float:
        return self.y2 - self.y1

    def normalised(self) -> "NormalisedBox":
        w, h = float(self.size.width), float(self.size.height)
        return NormalisedBox(self.x1 / w, self.y1 / h, self.x2 / w, self.y2 / h)

    def as_dict(self) -> dict:
        return {"frame": self.frame.value, "unit": "px", "x1": self.x1, "y1": self.y1, "x2": self.x2,
                "y2": self.y2, "frame_size": self.size.as_dict(), "clipped": self.clipped,
                "overshoot_px": self.overshoot_px}


@dataclass(frozen=True)
class NormalisedBox:
    u1: float
    v1: float
    u2: float
    v2: float
    frame: Frame = Frame.NORMALISED

    def __post_init__(self) -> None:
        if self.frame is not Frame.NORMALISED:
            raise CoordinateFrameError("NormalisedBox is always in the normalised frame")
        values = [finite(getattr(self, k), f"normalised {k}") for k in ("u1", "v1", "u2", "v2")]
        if any(v < 0.0 or v > 1.0 for v in values):
            raise ValidationError(f"normalised coordinates must lie in [0, 1]: {values}")
        if not (values[2] > values[0] and values[3] > values[1]):
            raise ValidationError(f"normalised box must have positive area: {values}")

    @property
    def centre(self) -> tuple[float, float]:
        return ((self.u1 + self.u2) / 2.0, (self.v1 + self.v2) / 2.0)

    def as_dict(self) -> dict:
        return {"frame": self.frame.value, "unit": "1", "u1": self.u1, "v1": self.v1, "u2": self.u2, "v2": self.v2}


@dataclass(frozen=True)
class AngularPosition:
    """A camera-relative direction. Not a distance. Uncertainty may be unknown (None)."""

    azimuth_deg: float
    elevation_deg: float
    azimuth_interval: Optional[Interval]   # None = uncertainty unknown
    elevation_interval: Optional[Interval]
    calibration_id: str
    uncertainty_method: str = "unknown: not stated"   # how the intervals were obtained, or why they are unknown
    frame: Frame = Frame.ANGULAR

    def __post_init__(self) -> None:
        if self.frame is not Frame.ANGULAR:
            raise CoordinateFrameError("AngularPosition is always in the angular frame")
        if not isinstance(self.uncertainty_method, str) or not self.uncertainty_method.strip():
            raise ValidationError("uncertainty_method must be stated")
        if (self.azimuth_interval is None) != (self.elevation_interval is None):
            raise ValidationError("azimuth and elevation uncertainty must be both known or both unknown")
        if (self.azimuth_interval is None) != self.uncertainty_method.startswith("unknown"):
            raise ValidationError("uncertainty_method must start with 'unknown' exactly when intervals are absent")
        az = finite(self.azimuth_deg, "azimuth")
        el = finite(self.elevation_deg, "elevation")
        if not (-90.0 < az < 90.0 and -90.0 < el < 90.0):
            raise ValidationError(f"angles must lie in (-90, 90) degrees: azimuth {az}, elevation {el}")
        for name, interval, value in (("azimuth", self.azimuth_interval, az), ("elevation", self.elevation_interval, el)):
            if interval is not None and not interval.contains(value):
                raise ValidationError(f"{name} {value} lies outside its own interval {interval}")

    @property
    def uncertainty_known(self) -> bool:
        return self.azimuth_interval is not None and self.elevation_interval is not None

    def as_dict(self) -> dict:
        return {"frame": self.frame.value, "unit": "deg", "azimuth": self.azimuth_deg,
                "elevation": self.elevation_deg,
                "azimuth_interval": self.azimuth_interval.as_dict() if self.azimuth_interval else None,
                "elevation_interval": self.elevation_interval.as_dict() if self.elevation_interval else None,
                "uncertainty": "bounded" if self.uncertainty_known else "unknown",
                "uncertainty_method": self.uncertainty_method, "convention": ANGLE_CONVENTION,
                "calibration_id": self.calibration_id}


@dataclass(frozen=True)
class AngularExtent:
    """Angular span of a box: left/right azimuth through the box centre row, top/bottom
    elevation through the box centre column (spherical convention). No uncertainty is
    computed for extents; it is reported as unknown."""

    left_deg: float
    right_deg: float
    top_deg: float
    bottom_deg: float
    calibration_id: str
    frame: Frame = Frame.ANGULAR

    def __post_init__(self) -> None:
        values = [finite(getattr(self, k), k) for k in ("left_deg", "right_deg", "top_deg", "bottom_deg")]
        if not (values[1] > values[0] and values[2] > values[3]):
            raise ValidationError(f"angular extent must have positive width and height: {values}")

    @property
    def width_deg(self) -> float:
        return self.right_deg - self.left_deg

    @property
    def height_deg(self) -> float:
        return self.top_deg - self.bottom_deg

    def as_dict(self) -> dict:
        return {"frame": self.frame.value, "unit": "deg", "left": self.left_deg, "right": self.right_deg,
                "top": self.top_deg, "bottom": self.bottom_deg, "width": self.width_deg,
                "height": self.height_deg, "uncertainty": "unknown",
                "uncertainty_reason": "extent bounds are not computed", "convention": ANGLE_CONVENTION,
                "calibration_id": self.calibration_id}


def to_normalised(x: float, y: float, size: FrameSize) -> tuple[float, float]:
    """IMAGE pixel -> NORMALISED. Refuses points outside the frame."""
    x, y = finite(x, "x"), finite(y, "y")
    if not (0.0 <= x <= size.width and 0.0 <= y <= size.height):
        raise ValidationError(f"point {(x, y)} lies outside the {size.width}x{size.height} frame")
    return x / size.width, y / size.height
