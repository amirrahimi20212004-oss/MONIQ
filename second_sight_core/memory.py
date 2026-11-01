"""Short-term track memory with an explicit, testable lifecycle.

Identity policy: tracker IDs are temporary labels from ByteTrack, not proof
that two observations are the same physical object. Records are merged only
when the evidence is unambiguous; every uncertain case is reported in
`UpdateResult.identity_notes` instead of being resolved silently.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable, Optional

from .config import TemporalConfig
from .motion import (
    CameraStatus,
    MotionEstimate,
    MotionLabel,
    assess_camera_motion,
    estimate_motion,
    with_certainty,
)
from .records import (
    Observation,
    RawDetection,
    TrackRecord,
    TrackState,
    bbox_iou,
    new_record,
    region_for,
)

_NOT_OBSERVED = MotionEstimate(
    label=MotionLabel.UNKNOWN, reason="not currently observed"
)
_EVICTION_ORDER = {
    TrackState.EXPIRED: 0,
    TrackState.LOST: 1,
    TrackState.TENTATIVE: 2,
    TrackState.ACTIVE: 3,
}


@dataclass(frozen=True)
class IdentityNote:
    """An identity decision worth logging for later review."""

    kind: str  # adopted | ambiguous_adoption | ambiguous_match | possible_id_swap | duplicate_tracker_id
    track_id: str
    related_ids: tuple[str, ...] = ()
    detail: str = ""


@dataclass
class UpdateResult:
    frame_index: int
    timestamp: float
    rejected: bool = False
    rejection_reason: str = ""
    discontinuity: bool = False
    renamed: dict[str, str] = field(default_factory=dict)
    identity_notes: list[IdentityNote] = field(default_factory=list)
    # (track_id, state before eviction, label)
    evicted: list[tuple[str, TrackState, str]] = field(default_factory=list)
    removed: list[str] = field(default_factory=list)
    dropped_tentative: list[str] = field(default_factory=list)
    dropped_detections: int = 0
    camera_status: CameraStatus = CameraStatus.UNAVAILABLE


class TrackMemory:
    def __init__(self, config: Optional[TemporalConfig] = None) -> None:
        self.config = config or TemporalConfig()
        self._records: dict[str, TrackRecord] = {}
        self._fallback_sequence = 0
        self._last_time: Optional[float] = None
        self.frame_index = -1
        self.camera_status = CameraStatus.UNAVAILABLE

    @property
    def records(self) -> dict[str, TrackRecord]:
        """Read-only by convention."""
        return self._records

    def describe(self, now: float) -> list[dict]:
        return [
            record.describe(now, self.frame_index)
            for record in self._records.values()
        ]

    # ------------------------------------------------------------------ update
    def update(
        self,
        detections: Iterable[RawDetection],
        now: float,
        frame_index: int,
        frame_width: float,
        frame_height: float,
    ) -> UpdateResult:
        result = UpdateResult(frame_index=frame_index, timestamp=now)
        if self._last_time is not None and now < self._last_time:
            result.rejected = True
            result.rejection_reason = (
                f"timestamp went backwards ({now:.3f} < {self._last_time:.3f})"
            )
            return result
        if frame_index <= self.frame_index:
            result.rejected = True
            result.rejection_reason = (
                f"frame index did not increase ({frame_index} <= {self.frame_index})"
            )
            return result
        if frame_width <= 0 or frame_height <= 0:
            result.rejected = True
            result.rejection_reason = "invalid frame size"
            return result

        if (
            self._last_time is not None
            and now - self._last_time > self.config.max_frame_gap_seconds
        ):
            # Velocity across a stall or seek is meaningless.
            result.discontinuity = True
            for record in self._records.values():
                record.motion_reset_at = now
        self._last_time = now
        self.frame_index = frame_index

        previous_boxes = {
            track_id: record.last_observation.bbox
            for track_id, record in self._records.items()
            if record.state is not TrackState.EXPIRED
        }
        matched: set[str] = set()
        valid = [d for d in detections if _valid_detection(d)]
        # Highest-confidence detections claim records first.
        valid.sort(key=lambda d: -d.confidence)
        with_id = [d for d in valid if d.tracker_id is not None]
        without_id = [d for d in valid if d.tracker_id is None]

        for detection in with_id:
            record = self._resolve_tracked(detection, previous_boxes, matched, now, result)
            if record is not None:
                self._observe(record, detection, now, frame_index, frame_width)
                matched.add(record.track_id)

        for detection in without_id:
            record = self._resolve_untracked(detection, matched, now, result)
            if record is not None:
                self._observe(record, detection, now, frame_index, frame_width)
                matched.add(record.track_id)

        self._advance_lifecycle(now, frame_index, result)
        self._update_motion(now, frame_index, frame_width, frame_height, result)
        return result

    # --------------------------------------------------------------- identity
    def _resolve_tracked(
        self,
        detection: RawDetection,
        previous_boxes: dict[str, tuple[float, float, float, float]],
        matched: set[str],
        now: float,
        result: UpdateResult,
    ) -> Optional[TrackRecord]:
        track_id = f"bt:{detection.tracker_id}"
        if track_id in matched:
            result.identity_notes.append(
                IdentityNote("duplicate_tracker_id", track_id, detail="second box ignored")
            )
            return None

        record = self._records.get(track_id)
        if record is not None and record.state is TrackState.EXPIRED:
            # An expired record is history; a reused ID starts a new record.
            del self._records[track_id]
            result.removed.append(track_id)
            record = None

        if record is not None:
            own_iou = bbox_iou(detection.bbox, record.last_observation.bbox)
            if own_iou < self.config.identity_jump_iou:
                others = tuple(
                    other_id
                    for other_id, box in previous_boxes.items()
                    if other_id != track_id
                    and bbox_iou(detection.bbox, box) >= self.config.match_iou
                )
                if others:
                    record.identity_uncertain = True
                    result.identity_notes.append(
                        IdentityNote(
                            "possible_id_swap",
                            track_id,
                            others,
                            f"box jumped onto previous position of {', '.join(others)}",
                        )
                    )
            return record

        # Unknown tracker ID: adopt a recent fallback record only if unambiguous.
        candidates = [
            (bbox_iou(detection.bbox, r.last_observation.bbox), r)
            for r in self._records.values()
            if r.is_fallback
            and r.track_id not in matched
            and r.state is not TrackState.EXPIRED
            and now - r.last_seen <= self.config.adopt_within_seconds
            and _label_compatible(detection.label, r)
        ]
        candidates = [c for c in candidates if c[0] >= self.config.match_iou]
        candidates.sort(key=lambda c: -c[0])
        if candidates and (
            len(candidates) == 1
            or candidates[0][0] - candidates[1][0] >= self.config.ambiguity_margin
        ):
            adopted = candidates[0][1]
            old_id = adopted.track_id
            del self._records[old_id]
            adopted.aliases.append(old_id)
            adopted.track_id = track_id
            self._records[track_id] = adopted
            result.renamed[old_id] = track_id
            result.identity_notes.append(
                IdentityNote(
                    "adopted",
                    track_id,
                    (old_id,),
                    f"IoU {candidates[0][0]:.2f} with untracked record",
                )
            )
            return adopted
        if len(candidates) > 1:
            result.identity_notes.append(
                IdentityNote(
                    "ambiguous_adoption",
                    track_id,
                    tuple(c[1].track_id for c in candidates),
                    "several untracked records overlap; kept separate",
                )
            )
        return self._create(track_id, now, matched, result)

    def _resolve_untracked(
        self,
        detection: RawDetection,
        matched: set[str],
        now: float,
        result: UpdateResult,
    ) -> Optional[TrackRecord]:
        candidates = [
            (bbox_iou(detection.bbox, r.last_observation.bbox), r)
            for r in self._records.values()
            if r.track_id not in matched
            and r.state is not TrackState.EXPIRED
            and _label_compatible(detection.label, r)
        ]
        candidates = [c for c in candidates if c[0] >= self.config.match_iou]
        candidates.sort(key=lambda c: -c[0])
        if candidates and (
            len(candidates) == 1
            or candidates[0][0] - candidates[1][0] >= self.config.ambiguity_margin
        ):
            return candidates[0][1]

        self._fallback_sequence += 1
        track_id = f"fb:{self._fallback_sequence}"
        if len(candidates) > 1:
            result.identity_notes.append(
                IdentityNote(
                    "ambiguous_match",
                    track_id,
                    tuple(c[1].track_id for c in candidates),
                    "untracked box overlaps several records; kept separate",
                )
            )
        return self._create(track_id, now, matched, result)

    def _create(
        self, track_id: str, now: float, matched: set[str], result: UpdateResult
    ) -> Optional[TrackRecord]:
        if len(self._records) >= self.config.max_tracks and not self._evict_one(
            matched, result
        ):
            result.dropped_detections += 1
            return None
        record = new_record(
            track_id,
            now,
            self.config.history_length,
            self.config.tracking_window_frames,
        )
        self._records[track_id] = record
        return record

    def _evict_one(self, matched: set[str], result: UpdateResult) -> bool:
        evictable = [r for r in self._records.values() if r.track_id not in matched]
        if not evictable:
            return False
        victim = min(
            evictable, key=lambda r: (_EVICTION_ORDER[r.state], r.last_seen)
        )
        del self._records[victim.track_id]
        result.evicted.append((victim.track_id, victim.state, victim.label))
        return True

    # ------------------------------------------------------------- lifecycle
    def _observe(
        self,
        record: TrackRecord,
        detection: RawDetection,
        now: float,
        frame_index: int,
        frame_width: float,
    ) -> None:
        x1, _, x2, _ = detection.bbox
        record.history.append(
            Observation(
                timestamp=now,
                frame_index=frame_index,
                label=detection.label,
                confidence=detection.confidence,
                bbox=detection.bbox,
                region=region_for((x1 + x2) / 2, frame_width),
            )
        )
        record.last_seen = now
        record.last_frame_index = frame_index
        record.hits += 1

    def _advance_lifecycle(
        self, now: float, frame_index: int, result: UpdateResult
    ) -> None:
        config = self.config
        for track_id in list(self._records):
            record = self._records[track_id]
            seen = record.observed_in_frame(frame_index)
            record.tracking_window.append(seen)
            if seen:
                if record.state is TrackState.TENTATIVE:
                    if record.hits >= config.min_confirmations:
                        record.state = TrackState.ACTIVE
                elif record.state is TrackState.LOST:
                    record.state = TrackState.ACTIVE
                continue

            missed = frame_index - record.last_frame_index
            age = now - record.last_seen
            gone = (
                missed >= config.lost_after_missed_frames
                and age >= config.lost_after_seconds
            )
            if record.state is TrackState.TENTATIVE and gone:
                del self._records[track_id]
                result.dropped_tentative.append(track_id)
            elif record.state is TrackState.ACTIVE and gone:
                record.state = TrackState.LOST
            elif (
                record.state is TrackState.LOST
                and age >= config.memory_ttl_seconds
            ):
                record.state = TrackState.EXPIRED
            elif (
                record.state is TrackState.EXPIRED
                and age >= config.memory_ttl_seconds + config.expired_retention_seconds
            ):
                del self._records[track_id]
                result.removed.append(track_id)

    def _update_motion(
        self,
        now: float,
        frame_index: int,
        frame_width: float,
        frame_height: float,
        result: UpdateResult,
    ) -> None:
        observed: list[TrackRecord] = []
        for record in self._records.values():
            if not record.observed_in_frame(frame_index):
                record.motion = _NOT_OBSERVED
                continue
            record.motion = estimate_motion(
                record.history,
                now=now,
                first_seen=record.first_seen,
                reset_at=record.motion_reset_at,
                previous=record.motion.label,
                frame_width=frame_width,
                frame_height=frame_height,
                config=self.config,
            )
            observed.append(record)

        active = [r for r in observed if r.state is TrackState.ACTIVE]
        self.camera_status = assess_camera_motion(
            [r.motion for r in active], self.config
        )
        result.camera_status = self.camera_status
        still = {
            r.track_id for r in active if r.motion.label is MotionLabel.STATIONARY
        }
        for record in observed:
            record.motion = with_certainty(
                record.motion,
                camera=self.camera_status,
                has_static_reference=bool(still - {record.track_id}),
            )


def _valid_detection(detection: RawDetection) -> bool:
    x1, y1, x2, y2 = detection.bbox
    values = (x1, y1, x2, y2, detection.confidence)
    if any(v != v or v in (float("inf"), float("-inf")) for v in values):
        return False
    return x2 > x1 and y2 > y1 and 0.0 <= detection.confidence <= 1.0


def _label_compatible(label: str, record: TrackRecord) -> bool:
    return any(observation.label == label for observation in record.history)
