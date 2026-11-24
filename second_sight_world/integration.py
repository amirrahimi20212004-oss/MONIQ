"""Adapter from Second Sight's existing perception outputs to world snapshots.

It composes the EXISTING components in the same order as
second_sight_v03.Pipeline.process (TrackMemory.update, then
EventDetector.process). It adds input validation in front and the world-model
builder behind. It does not reimplement detection, tracking or events, and it
does not change Pipeline or any audio behaviour.

Wiring this into the live V0.3 runtime is NOT part of SS-SPATIAL-001
(production integration is out of scope). The integration point is
documented in docs/SS-SPATIAL-001-IMPLEMENTATION.md.
"""

from __future__ import annotations

from typing import Iterable, Optional

from second_sight_core import EventDetector, TemporalConfig, TrackMemory

from .builder import WorldModelBuilder
from .coords import FrameSize
from .errors import ValidationError
from .ingest import validate_detections


class SpatialPerception:
    def __init__(self, builder: WorldModelBuilder, temporal: Optional[TemporalConfig] = None) -> None:
        self.memory = TrackMemory(temporal)
        self.detector = EventDetector(temporal)
        self.builder = builder

    def step(self, detections: Iterable[object], *, frame_time: float, frame_index: int, width: int, height: int,
             now: Optional[float] = None, camera: str = "ok"):
        """One frame: validate -> TrackMemory -> EventDetector -> WorldSnapshot. Returns (snapshot, events)."""
        now = frame_time if now is None else now
        if camera == "disconnected":
            return self.builder.unavailable(now, "camera disconnected"), []
        try:
            size = FrameSize(width, height)
        except ValidationError as error:
            return self.builder.unavailable(now, f"invalid frame size: {error}", camera="unknown"), []
        accepted, rejected = validate_detections(detections, size)
        update = self.memory.update(accepted, frame_time, frame_index, width, height)
        events = self.detector.process(self.memory, update)
        snapshot = self.builder.build(self.memory, update, now=now, frame_size=size, camera=camera,
                                      rejected_inputs=rejected)
        return snapshot, events
