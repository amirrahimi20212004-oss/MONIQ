"""Camera calibration and pixel -> camera-relative angle conversion.

A calibration gives DIRECTIONS only. It never provides depth or distance:
an object at 0.5 m and one at 50 m on the same pixel have the same angle.

Model: pinhole with optional Brown-Conrady distortion (k1, k2, p1, p2, k3),
in the convention used by OpenCV. Undistortion is iterative and only applied
when coefficients are given. The default for a calibration built from a field
of view is "no distortion model", which is recorded as such, not assumed zero.

Uncertainty: when the calibration states bounds on the focal lengths and the
principal point, and the caller states a bound on the pixel position, the
output angle carries a worst-case interval that covers every combination of
those bounds (exact for the pinhole model; approximate when a distortion
model is present, because distortion-coefficient uncertainty is not modelled).
When the calibration has no uncertainty statement, the interval is None and
the output says "uncertainty unknown".
"""

from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass, field
from typing import Optional

from .coords import AngularExtent, AngularPosition, FrameSize, ImageBox, Interval, finite
from .errors import CalibrationError, ValidationError

SOURCES = ("measured", "manufacturer_nominal", "synthetic", "assumed")
MAX_FOV_DEG = 179.0
_UNDISTORT_ITERATIONS = 20


@dataclass(frozen=True)
class CalibrationUncertainty:
    """Half-widths of worst-case bounds, in pixels. They are bounds, not standard deviations."""

    focal_px: float
    principal_point_px: float
    method: str  # how the bounds were obtained, e.g. "checkerboard reprojection, 3x RMS"

    def __post_init__(self) -> None:
        for name in ("focal_px", "principal_point_px"):
            value = finite(getattr(self, name), name)
            if value < 0:
                raise CalibrationError(f"uncertainty {name} must be >= 0, got {value}")
        if not isinstance(self.method, str) or not self.method.strip():
            raise CalibrationError("calibration uncertainty needs a method description")

    def as_dict(self) -> dict:
        return {"focal_px": self.focal_px, "principal_point_px": self.principal_point_px, "method": self.method}


@dataclass(frozen=True)
class CameraCalibration:
    calibration_id: str
    version: int
    width: int
    height: int
    fx: float
    fy: float
    cx: float
    cy: float
    source: str                      # one of SOURCES
    provenance: str                  # free text: who, when, how
    distortion: Optional[tuple] = None  # (k1, k2, p1, p2, k3) or None = no distortion model
    uncertainty: Optional[CalibrationUncertainty] = None  # None = unknown
    notes: tuple = field(default_factory=tuple)

    def __post_init__(self) -> None:
        if not isinstance(self.calibration_id, str) or not self.calibration_id.strip():
            raise CalibrationError("calibration_id must be a non-empty string")
        if isinstance(self.version, bool) or not isinstance(self.version, int) or self.version < 1:
            raise CalibrationError(f"calibration version must be a positive integer, got {self.version!r}")
        try:
            FrameSize(self.width, self.height)
            fx, fy, cx, cy = (finite(getattr(self, k), k) for k in ("fx", "fy", "cx", "cy"))
        except ValidationError as error:
            raise CalibrationError(str(error)) from error
        if fx <= 0 or fy <= 0:
            raise CalibrationError(f"focal lengths must be positive: fx={fx}, fy={fy}")
        if not (0 < cx < self.width and 0 < cy < self.height):
            raise CalibrationError(f"principal point ({cx}, {cy}) lies outside the {self.width}x{self.height} image")
        if self.source not in SOURCES:
            raise CalibrationError(f"calibration source must be one of {SOURCES}, got {self.source!r}")
        if not isinstance(self.provenance, str) or not self.provenance.strip():
            raise CalibrationError("calibration provenance must be stated")
        if self.distortion is not None:
            if len(self.distortion) != 5:
                raise CalibrationError("distortion must be (k1, k2, p1, p2, k3)")
            try:
                coefficients = tuple(finite(v, "distortion coefficient") for v in self.distortion)
            except ValidationError as error:
                raise CalibrationError(str(error)) from error
            if any(abs(v) > 10 for v in coefficients):
                raise CalibrationError(f"implausible distortion coefficients {coefficients}")
            object.__setattr__(self, "distortion", coefficients)
        if self.hfov_deg >= MAX_FOV_DEG or self.vfov_deg >= MAX_FOV_DEG:
            raise CalibrationError("field of view must be below 179 degrees for a pinhole model")
        object.__setattr__(self, "notes", tuple(self.notes))

    # ----------------------------------------------------------------- constructors
    @classmethod
    def from_fov(cls, *, calibration_id: str, version: int, width: int, height: int, hfov_deg: float,
                 vfov_deg: Optional[float] = None, source: str, provenance: str,
                 uncertainty: Optional[CalibrationUncertainty] = None) -> "CameraCalibration":
        """Pinhole calibration from fields of view, principal point at the image centre.

        If vfov_deg is omitted, square pixels (fy == fx) are ASSUMED and the
        assumption is recorded in notes.
        """
        try:
            hfov = finite(hfov_deg, "hfov_deg")
            vfov = None if vfov_deg is None else finite(vfov_deg, "vfov_deg")
        except ValidationError as error:
            raise CalibrationError(str(error)) from error
        if not 0 < hfov < MAX_FOV_DEG:
            raise CalibrationError(f"hfov must lie in (0, {MAX_FOV_DEG}) degrees, got {hfov}")
        fx = (width / 2.0) / math.tan(math.radians(hfov) / 2.0)
        notes = ["principal point assumed at image centre", "no distortion model"]
        if vfov_deg is None:
            fy = fx
            notes.append("square pixels assumed (vfov derived from hfov)")
        else:
            if not 0 < vfov < MAX_FOV_DEG:
                raise CalibrationError(f"vfov must lie in (0, {MAX_FOV_DEG}) degrees, got {vfov}")
            fy = (height / 2.0) / math.tan(math.radians(vfov) / 2.0)
        return cls(calibration_id=calibration_id, version=version, width=width, height=height, fx=fx, fy=fy,
                   cx=width / 2.0, cy=height / 2.0, source=source, provenance=provenance,
                   uncertainty=uncertainty, notes=tuple(notes))

    @classmethod
    def from_dict(cls, data: dict) -> "CameraCalibration":
        try:
            unc = data.get("uncertainty")
            return cls(calibration_id=data["calibration_id"], version=data["version"], width=data["width"],
                       height=data["height"], fx=data["fx"], fy=data["fy"], cx=data["cx"], cy=data["cy"],
                       source=data["source"], provenance=data["provenance"],
                       distortion=tuple(data["distortion"]) if data.get("distortion") is not None else None,
                       uncertainty=CalibrationUncertainty(**unc) if unc else None,
                       notes=tuple(data.get("notes", ())))
        except (KeyError, TypeError) as error:
            raise CalibrationError(f"malformed calibration record: {error}") from error

    # ------------------------------------------------------------------- properties
    @property
    def size(self) -> FrameSize:
        return FrameSize(self.width, self.height)

    @property
    def hfov_deg(self) -> float:
        return math.degrees(math.atan(self.cx / self.fx) + math.atan((self.width - self.cx) / self.fx))

    @property
    def vfov_deg(self) -> float:
        return math.degrees(math.atan(self.cy / self.fy) + math.atan((self.height - self.cy) / self.fy))

    def as_dict(self) -> dict:
        return {"calibration_id": self.calibration_id, "version": self.version, "width": self.width,
                "height": self.height, "fx": self.fx, "fy": self.fy, "cx": self.cx, "cy": self.cy,
                "source": self.source, "provenance": self.provenance,
                "distortion": list(self.distortion) if self.distortion is not None else None,
                "uncertainty": self.uncertainty.as_dict() if self.uncertainty else None,
                "notes": list(self.notes)}

    @property
    def digest(self) -> str:
        return hashlib.sha256(json.dumps(self.as_dict(), sort_keys=True).encode()).hexdigest()

    @property
    def ref(self) -> str:
        """Short reference carried by every angle computed with this calibration."""
        return f"{self.calibration_id}@v{self.version}"

    def check_matches(self, size: FrameSize) -> None:
        """Refuse to apply a calibration to a frame of a different resolution."""
        if (size.width, size.height) != (self.width, self.height):
            raise CalibrationError(
                f"calibration {self.ref} is for {self.width}x{self.height}, frame is {size.width}x{size.height}; "
                "use scaled_to() explicitly if the image is a uniform resize of the calibrated stream")

    def scaled_to(self, width: int, height: int) -> "CameraCalibration":
        """Explicit conversion for a uniformly resized stream. Refuses a change of aspect ratio
        (cropping or letterboxing changes the geometry and needs its own calibration)."""
        sx, sy = width / self.width, height / self.height
        if abs(sx - sy) > 1e-3 * max(sx, sy):
            raise CalibrationError(f"aspect ratio changes ({self.width}x{self.height} -> {width}x{height}); "
                                   "this is a crop or letterbox, not a resize")
        unc = self.uncertainty
        return CameraCalibration(
            calibration_id=self.calibration_id, version=self.version, width=width, height=height,
            fx=self.fx * sx, fy=self.fy * sy, cx=self.cx * sx, cy=self.cy * sy, source=self.source,
            provenance=f"{self.provenance}; scaled from {self.width}x{self.height}", distortion=self.distortion,
            uncertainty=CalibrationUncertainty(unc.focal_px * sx, unc.principal_point_px * sx, unc.method) if unc else None,
            notes=self.notes + (f"scaled from {self.width}x{self.height}",))

    # ------------------------------------------------------------------ conversion
    def _undistort(self, xd: float, yd: float) -> tuple[float, float]:
        if self.distortion is None:
            return xd, yd
        k1, k2, p1, p2, k3 = self.distortion
        x, y = xd, yd
        for _ in range(_UNDISTORT_ITERATIONS):
            r2 = x * x + y * y
            radial = 1 + k1 * r2 + k2 * r2 * r2 + k3 * r2 * r2 * r2
            dx = 2 * p1 * x * y + p2 * (r2 + 2 * x * x)
            dy = p1 * (r2 + 2 * y * y) + 2 * p2 * x * y
            x, y = (xd - dx) / radial, (yd - dy) / radial
        return x, y

    def _ray(self, x: float, y: float, fx: float, fy: float, cx: float, cy: float) -> tuple[float, float]:
        """Undistorted normalised ray (dx right, dy UP) for one parameter combination."""
        xd, yd = (x - cx) / fx, (y - cy) / fy
        xu, yu = self._undistort(xd, yd)
        return xu, -yu  # image y grows downwards; elevation grows upwards

    @staticmethod
    def _angles(dx: float, dy: float) -> tuple[float, float]:
        azimuth = math.degrees(math.atan2(dx, 1.0))
        elevation = math.degrees(math.atan2(dy, math.sqrt(dx * dx + 1.0)))
        return azimuth + 0.0, elevation + 0.0  # + 0.0 turns -0.0 into 0.0 for clean serialisation

    def pixel_to_angle(self, x: float, y: float, size: FrameSize,
                       pixel_bound_px: Optional[float] = None) -> AngularPosition:
        """IMAGE pixel -> ANGULAR direction.

        pixel_bound_px: half-width bound on the pixel position itself (for a box
        centre, the caller's localisation bound). None = unknown, which makes the
        output uncertainty unknown even if the calibration is bounded.
        """
        self.check_matches(size)
        x, y = finite(x, "x"), finite(y, "y")
        if not (0.0 <= x <= self.width and 0.0 <= y <= self.height):
            raise ValidationError(f"pixel {(x, y)} lies outside the {self.width}x{self.height} frame")
        dx, dy = self._ray(x, y, self.fx, self.fy, self.cx, self.cy)
        azimuth, elevation = self._angles(dx, dy)
        if self.uncertainty is None or pixel_bound_px is None:
            return AngularPosition(azimuth, elevation, None, None, self.ref)
        p = finite(pixel_bound_px, "pixel_bound_px")
        if p < 0:
            raise ValidationError("pixel_bound_px must be >= 0")
        f, c = self.uncertainty.focal_px, self.uncertainty.principal_point_px
        if f >= min(self.fx, self.fy):
            raise CalibrationError("focal-length bound is as large as the focal length itself")
        rays = [self._ray(px, py, fx, fy, cx, cy)
                for px in (x - p, x + p) for py in (y - p, y + p)
                for fx in (self.fx - f, self.fx + f) for fy in (self.fy - f, self.fy + f)
                for cx in (self.cx - c, self.cx + c) for cy in (self.cy - c, self.cy + c)]
        dxs = [r[0] for r in rays]
        dys = [r[1] for r in rays]
        dx_candidates = [min(dxs), max(dxs)] + ([0.0] if min(dxs) < 0.0 < max(dxs) else [])
        az = [self._angles(d, 0.0)[0] for d in (min(dxs), max(dxs))]
        el = [self._angles(d, e)[1] for d in dx_candidates for e in (min(dys), max(dys))]
        return AngularPosition(azimuth, elevation, Interval(min(az), max(az)), Interval(min(el), max(el)), self.ref)

    def box_extent(self, box: ImageBox) -> AngularExtent:
        """Angular span of a box (edges taken through the box centre row and column)."""
        self.check_matches(box.size)
        cx, cy = box.centre
        left = self._angles(*self._ray(box.x1, cy, self.fx, self.fy, self.cx, self.cy))[0]
        right = self._angles(*self._ray(box.x2, cy, self.fx, self.fy, self.cx, self.cy))[0]
        top = self._angles(*self._ray(cx, box.y1, self.fx, self.fy, self.cx, self.cy))[1]
        bottom = self._angles(*self._ray(cx, box.y2, self.fx, self.fy, self.cx, self.cy))[1]
        return AngularExtent(left, right, top, bottom, self.ref)
