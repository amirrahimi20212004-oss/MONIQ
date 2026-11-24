"""Camera calibration and pixel -> camera-relative angle conversion (SS-SPATIAL-002).

A calibration gives DIRECTIONS only. It never provides depth or distance.

Conventions (see docs/SS-SPATIAL-002-REMEDIATION.md, "Angle conventions"):

- Pixel coordinates use the CORNER convention: (0, 0) is the top-left corner of
  the top-left pixel, so the centre of pixel (i, j) is (i + 0.5, j + 0.5) and a
  W x H image spans [0, W] x [0, H]. OpenCV reports principal points in the
  pixel-CENTRE convention; use `from_opencv`, which adds 0.5.
- Camera ray for pixel (x, y):  d = (dx, dy, 1) with dx = (x_u - cx)/fx (undistorted),
  dy = -(y_u - cy)/fy (image y grows DOWN, camera y grows UP).
- Azimuth   = atan2(dx, 1)                   (+ = right of the optical axis)
- Elevation = atan2(dy, sqrt(dx^2 + 1))      (+ = above the optical axis)
  This is the spherical azimuth-then-elevation convention: elevation is the angle
  between the ray and the camera's horizontal (x-z) plane. It differs from the
  separable "tangent" convention atan(dy) everywhere except on the column x = cx:
  a ray to the top-left corner of a 60 x 45 degree camera has spherical elevation
  19.73 degrees, separable 22.5 degrees. vfov_deg is measured on the centre column,
  where the two agree.

Distortion: Brown-Conrady (k1, k2, p1, p2, k3), OpenCV convention, applied in
normalised coordinates. Inversion is supported only where it is provably (radial
terms) or numerically verified (small tangential terms) unique:

- radial function g(r) = r (1 + k1 r^2 + k2 r^4 + k3 r^6) must be strictly
  increasing on [0, r_u]; the first stationary point r_mono bounds the domain and
  rd_max = g(r_mono) is the largest distorted radius the model can produce;
- every image pixel must have distorted radius < rd_max: checked at construction
  over the image corners (the maximum distorted radius of a rectangle is attained
  at a corner), so the whole image is invertible or the calibration is refused;
- inversion solves g(r) = r_d by safeguarded Newton-bisection on [0, r_mono]
  (unique root); with tangential terms a 2-D Newton refinement must converge with
  residual < 1e-12, a positive Jacobian determinant, and the solution inside the
  monotonic domain; otherwise DistortionDomainError. There is no fallback to the
  pinhole model.
- Angular uncertainty under a distortion model is reported as UNKNOWN: worst-case
  bounds through the non-linear inverse have not been established.
"""

from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass, field
from typing import Optional

from .coords import ANGLE_CONVENTION, AngularExtent, AngularPosition, FrameSize, ImageBox, Interval, finite
from .errors import CalibrationError, DistortionDomainError, ValidationError

SOURCES = ("measured", "manufacturer_nominal", "synthetic", "assumed")
MAX_FOV_DEG = 179.0
MAX_TANGENTIAL = 0.05           # |p1|, |p2| above this are refused (uniqueness not verified)
MAX_PIXEL_ASPECT = 5.0          # fy/fx outside [1/5, 5] is refused as implausible
_R_SCAN_MAX = math.tan(math.radians(89.0))
_NEWTON_TOL = 1e-12
_DOMAIN_MARGIN = 1e-9


@dataclass(frozen=True)
class CalibrationUncertainty:
    """Half-widths of worst-case bounds, in pixels. They are bounds, not standard deviations."""

    focal_px: float
    principal_point_px: float
    method: str

    def __post_init__(self) -> None:
        for name in ("focal_px", "principal_point_px"):
            try:
                value = finite(getattr(self, name), name)
            except ValidationError as error:
                raise CalibrationError(str(error)) from error
            if value < 0:
                raise CalibrationError(f"uncertainty {name} must be >= 0, got {value}")
        if not isinstance(self.method, str) or not self.method.strip():
            raise CalibrationError("calibration uncertainty needs a method description")

    def as_dict(self) -> dict:
        return {"focal_px": self.focal_px, "principal_point_px": self.principal_point_px, "method": self.method}


@dataclass(frozen=True)
class StreamTransform:
    """A DECLARED change between the calibrated stream and the stream being measured.

    kind "resize": the whole calibrated image was uniformly scaled to (width, height).
    kind "crop":   the region (x0, y0, width, height) of the calibrated image was cut out, unscaled.
    The system cannot detect a crop from image sizes alone, so the caller must state
    which happened, and why it believes so (evidence). Undeclared size changes are refused.
    """

    kind: str
    width: int
    height: int
    evidence: str
    x0: int = 0
    y0: int = 0

    def __post_init__(self) -> None:
        if self.kind not in ("resize", "crop"):
            raise CalibrationError(f"transform kind must be 'resize' or 'crop', got {self.kind!r}")
        for name in ("width", "height", "x0", "y0"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise CalibrationError(f"transform {name} must be a non-negative integer")
        if self.width == 0 or self.height == 0:
            raise CalibrationError("transform size must be positive")
        if self.kind == "resize" and (self.x0 or self.y0):
            raise CalibrationError("a resize has no offset; use kind='crop'")
        if not isinstance(self.evidence, str) or not self.evidence.strip():
            raise CalibrationError("a stream transform must state its evidence")

    @property
    def tag(self) -> str:
        if self.kind == "resize":
            return f"resize:{self.width}x{self.height}"
        return f"crop:{self.x0},{self.y0},{self.width}x{self.height}"

    def as_dict(self) -> dict:
        return {"kind": self.kind, "width": self.width, "height": self.height, "x0": self.x0, "y0": self.y0,
                "evidence": self.evidence}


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
    source: str
    provenance: str
    distortion: Optional[tuple] = None
    uncertainty: Optional[CalibrationUncertainty] = None
    notes: tuple = field(default_factory=tuple)
    transforms: tuple = field(default_factory=tuple)  # StreamTransforms applied since the base calibration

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
        if not (1.0 / MAX_PIXEL_ASPECT <= fy / fx <= MAX_PIXEL_ASPECT):
            raise CalibrationError(f"implausible pixel aspect fy/fx = {fy / fx:.4g}")
        if not (0 < cx < self.width and 0 < cy < self.height):
            raise CalibrationError(f"principal point ({cx}, {cy}) lies outside the {self.width}x{self.height} image")
        if self.source not in SOURCES:
            raise CalibrationError(f"calibration source must be one of {SOURCES}, got {self.source!r}")
        if not isinstance(self.provenance, str) or not self.provenance.strip():
            raise CalibrationError("calibration provenance must be stated")
        if self.uncertainty is not None and not isinstance(self.uncertainty, CalibrationUncertainty):
            raise CalibrationError("uncertainty must be a CalibrationUncertainty or None")
        object.__setattr__(self, "notes", tuple(self.notes))
        object.__setattr__(self, "transforms", tuple(self.transforms))
        if any(not isinstance(t, StreamTransform) for t in self.transforms):
            raise CalibrationError("transforms must be StreamTransform records")
        if self.distortion is not None:
            self._validate_distortion()
        if self.hfov_deg >= MAX_FOV_DEG or self.vfov_deg >= MAX_FOV_DEG:
            raise CalibrationError("field of view must be below 179 degrees")

    # --------------------------------------------------------------- distortion domain
    def _validate_distortion(self) -> None:
        if len(self.distortion) != 5:
            raise CalibrationError("distortion must be (k1, k2, p1, p2, k3)")
        try:
            coefficients = tuple(finite(v, "distortion coefficient") for v in self.distortion)
        except ValidationError as error:
            raise CalibrationError(str(error)) from error
        object.__setattr__(self, "distortion", coefficients)
        k1, k2, p1, p2, k3 = coefficients
        if abs(p1) > MAX_TANGENTIAL or abs(p2) > MAX_TANGENTIAL:
            raise DistortionDomainError("tangential_unsupported",
                                        f"|p1|, |p2| must be <= {MAX_TANGENTIAL}; uniqueness of the inverse is "
                                        "only verified for small tangential terms")
        r_mono = self._r_mono()
        object.__setattr__(self, "_r_mono_value", r_mono)
        object.__setattr__(self, "_rd_max_value", self._g(r_mono) if math.isfinite(r_mono) else math.inf)
        # the largest distorted radius over the image is at a corner; check every corner and a border sample
        for x, y in self._validation_points():
            self._undistort(x, y)  # raises DistortionDomainError if outside the invertible domain

    def _validation_points(self):
        w, h = self.width, self.height
        pts = [(0.0, 0.0), (w, 0.0), (0.0, h), (w, h)]
        for k in range(1, 16):
            pts += [(w * k / 16, 0.0), (w * k / 16, h), (0.0, h * k / 16), (w, h * k / 16)]
        return pts

    def _radial(self, r2: float) -> float:
        k1, k2, _, _, k3 = self.distortion
        return 1.0 + k1 * r2 + k2 * r2 * r2 + k3 * r2 * r2 * r2

    def _g(self, r: float) -> float:
        return r * self._radial(r * r)

    def _gprime(self, r: float) -> float:
        k1, k2, _, _, k3 = self.distortion
        r2 = r * r
        return 1.0 + 3 * k1 * r2 + 5 * k2 * r2 * r2 + 7 * k3 * r2 * r2 * r2

    def _r_mono(self) -> float:
        """First r > 0 where g'(r) <= 0 (end of the strictly increasing region), else +inf within 89 degrees."""
        steps = 20000
        previous = 0.0
        for i in range(1, steps + 1):
            r = _R_SCAN_MAX * (i / steps) ** 2   # dense near 0, where realistic images live
            if self._gprime(r) <= 0.0:
                lo, hi = previous, r
                for _ in range(80):
                    mid = 0.5 * (lo + hi)
                    if self._gprime(mid) > 0.0:
                        lo = mid
                    else:
                        hi = mid
                return lo
            previous = r
        return math.inf

    def _forward(self, x: float, y: float) -> tuple:
        k1, k2, p1, p2, k3 = self.distortion
        r2 = x * x + y * y
        rad = 1.0 + k1 * r2 + k2 * r2 * r2 + k3 * r2 * r2 * r2
        return (x * rad + 2 * p1 * x * y + p2 * (r2 + 2 * x * x),
                y * rad + p1 * (r2 + 2 * y * y) + 2 * p2 * x * y)

    def _jacobian(self, x: float, y: float) -> tuple:
        k1, k2, p1, p2, k3 = self.distortion
        r2 = x * x + y * y
        rad = 1.0 + k1 * r2 + k2 * r2 * r2 + k3 * r2 * r2 * r2
        drad = k1 + 2 * k2 * r2 + 3 * k3 * r2 * r2           # d rad / d(r^2)
        a = rad + 2 * x * x * drad + 2 * p1 * y + 6 * p2 * x
        b = 2 * x * y * drad + 2 * p1 * x + 2 * p2 * y
        c = 2 * x * y * drad + 2 * p1 * x + 2 * p2 * y
        d = rad + 2 * y * y * drad + 6 * p1 * y + 2 * p2 * x
        return a, b, c, d

    def _undistort(self, x_px: float, y_px: float) -> tuple:
        """Distorted pixel -> undistorted normalised (xu, yu) in image orientation (y down). Fail-closed."""
        xd, yd = (x_px - self.cx) / self.fx, (y_px - self.cy) / self.fy
        if self.distortion is None:
            return xd, yd
        rd = math.hypot(xd, yd)
        r_mono, rd_max = self.__dict__["_r_mono_value"], self.__dict__["_rd_max_value"]
        if rd >= rd_max * (1 - _DOMAIN_MARGIN):
            raise DistortionDomainError(
                "outside_invertible_domain",
                f"distorted radius {rd:.6g} >= {rd_max:.6g}, the largest radius this distortion model can "
                "produce (no unique undistorted ray exists)", (x_px, y_px))
        if rd == 0.0:
            ru = 0.0
        else:
            lo, hi = 0.0, (r_mono if math.isfinite(r_mono) else _R_SCAN_MAX)
            if self._g(hi) < rd:
                raise DistortionDomainError("outside_invertible_domain",
                                            f"no root of g(r) = {rd:.6g} within the 89-degree scan", (x_px, y_px))
            ru = min(rd, hi)
            for _ in range(100):
                gr = self._g(ru) - rd
                if abs(gr) < _NEWTON_TOL:
                    break
                if gr > 0:
                    hi = ru
                else:
                    lo = ru
                slope = self._gprime(ru)
                step = ru - gr / slope if slope > 0 else None
                ru = step if step is not None and lo < step < hi else 0.5 * (lo + hi)
            else:
                raise DistortionDomainError("no_convergence", "radial inversion did not converge", (x_px, y_px))
        xu, yu = (0.0, 0.0) if rd == 0.0 else (xd * ru / rd, yd * ru / rd)
        _, _, p1, p2, _ = self.distortion
        if p1 or p2:
            for _ in range(50):
                fx_, fy_ = self._forward(xu, yu)
                ex, ey = fx_ - xd, fy_ - yd
                if math.hypot(ex, ey) < _NEWTON_TOL:
                    break
                a, b, c, d = self._jacobian(xu, yu)
                det = a * d - b * c
                if not det > 0:
                    raise DistortionDomainError("singular_jacobian", "distortion Jacobian is not positive",
                                                (x_px, y_px))
                xu, yu = xu - (d * ex - b * ey) / det, yu - (-c * ex + a * ey) / det
            else:
                raise DistortionDomainError("no_convergence", "tangential refinement did not converge",
                                            (x_px, y_px))
        fx_, fy_ = self._forward(xu, yu)
        a, b, c, d = self._jacobian(xu, yu)
        if (not (math.isfinite(xu) and math.isfinite(yu)) or math.hypot(fx_ - xd, fy_ - yd) > 1e-9
                or not a * d - b * c > 0 or math.hypot(xu, yu) >= r_mono * (1 - _DOMAIN_MARGIN)):
            raise DistortionDomainError("unverified_solution",
                                        "inverse could not be verified (residual, Jacobian or domain)", (x_px, y_px))
        return xu, yu

    # ----------------------------------------------------------------- constructors
    @classmethod
    def from_fov(cls, *, calibration_id: str, version: int, width: int, height: int, hfov_deg: float,
                 vfov_deg: Optional[float] = None, source: str, provenance: str,
                 uncertainty: Optional[CalibrationUncertainty] = None) -> "CameraCalibration":
        """Pinhole calibration from fields of view, principal point at the image centre.

        If vfov_deg is omitted, square pixels (fy == fx) are ASSUMED and recorded in notes.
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
        if vfov is None:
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
    def from_opencv(cls, *, calibration_id: str, version: int, width: int, height: int, camera_matrix,
                    dist_coeffs, source: str, provenance: str,
                    uncertainty: Optional[CalibrationUncertainty] = None) -> "CameraCalibration":
        """Import OpenCV intrinsics. OpenCV's principal point uses the pixel-CENTRE convention;
        this module uses the CORNER convention, so 0.5 px is added to cx and cy."""
        try:
            (fx, s, cx), (z1, fy, cy), (z2, z3, one) = camera_matrix
        except (TypeError, ValueError) as error:
            raise CalibrationError("camera_matrix must be 3x3") from error
        if s != 0 or z1 != 0 or z2 != 0 or z3 != 0 or one != 1:
            raise CalibrationError("camera_matrix must be [[fx,0,cx],[0,fy,cy],[0,0,1]] (no skew)")
        coefficients = list(dist_coeffs)
        if len(coefficients) == 4:
            coefficients.append(0.0)
        if len(coefficients) != 5:
            raise CalibrationError("dist_coeffs must be (k1, k2, p1, p2[, k3])")
        distortion = None if all(c == 0 for c in coefficients) else tuple(coefficients)
        return cls(calibration_id=calibration_id, version=version, width=width, height=height, fx=fx, fy=fy,
                   cx=cx + 0.5, cy=cy + 0.5, source=source, provenance=provenance, distortion=distortion,
                   uncertainty=uncertainty, notes=("principal point converted from OpenCV pixel-centre convention",))

    @classmethod
    def from_dict(cls, data: dict) -> "CameraCalibration":
        try:
            unc = data.get("uncertainty")
            return cls(calibration_id=data["calibration_id"], version=data["version"], width=data["width"],
                       height=data["height"], fx=data["fx"], fy=data["fy"], cx=data["cx"], cy=data["cy"],
                       source=data["source"], provenance=data["provenance"],
                       distortion=tuple(data["distortion"]) if data.get("distortion") is not None else None,
                       uncertainty=CalibrationUncertainty(**unc) if unc else None,
                       notes=tuple(data.get("notes", ())),
                       transforms=tuple(StreamTransform(**t) for t in data.get("transforms", ())))
        except (KeyError, TypeError) as error:
            raise CalibrationError(f"malformed calibration record: {error}") from error

    # ------------------------------------------------------------------- properties
    @property
    def size(self) -> FrameSize:
        return FrameSize(self.width, self.height)

    @property
    def hfov_deg(self) -> float:
        """Horizontal field of view through the principal-point row (pinhole; distortion not applied)."""
        return math.degrees(math.atan(self.cx / self.fx) + math.atan((self.width - self.cx) / self.fx))

    @property
    def vfov_deg(self) -> float:
        """Vertical field of view along the principal-point column (pinhole; distortion not applied)."""
        return math.degrees(math.atan(self.cy / self.fy) + math.atan((self.height - self.cy) / self.fy))

    def as_dict(self) -> dict:
        return {"calibration_id": self.calibration_id, "version": self.version, "width": self.width,
                "height": self.height, "fx": self.fx, "fy": self.fy, "cx": self.cx, "cy": self.cy,
                "source": self.source, "provenance": self.provenance,
                "distortion": list(self.distortion) if self.distortion is not None else None,
                "uncertainty": self.uncertainty.as_dict() if self.uncertainty else None,
                "notes": list(self.notes), "transforms": [t.as_dict() for t in self.transforms],
                "pixel_convention": "corner", "angle_convention": ANGLE_CONVENTION}

    @property
    def digest(self) -> str:
        return hashlib.sha256(json.dumps(self.as_dict(), sort_keys=True).encode()).hexdigest()

    @property
    def ref(self) -> str:
        """Identity carried by every angle computed with this calibration."""
        base = f"{self.calibration_id}@v{self.version}"
        return base + "".join(f"+{t.tag}" for t in self.transforms)

    def check_matches(self, size: FrameSize) -> None:
        if (size.width, size.height) != (self.width, self.height):
            raise CalibrationError(
                f"calibration {self.ref} is for {self.width}x{self.height}, frame is {size.width}x{size.height}; "
                "declare the stream change with transformed(StreamTransform(...))")

    def transformed(self, transform: StreamTransform) -> "CameraCalibration":
        """Calibration for a DECLARED resize or crop of the calibrated stream."""
        if not isinstance(transform, StreamTransform):
            raise CalibrationError("transformed() needs a StreamTransform")
        unc = self.uncertainty
        if transform.kind == "resize":
            sx, sy = transform.width / self.width, transform.height / self.height
            if abs(sx - sy) > 1e-3 * max(sx, sy):
                raise CalibrationError(f"resize to {transform.width}x{transform.height} changes the aspect ratio of "
                                       f"{self.width}x{self.height}: that is a crop or letterbox, not a resize")
            fx, fy, cx, cy = self.fx * sx, self.fy * sy, self.cx * sx, self.cy * sy  # exact in corner convention
            unc = CalibrationUncertainty(unc.focal_px * sx, unc.principal_point_px * sx, unc.method) if unc else None
        else:
            if transform.x0 + transform.width > self.width or transform.y0 + transform.height > self.height:
                raise CalibrationError(f"crop {transform.tag} exceeds the {self.width}x{self.height} image")
            fx, fy, cx, cy = self.fx, self.fy, self.cx - transform.x0, self.cy - transform.y0
        return CameraCalibration(
            calibration_id=self.calibration_id, version=self.version, width=transform.width,
            height=transform.height, fx=fx, fy=fy, cx=cx, cy=cy, source=self.source,
            provenance=f"{self.provenance}; {transform.tag} ({transform.evidence})", distortion=self.distortion,
            uncertainty=unc, notes=self.notes, transforms=self.transforms + (transform,))

    # ------------------------------------------------------------------ conversion
    @staticmethod
    def _angles(dx: float, dy: float) -> tuple:
        azimuth = math.degrees(math.atan2(dx, 1.0))
        elevation = math.degrees(math.atan2(dy, math.sqrt(dx * dx + 1.0)))
        return azimuth + 0.0, elevation + 0.0  # + 0.0 turns -0.0 into 0.0

    def ray(self, x: float, y: float) -> tuple:
        """Undistorted camera ray (dx right, dy UP, dz = 1). Fail-closed under distortion."""
        xu, yu = self._undistort(x, y)
        return xu, -yu

    def pixel_to_angle(self, x: float, y: float, size: FrameSize,
                       pixel_bound_px: Optional[float] = None) -> AngularPosition:
        """IMAGE pixel -> ANGULAR direction, with worst-case bounds where they are established.

        Bounds are exact for the pinhole model when both the calibration uncertainty and
        pixel_bound_px are given. Under a distortion model, or with either missing, the
        uncertainty is reported as unknown.
        """
        self.check_matches(size)
        x, y = finite(x, "x"), finite(y, "y")
        if not (0.0 <= x <= self.width and 0.0 <= y <= self.height):
            raise ValidationError(f"pixel {(x, y)} lies outside the {self.width}x{self.height} frame")
        dx, dy = self.ray(x, y)
        azimuth, elevation = self._angles(dx, dy)
        if self.distortion is not None:
            return AngularPosition(azimuth, elevation, None, None, self.ref,
                                   uncertainty_method="unknown: bounds not established under a distortion model")
        if self.uncertainty is None or pixel_bound_px is None:
            reason = "calibration uncertainty unknown" if self.uncertainty is None else "pixel bound not given"
            return AngularPosition(azimuth, elevation, None, None, self.ref, uncertainty_method=f"unknown: {reason}")
        p = finite(pixel_bound_px, "pixel_bound_px")
        if p < 0:
            raise ValidationError("pixel_bound_px must be >= 0")
        f, c = self.uncertainty.focal_px, self.uncertainty.principal_point_px
        if f >= min(self.fx, self.fy):
            raise CalibrationError("focal-length bound is as large as the focal length itself")
        # closed form: dx = (x - cx)/fx with independent intervals for x, cx, fx (same for dy); extremes at corners
        nx = (x - p - (self.cx + c), x + p - (self.cx - c))
        ny = (y - p - (self.cy + c), y + p - (self.cy - c))
        fxs, fys = (self.fx - f, self.fx + f), (self.fy - f, self.fy + f)
        dxs = [n / q for n in nx for q in fxs]
        dys = [-n / q for n in ny for q in fys]
        dx_lo, dx_hi, dy_lo, dy_hi = min(dxs), max(dxs), min(dys), max(dys)
        dx_cands = (dx_lo, dx_hi, 0.0) if dx_lo < 0.0 < dx_hi else (dx_lo, dx_hi)
        az = (self._angles(dx_lo, 0.0)[0], self._angles(dx_hi, 0.0)[0])
        el = [self._angles(d, e)[1] for d in dx_cands for e in (dy_lo, dy_hi)]
        method = "exact pinhole worst-case bounds" + (" (excludes pixel quantisation)" if p < 0.5 else "")
        return AngularPosition(azimuth, elevation, Interval(az[0], az[1]), Interval(min(el), max(el)), self.ref,
                               uncertainty_method=method)

    def box_extent(self, box: ImageBox) -> AngularExtent:
        """Angular span of a box: left/right azimuth through the box centre row, top/bottom elevation
        through the box centre column (spherical convention). Uncertainty is not computed (unknown)."""
        self.check_matches(box.size)
        cx, cy = box.centre
        left = self._angles(*self.ray(box.x1, cy))[0]
        right = self._angles(*self.ray(box.x2, cy))[0]
        top = self._angles(*self.ray(cx, box.y1))[1]
        bottom = self._angles(*self.ray(cx, box.y2))[1]
        return AngularExtent(left, right, top, bottom, self.ref)
