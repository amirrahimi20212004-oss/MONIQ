"""Decide which events deserve speech. Silence is the default.

Spoken: an object becoming confirmed, and left/right image motion only when
the motion certainty is SUPPORTED. Nothing here gives distance, collision,
safety or steering advice.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from .events import Event, EventType
from .motion import MotionCertainty

# Words that would imply navigation, distance or safety judgements.
FORBIDDEN_TERMS = (
    "distance",
    "collision",
    "collide",
    "safe",
    "danger",
    "stop",
    "approach",
    "closer",
    "metre",
    "meter",
    "turn",
    "walk",
    "move toward",
)


@dataclass(frozen=True)
class SpeechRequest:
    track_id: str
    kind: str
    signature: str
    message: str
    region: str
    priority: int  # lower is more important


def region_phrase(region: str) -> str:
    # Kept identical to V0.2 wording.
    return "ahead" if region == "centre" else f"on your {region}"


class SpeechPolicy:
    def __init__(self, repeat_suppression_seconds: float = 10.0) -> None:
        self.repeat_suppression_seconds = repeat_suppression_seconds
        # (label, region) -> last time announced. Guards against a tracker ID
        # switch re-announcing the same object in the same place.
        self._recent: dict[tuple[str, str], float] = {}

    def consider(self, event: Event) -> Optional[SpeechRequest]:
        request = self._build(event)
        if request is not None and event.label is not None:
            # Check our wording only: COCO labels such as "stop sign" are fine.
            wording = request.message.replace(event.label, "").lower()
            if any(term in wording for term in FORBIDDEN_TERMS):
                return None
        return request

    def _build(self, event: Event) -> Optional[SpeechRequest]:
        if event.track_id is None or event.label is None or event.region is None:
            return None
        base_priority = 10 if event.region == "centre" else 20

        if event.type is EventType.APPEARED:
            key = (event.label, event.region)
            last = self._recent.get(key)
            if last is not None and event.timestamp - last < self.repeat_suppression_seconds:
                return None
            self._recent[key] = event.timestamp
            return SpeechRequest(
                track_id=event.track_id,
                kind="new",
                signature="new",
                message=f"{event.label} {region_phrase(event.region)}",
                region=event.region,
                priority=base_priority,
            )

        if event.type is EventType.STARTED_MOVING:
            direction = event.details.get("direction", "")
            if direction not in ("moving_left", "moving_right"):
                return None
            if event.certainty != MotionCertainty.SUPPORTED.value:
                return None
            side = direction.removeprefix("moving_")
            return SpeechRequest(
                track_id=event.track_id,
                kind="motion",
                signature=f"motion:{side}:{event.region}",
                message=f"{event.label} moving {side} in view",
                region=event.region,
                priority=base_priority + 5,
            )
        return None
