"""Synthetic scene driver for camera-free tests."""

from __future__ import annotations

from typing import Optional

from second_sight_core import (
    Event,
    EventDetector,
    EventType,
    RawDetection,
    SpeechPolicy,
    SpeechRequest,
    TemporalConfig,
    TrackMemory,
    UpdateResult,
)

WIDTH, HEIGHT = 640, 480


def box(cx: float, cy: float = 240.0, w: float = 60.0, h: float = 60.0):
    return (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)


def det(
    cx: float,
    tid: Optional[int] = 1,
    label: str = "cell phone",
    conf: float = 0.8,
    cy: float = 240.0,
    w: float = 60.0,
    h: float = 60.0,
) -> RawDetection:
    return RawDetection(label, conf, box(cx, cy, w, h), tid)


class Sim:
    def __init__(self, config: Optional[TemporalConfig] = None) -> None:
        self.config = config or TemporalConfig()
        self.memory = TrackMemory(self.config)
        self.detector = EventDetector(self.config)
        self.policy = SpeechPolicy()
        self.frame = -1
        self.events: list[Event] = []
        self.speech: list[SpeechRequest] = []
        self.results: list[UpdateResult] = []

    def step(self, detections, t: float, frame: Optional[int] = None):
        self.frame = self.frame + 1 if frame is None else frame
        result = self.memory.update(detections, t, self.frame, WIDTH, HEIGHT)
        events = self.detector.process(self.memory, result)
        for event in events:
            self.events.append(event)
            request = self.policy.consider(event)
            if request is not None:
                self.speech.append(request)
        self.results.append(result)
        return result, events

    def of(self, kind: EventType) -> list[Event]:
        return [e for e in self.events if e.type is kind]
