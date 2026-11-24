"""Typed errors. Invalid input is refused loudly, never repaired silently."""

from __future__ import annotations

from typing import Optional


class WorldModelError(Exception):
    """Base class for every error raised by second_sight_world."""


class ValidationError(WorldModelError, ValueError):
    """A value or record does not satisfy the schema."""


class CoordinateFrameError(WorldModelError, ValueError):
    """Two quantities in different coordinate frames were combined or compared."""


class CalibrationError(WorldModelError, ValueError):
    """A camera calibration is invalid, or does not match the frame it is applied to."""


class DistortionDomainError(CalibrationError):
    """A pixel (or a calibration) lies outside the region where the distortion model can be inverted.

    Structured: `reason` is a machine-readable code, `detail` human-readable text, and
    `pixel` the offending (x, y) in image pixels when known.
    """

    def __init__(self, reason: str, detail: str, pixel: Optional[tuple] = None) -> None:
        self.reason = reason
        self.detail = detail
        self.pixel = pixel
        where = f" at pixel {pixel}" if pixel is not None else ""
        super().__init__(f"{reason}{where}: {detail}")


class OrderingError(WorldModelError, ValueError):
    """An input arrived out of order or with an inconsistent clock."""
