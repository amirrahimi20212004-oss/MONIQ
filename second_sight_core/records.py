"""Track records: what was observed, when, and how sure we are.

Four quantities are kept deliberately separate:

- observed state:   what the detector reported in the *current* frame
- last-observed:    the most recent observation, which may be old
- detection conf.:  the detector's score for that last observation
- tracking conf.:   fraction of recent frames in which the track was matched
- staleness:        seconds since the last observation

A LOST track's position is always the last-observed position, never an
extrapolation.
"""

from __future__ import annotations

from collections import Counter, deque
from dataclasses import dataclass, field
from enum import Enum
from typing import Deque, Optional

from .motion import MotionEstimate

BBox = tuple[float, float, float, float]


class TrackState(str, Enum):
    TENTATIVE = "tentative"  # seen, not yet confirmed
    ACTIVE = "active"  # confirmed and recently observed
    LOST = "lost"  # temporarily not observed; position is last-observed only
    EXPIRED = "expired"  # no longer tracked


@dataclass(frozen=True)
class RawDetection:
    """A detector output before identity resolution."""

    label: str
    confidence: float
    bbox: BBox
    tracker_id: Optional[int] = None


@dataclass(frozen=True)
class Observation:
    timestamp: float
    frame_index: int
    label: str
    confidence: float
    bbox: BBox
    region: str

    @property
    def centre(self) -> tuple[float, float]:
        x1, y1, x2, y2 = self.bbox
        return ((x1 + x2) / 2, (y1 + y2) / 2)

    @property
    def area(self) -> float:
        x1, y1, x2, y2 = self.bbox
        return max(0.0, x2 - x1) * max(0.0, y2 - y1)


def region_for(centre_x: float, frame_width: float) -> str:
    """Coarse image region in thirds. Boundaries belong to 'centre'."""
    if centre_x < frame_width / 3:
        return "left"
    if centre_x > frame_width * 2 / 3:
        return "right"
    return "centre"


def bbox_iou(first: BBox, second: BBox) -> float:
    ax1, ay1, ax2, ay2 = first
    bx1, by1, bx2, by2 = second
    ix1, iy1 = max(ax1, bx1), max(ay1, by1)
    ix2, iy2 = min(ax2, bx2), min(ay2, by2)
    intersection = max(0.0, ix2 - ix1) * max(0.0, iy2 - iy1)
    union = (
        max(0.0, ax2 - ax1) * max(0.0, ay2 - ay1)
        + max(0.0, bx2 - bx1) * max(0.0, by2 - by1)
        - intersection
    )
    return intersection / union if union > 0 else 0.0


@dataclass
class TrackRecord:
    track_id: str
    first_seen: float
    history: Deque[Observation]
    tracking_window: Deque[bool]
    last_seen: float = 0.0
    last_frame_index: int = -1
    hits: int = 0
    state: TrackState = TrackState.TENTATIVE
    motion: MotionEstimate = field(default_factory=MotionEstimate)
    motion_reset_at: float = float("-inf")
    # Set when the tracker ID may now refer to a different physical object.
    identity_uncertain: bool = False
    # Tracker IDs this record has carried (fallback -> ByteTrack adoption).
    aliases: list[str] = field(default_factory=list)

    @property
    def is_fallback(self) -> bool:
        return self.track_id.startswith("fb:")

    @property
    def last_observation(self) -> Observation:
        return self.history[-1]

    @property
    def label(self) -> str:
        """Confidence-weighted majority label over the retained history."""
        votes: Counter[str] = Counter()
        for observation in self.history:
            votes[observation.label] += observation.confidence
        # Ties resolve to the most recent label, which is deterministic.
        best = max(votes.values())
        for observation in reversed(self.history):
            if votes[observation.label] == best:
                return observation.label
        return self.history[-1].label  # pragma: no cover

    @property
    def detection_confidence(self) -> float:
        return self.last_observation.confidence

    @property
    def tracking_confidence(self) -> float:
        if not self.tracking_window:
            return 0.0
        return sum(self.tracking_window) / len(self.tracking_window)

    def observed_in_frame(self, frame_index: int) -> bool:
        return self.last_frame_index == frame_index

    def seconds_since_observed(self, now: float) -> float:
        return max(0.0, now - self.last_seen)

    def describe(self, now: float, frame_index: int) -> dict:
        """A JSON-ready view that never presents stale data as current."""
        last = self.last_observation
        observed_now = self.observed_in_frame(frame_index)
        return {
            "track_id": self.track_id,
            "label": self.label,
            "state": self.state.value,
            "observed_now": observed_now,
            "last_observed": {
                "timestamp": last.timestamp,
                "bbox": [round(v, 1) for v in last.bbox],
                "region": last.region,
            },
            "current_position": (
                {"bbox": [round(v, 1) for v in last.bbox], "region": last.region}
                if observed_now
                else None
            ),
            "seconds_since_observed": round(self.seconds_since_observed(now), 3),
            "detection_confidence": round(last.confidence, 3),
            "tracking_confidence": round(self.tracking_confidence, 3),
            "first_seen": self.first_seen,
            "motion": self.motion.as_dict(),
            "identity_uncertain": self.identity_uncertain,
            "aliases": list(self.aliases),
        }


def new_record(
    track_id: str, now: float, history_length: int, tracking_window_frames: int
) -> TrackRecord:
    return TrackRecord(
        track_id=track_id,
        first_seen=now,
        history=deque(maxlen=history_length),
        tracking_window=deque(maxlen=tracking_window_frames),
    )
