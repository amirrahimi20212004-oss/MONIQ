"""Turn per-frame track changes into sparse, structured events.

The detector remembers what it last *reported* for each track and emits an
event only when that changes, so an unchanging scene produces no events.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

from .config import TemporalConfig
from .memory import TrackMemory, UpdateResult
from .motion import CameraStatus, MotionLabel
from .records import TrackRecord, TrackState


class EventType(str, Enum):
    APPEARED = "appeared"
    REGION_CHANGED = "region_changed"
    STARTED_MOVING = "started_moving"
    BECAME_STATIONARY = "became_stationary"
    LOST = "lost"
    REAPPEARED = "reappeared"
    EXPIRED = "expired"
    CAMERA_MOTION_SUSPECTED = "camera_motion_suspected"
    IDENTITY_ADOPTED = "identity_adopted"
    IDENTITY_UNCERTAIN = "identity_uncertain"
    TIMESTAMP_DISCONTINUITY = "timestamp_discontinuity"
    FRAME_REJECTED = "frame_rejected"


@dataclass(frozen=True)
class Event:
    type: EventType
    timestamp: float
    frame_index: int
    track_id: Optional[str] = None
    label: Optional[str] = None
    region: Optional[str] = None
    certainty: str = "observed"
    details: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "type": self.type.value,
            "timestamp": round(self.timestamp, 4),
            "frame_index": self.frame_index,
            "track_id": self.track_id,
            "label": self.label,
            "region": self.region,
            "certainty": self.certainty,
            "details": self.details,
        }


@dataclass
class _Reported:
    state: TrackState
    motion: MotionLabel
    region: str


class EventDetector:
    def __init__(self, config: Optional[TemporalConfig] = None) -> None:
        self.config = config or TemporalConfig()
        self._reported: dict[str, _Reported] = {}
        self._last_emitted: dict[tuple[str, EventType], float] = {}
        self._camera_status = CameraStatus.UNAVAILABLE

    def process(self, memory: TrackMemory, result: UpdateResult) -> list[Event]:
        now, frame = result.timestamp, result.frame_index
        if result.rejected:
            return [
                Event(
                    EventType.FRAME_REJECTED,
                    now,
                    frame,
                    certainty="n/a",
                    details={"reason": result.rejection_reason},
                )
            ]

        events: list[Event] = []
        if result.discontinuity:
            events.append(
                Event(
                    EventType.TIMESTAMP_DISCONTINUITY,
                    now,
                    frame,
                    certainty="n/a",
                    details={"action": "motion windows reset"},
                )
            )

        for old_id, new_id in result.renamed.items():
            if old_id in self._reported:
                self._reported[new_id] = self._reported.pop(old_id)
            for (track_id, kind), when in list(self._last_emitted.items()):
                if track_id == old_id:
                    self._last_emitted[(new_id, kind)] = when

        for note in result.identity_notes:
            record = memory.records.get(note.track_id)
            kind = (
                EventType.IDENTITY_ADOPTED
                if note.kind == "adopted"
                else EventType.IDENTITY_UNCERTAIN
            )
            if kind is EventType.IDENTITY_UNCERTAIN and not self._cooled(
                note.track_id, kind, now
            ):
                continue
            events.append(
                Event(
                    kind,
                    now,
                    frame,
                    note.track_id,
                    record.label if record else None,
                    record.last_observation.region if record else None,
                    certainty="uncertain" if kind is EventType.IDENTITY_UNCERTAIN else "probable",
                    details={
                        "reason": note.kind,
                        "related_ids": list(note.related_ids),
                        "detail": note.detail,
                    },
                )
            )

        for track_id, state, label in result.evicted:
            reported = self._reported.pop(track_id, None)
            if reported and reported.state in (TrackState.ACTIVE, TrackState.LOST):
                events.append(
                    Event(
                        EventType.EXPIRED,
                        now,
                        frame,
                        track_id,
                        label,
                        reported.region,
                        details={"reason": "evicted: memory capacity reached"},
                    )
                )

        for record in memory.records.values():
            events.extend(self._track_events(record, now, frame))

        for track_id in list(self._reported):
            if track_id not in memory.records:
                del self._reported[track_id]

        status = memory.camera_status
        if (
            status is CameraStatus.SUSPECTED
            and self._camera_status is not CameraStatus.SUSPECTED
            and self._cooled("*", EventType.CAMERA_MOTION_SUSPECTED, now)
        ):
            events.append(
                Event(
                    EventType.CAMERA_MOTION_SUSPECTED,
                    now,
                    frame,
                    certainty="uncertain",
                    details={
                        "evidence": "tracked objects share the same image motion",
                        "note": "evidence of possible camera movement, not proof",
                    },
                )
            )
        self._camera_status = status
        return events

    # ------------------------------------------------------------------ helpers
    def _cooled(self, track_id: str, kind: EventType, now: float) -> bool:
        last = self._last_emitted.get((track_id, kind))
        if last is not None and now - last < self.config.event_cooldown_seconds:
            return False
        self._last_emitted[(track_id, kind)] = now
        return True

    def _track_events(self, record: TrackRecord, now: float, frame: int) -> list[Event]:
        reported = self._reported.get(record.track_id)
        last = record.last_observation

        def make(kind: EventType, certainty: str = "observed", **details) -> Event:
            return Event(
                kind,
                now,
                frame,
                record.track_id,
                record.label,
                last.region,
                certainty,
                details,
            )

        state = record.state
        if state is TrackState.TENTATIVE:
            if reported is None:
                self._reported[record.track_id] = _Reported(
                    state, record.motion.label, last.region
                )
            return []

        if reported is None or reported.state is TrackState.TENTATIVE:
            if state is not TrackState.ACTIVE:
                return []
            self._reported[record.track_id] = _Reported(
                state, record.motion.label, last.region
            )
            return [
                make(
                    EventType.APPEARED,
                    detection_confidence=round(last.confidence, 3),
                    bbox=[round(v, 1) for v in last.bbox],
                    identity_uncertain=record.identity_uncertain,
                )
            ]

        if state is TrackState.LOST:
            if reported.state is TrackState.ACTIVE:
                reported.state = state
                return [
                    make(
                        EventType.LOST,
                        last_observed_timestamp=last.timestamp,
                        last_observed_region=last.region,
                        position_is_current=False,
                    )
                ]
            return []

        if state is TrackState.EXPIRED:
            if reported.state in (TrackState.ACTIVE, TrackState.LOST):
                reported.state = state
                return [
                    make(
                        EventType.EXPIRED,
                        reason="not observed within memory time",
                        last_observed_timestamp=last.timestamp,
                    )
                ]
            return []

        # ACTIVE
        if reported.state is TrackState.LOST:
            reported.state = state
            previous = record.history[-2] if len(record.history) >= 2 else last
            reported.region = last.region
            return [
                make(
                    EventType.REAPPEARED,
                    unobserved_seconds=round(last.timestamp - previous.timestamp, 3),
                    previous_region=previous.region,
                    identity_basis="tracker id (not proof of same physical object)",
                )
            ]

        events: list[Event] = []
        motion = record.motion
        if record.observed_in_frame(frame) and motion.has_velocity:
            if motion.label.is_moving and motion.label is not reported.motion:
                if self._cooled(record.track_id, EventType.STARTED_MOVING, now):
                    reported.motion = motion.label
                    events.append(
                        make(
                            EventType.STARTED_MOVING,
                            motion.certainty.value,
                            direction=motion.label.value,
                            frame_of_reference="image",
                            reason=motion.reason,
                        )
                    )
            elif motion.label is MotionLabel.STATIONARY:
                if reported.motion.is_moving:
                    if self._cooled(record.track_id, EventType.BECAME_STATIONARY, now):
                        reported.motion = motion.label
                        events.append(
                            make(
                                EventType.BECAME_STATIONARY,
                                motion.certainty.value,
                                frame_of_reference="image",
                            )
                        )
                else:
                    reported.motion = motion.label

        if record.observed_in_frame(frame) and last.region != reported.region:
            recent = list(record.history)[-self.config.region_confirmations :]
            stable = len(recent) == self.config.region_confirmations and all(
                o.region == last.region for o in recent
            )
            if stable and self._cooled(record.track_id, EventType.REGION_CHANGED, now):
                events.append(
                    make(EventType.REGION_CHANGED, previous_region=reported.region)
                )
                reported.region = last.region
        return events
