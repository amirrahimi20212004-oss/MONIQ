"""Typed errors. Invalid input is refused loudly, never repaired silently."""

from __future__ import annotations


class WorldModelError(Exception):
    """Base class for every error raised by second_sight_world."""


class ValidationError(WorldModelError, ValueError):
    """A value or record does not satisfy the schema."""


class CoordinateFrameError(WorldModelError, ValueError):
    """Two quantities in different coordinate frames were combined or compared."""


class CalibrationError(WorldModelError, ValueError):
    """A camera calibration is invalid, or does not match the frame it is applied to."""


class OrderingError(WorldModelError, ValueError):
    """An input arrived out of order or with an inconsistent clock."""
