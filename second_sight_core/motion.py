"""Image-plane motion estimation with explicit uncertainty.

Apparent motion in the image may be caused by the object, by the camera, or
by both. This module never converts image motion into world motion. It also
treats shared image motion across objects as *evidence* of possible camera
movement, not proof.
"""

from __future__ import annotations

import statistics
from dataclasses import dataclass
from enum import Enum
from typing import TYPE_CHECKING, Iterable, Optional, Sequence

if TYPE_CHECKING:  # pragma: no cover
    from .config import TemporalConfig
    from .records import Observation


class MotionLabel(str, Enum):
    NEW = "new"
    STATIONARY = "stationary"
    MOVING_LEFT = "moving_left"
    MOVING_RIGHT = "moving_right"
    MOVING_UP = "moving_up"
    MOVING_DOWN = "moving_down"
    UNKNOWN = "unknown"

    @property
    def is_moving(self) -> bool:
        return self.value.startswith("moving_")

    @property
    def is_horizontal(self) -> bool:
        return self in (MotionLabel.MOVING_LEFT, MotionLabel.MOVING_RIGHT)


class MotionCertainty(str, Enum):
    # Another tracked object stayed still in the image while this one moved,
    # and no shared image motion was seen. Still image-relative only.
    SUPPORTED = "supported"
    # Not enough evidence to separate object motion from camera motion.
    UNCERTAIN = "uncertain"


class CameraStatus(str, Enum):
    UNAVAILABLE = "unavailable"  # fewer than camera_min_tracks usable tracks
    NO_COMMON_MOTION = "no_common_motion"
    SUSPECTED = "suspected"  # tracks share image motion; camera may have moved


@dataclass(frozen=True)
class MotionEstimate:
    label: MotionLabel = MotionLabel.NEW
    # Fractions of frame width / height per second, image coordinates.
    velocity_x: float = 0.0
    velocity_y: float = 0.0
    sample_count: int = 0
    certainty: MotionCertainty = MotionCertainty.UNCERTAIN
    reason: str = "insufficient samples"

    @property
    def has_velocity(self) -> bool:
        return self.label not in (MotionLabel.NEW, MotionLabel.UNKNOWN)

    @property
    def speed(self) -> float:
        return max(abs(self.velocity_x), abs(self.velocity_y))

    def as_dict(self) -> dict:
        return {
            "frame": "image",
            "label": self.label.value,
            "velocity_x_per_s": round(self.velocity_x, 4),
            "velocity_y_per_s": round(self.velocity_y, 4),
            "samples": self.sample_count,
            "certainty": self.certainty.value,
            "reason": self.reason,
        }


def fit_velocity(
    samples: Sequence["Observation"], frame_width: float, frame_height: float
) -> Optional[tuple[float, float]]:
    """Least-squares slope of the box centre against time, normalised."""
    if len(samples) < 2:
        return None
    times = [s.timestamp for s in samples]
    mean_t = statistics.fmean(times)
    denominator = sum((t - mean_t) ** 2 for t in times)
    if denominator <= 1e-12:
        return None
    xs = [s.centre[0] / frame_width for s in samples]
    ys = [s.centre[1] / frame_height for s in samples]
    mean_x, mean_y = statistics.fmean(xs), statistics.fmean(ys)
    vx = sum((t - mean_t) * (x - mean_x) for t, x in zip(times, xs)) / denominator
    vy = sum((t - mean_t) * (y - mean_y) for t, y in zip(times, ys)) / denominator
    return vx, vy


def classify_velocity(
    vx: float, vy: float, previous: MotionLabel, config: "TemporalConfig"
) -> MotionLabel:
    """Hysteresis: start above `enter`, stop at or below `exit`."""
    threshold = (
        config.motion_exit_speed if previous.is_moving else config.motion_enter_speed
    )
    if max(abs(vx), abs(vy)) <= threshold:
        return MotionLabel.STATIONARY
    if abs(vx) >= abs(vy):
        return MotionLabel.MOVING_RIGHT if vx > 0 else MotionLabel.MOVING_LEFT
    # Image y grows downwards.
    return MotionLabel.MOVING_DOWN if vy > 0 else MotionLabel.MOVING_UP


def estimate_motion(
    history: Iterable["Observation"],
    *,
    now: float,
    first_seen: float,
    reset_at: float,
    previous: MotionLabel,
    frame_width: float,
    frame_height: float,
    config: "TemporalConfig",
) -> MotionEstimate:
    """Estimate image motion. Certainty is assigned later, across tracks."""
    window_start = max(now - config.motion_window_seconds, reset_at)
    samples = [s for s in history if s.timestamp >= window_start]
    span = samples[-1].timestamp - samples[0].timestamp if samples else 0.0
    enough = (
        len(samples) >= config.min_motion_samples
        and span >= config.min_motion_span_seconds
    )
    velocity = fit_velocity(samples, frame_width, frame_height) if enough else None
    if velocity is None:
        young = now - first_seen <= config.new_label_seconds
        return MotionEstimate(
            label=MotionLabel.NEW if young else MotionLabel.UNKNOWN,
            sample_count=len(samples),
            reason="insufficient samples",
        )
    vx, vy = velocity
    return MotionEstimate(
        label=classify_velocity(vx, vy, previous, config),
        velocity_x=vx,
        velocity_y=vy,
        sample_count=len(samples),
    )


def assess_camera_motion(
    estimates: Sequence[MotionEstimate], config: "TemporalConfig"
) -> CameraStatus:
    """Look for shared image motion across currently observed tracks."""
    usable = [e for e in estimates if e.has_velocity]
    if len(usable) < config.camera_min_tracks:
        return CameraStatus.UNAVAILABLE
    median_x = statistics.median(e.velocity_x for e in usable)
    median_y = statistics.median(e.velocity_y for e in usable)
    median_speed = max(abs(median_x), abs(median_y))
    if median_speed <= config.motion_enter_speed:
        return CameraStatus.NO_COMMON_MOTION
    tolerance = config.camera_agreement_tolerance * median_speed
    agree = all(
        max(abs(e.velocity_x - median_x), abs(e.velocity_y - median_y)) <= tolerance
        for e in usable
    )
    return CameraStatus.SUSPECTED if agree else CameraStatus.NO_COMMON_MOTION


def with_certainty(
    estimate: MotionEstimate,
    *,
    camera: CameraStatus,
    has_static_reference: bool,
) -> MotionEstimate:
    """Attach certainty conservatively: default is UNCERTAIN."""
    if not estimate.has_velocity:
        certainty, reason = MotionCertainty.UNCERTAIN, estimate.reason
    elif camera is CameraStatus.SUSPECTED:
        certainty = MotionCertainty.UNCERTAIN
        reason = "shared image motion; camera may have moved"
    elif camera is CameraStatus.UNAVAILABLE or not has_static_reference:
        certainty = MotionCertainty.UNCERTAIN
        reason = "no still reference object; camera motion cannot be ruled out"
    else:
        certainty = MotionCertainty.SUPPORTED
        reason = "another object stayed still in the image"
    return MotionEstimate(
        label=estimate.label,
        velocity_x=estimate.velocity_x,
        velocity_y=estimate.velocity_y,
        sample_count=estimate.sample_count,
        certainty=certainty,
        reason=reason,
    )
