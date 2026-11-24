"""Adapter from Second Sight's existing perception outputs to world snapshots (SS-SPATIAL-002).

It composes the EXISTING components in the same order as
second_sight_v03.Pipeline.process: TrackMemory.update, then EventDetector.process,
on exactly the detections the original pipeline would pass (see ingest.py). The
world model only observes and reports; it does not change what the core sees, so
tracker lifecycle, events and their order are those of the original core.

Wiring this into the live V0.3 runtime is NOT part of SS-SPATIAL-002.
"""

from __future__ import annotations

from typing import Iterable, Optional

from second_sight_core import EventDetector, TemporalConfig, TrackMemory

from .builder import WorldModelBuilder
from .coords import FrameSize
from .errors import ValidationError
from .ingest import inspect_detections


class SpatialPerception:
    def __init__(self, builder: WorldModelBuilder, temporal: Optional[TemporalConfig] = None) -> None:
        self.memory = TrackMemory(temporal)
        self.detector = EventDetector(temporal)
        self.builder = builder

    def step(self, detections: Iterable[object], *, frame_time: float, frame_index: int, width: int, height: int,
             now: Optional[float] = None, camera: str = "ok"):
        """One frame: inspect -> TrackMemory -> EventDetector -> WorldSnapshot. Returns (snapshot, events).

        When the camera is disconnected there is no frame, so nothing is passed to the core
        (the original pipeline would not call it either) and the snapshot is unavailable.
        """
        now = frame_time if now is None else now
        if camera == "disconnected":
            return self.builder.unavailable(now, "camera disconnected"), []
        try:
            size = FrameSize(width, height)
        except ValidationError as error:
            return self.builder.unavailable(now, f"invalid frame size: {error}", camera="unknown"), []
        passed, diagnostics = inspect_detections(detections, size)
        update = self.memory.update(passed, frame_time, frame_index, width, height)
        events = self.detector.process(self.memory, update)
        snapshot = self.builder.build(self.memory, update, now=now, frame_size=size, camera=camera,
                                      diagnostics=diagnostics)
        return snapshot, events
