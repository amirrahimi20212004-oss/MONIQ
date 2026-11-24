"""World-model records (schema ss.world/0.1). Frozen dataclasses; every field validated on construction.

Rules encoded here:
- An Estimate with basis "unknown" has no value and no interval. A known
  Estimate must carry an interval that contains its value. Precision is never
  implied by a bare number.
- Units are checked per quantity (depth and dimensions in metres, angles in degrees).
- A snapshot is immutable: collections are tuples; as_dict() returns fresh copies.
"""

from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass, field
from typing import Optional

from .coords import AngularExtent, AngularPosition, FrameSize, ImageBox, Interval, NormalisedBox, finite
from .errors import ValidationError

SCHEMA = "ss.world/0.1"

BASES = ("measured", "estimated", "unknown")
QUANTITY_UNITS = {
    "depth": "m",
    "width": "m",
    "height": "m",
    "length": "m",
    "yaw": "deg",
    "pitch": "deg",
    "roll": "deg",
}
LIFECYCLES = ("tentative", "active", "lost", "expired")
FRESHNESS = ("current", "stale", "expired")
VALIDITY = ("current", "stale", "unavailable", "invalid")
DIRECTION_STATUS = ("available", "no_calibration", "calibration_mismatch", "calibration_invalid")
RELATION_KINDS = ("left_of", "right_of", "above", "below", "overlapping", "adjacent_to", "contained_in", "between")
DEPTH_RELATION_KINDS = ("in_front_of", "behind", "inside", "near", "far")


def _confidence(value: object, name: str) -> float:
    value = finite(value, name)
    if not 0.0 <= value <= 1.0:
        raise ValidationError(f"{name} must lie in [0, 1], got {value}")
    return value


def _text(value: object, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"{name} must be a non-empty string")
    return value


@dataclass(frozen=True)
class Estimate:
    quantity: str
    unit: str
    basis: str
    value: Optional[float] = None
    interval: Optional[Interval] = None
    method: Optional[str] = None
    reason: Optional[str] = None  # required when basis == "unknown"

    def __post_init__(self) -> None:
        if self.quantity not in QUANTITY_UNITS:
            raise ValidationError(f"unknown quantity {self.quantity!r}")
        if self.unit != QUANTITY_UNITS[self.quantity]:
            raise ValidationError(f"{self.quantity} must be in {QUANTITY_UNITS[self.quantity]!r}, got {self.unit!r}")
        if self.basis not in BASES:
            raise ValidationError(f"basis must be one of {BASES}, got {self.basis!r}")
        if self.basis == "unknown":
            if self.value is not None or self.interval is not None:
                raise ValidationError(f"an unknown {self.quantity} must have no value and no interval")
            _text(self.reason, "reason for unknown estimate")
        else:
            value = finite(self.value, f"{self.quantity} value")
            if self.interval is None or not self.interval.contains(value):
                raise ValidationError(f"a {self.basis} {self.quantity} needs an interval containing its value")
            _text(self.method, "estimate method")

    @classmethod
    def unknown(cls, quantity: str, reason: str) -> "Estimate":
        return cls(quantity=quantity, unit=QUANTITY_UNITS[quantity], basis="unknown", reason=reason)

    @property
    def known(self) -> bool:
        return self.basis != "unknown"

    def as_dict(self) -> dict:
        return {"quantity": self.quantity, "unit": self.unit, "basis": self.basis, "value": self.value,
                "interval": self.interval.as_dict() if self.interval else None, "method": self.method,
                "reason": self.reason}


@dataclass(frozen=True)
class Freshness:
    observed_at: float      # source timestamp of the object's last observation
    first_seen: float
    frame_time: float       # source timestamp of the frame this snapshot describes
    snapshot_time: float    # builder clock when the snapshot was made
    age_s: float            # snapshot_time - observed_at
    status: str             # current | stale | expired
    hits: int
    tracking_confidence: float

    def __post_init__(self) -> None:
        for name in ("observed_at", "first_seen", "frame_time", "snapshot_time", "age_s"):
            finite(getattr(self, name), name)
        if self.age_s < 0:
            raise ValidationError(f"observation age cannot be negative ({self.age_s})")
        if self.first_seen > self.observed_at:
            raise ValidationError("first_seen is later than the last observation")
        if self.status not in FRESHNESS:
            raise ValidationError(f"freshness status must be one of {FRESHNESS}")
        if isinstance(self.hits, bool) or not isinstance(self.hits, int) or self.hits < 0:
            raise ValidationError("hits must be a non-negative integer")
        _confidence(self.tracking_confidence, "tracking_confidence")

    def as_dict(self) -> dict:
        return {"observed_at": self.observed_at, "first_seen": self.first_seen, "frame_time": self.frame_time,
                "snapshot_time": self.snapshot_time, "age_s": self.age_s, "status": self.status,
                "hits": self.hits, "tracking_confidence": self.tracking_confidence}


@dataclass(frozen=True)
class Provenance:
    source: str                     # producing component, e.g. "second_sight_core.TrackMemory"
    track_id: str                   # TrackMemory record id
    aliases: tuple                  # tracker ids the record has carried
    frame_index: int                # frame of the last observation
    raw_label: str                  # label of the last observation, verbatim
    raw_confidence: float           # detector score of the last observation, verbatim
    raw_bbox: tuple                 # detector box of the last observation, verbatim (pixels)
    observation_digest: str         # sha256 of the verbatim observation
    calibration_ref: Optional[str]  # calibration used for angles, or None

    def as_dict(self) -> dict:
        return {"source": self.source, "track_id": self.track_id, "aliases": list(self.aliases),
                "frame_index": self.frame_index, "raw_label": self.raw_label,
                "raw_confidence": self.raw_confidence, "raw_bbox": list(self.raw_bbox),
                "observation_digest": self.observation_digest, "calibration_ref": self.calibration_ref}


@dataclass(frozen=True)
class SpatialObject:
    object_id: str
    tracking_id: Optional[str]          # ByteTrack-derived id, None for fallback (IoU-matched) records
    category: str
    detection_confidence: float         # raw detector score: NOT a calibrated probability
    lifecycle: str
    observed_now: bool                  # observed in the frame this snapshot describes
    identity_uncertain: bool
    box: ImageBox
    box_normalised: NormalisedBox
    direction: Optional[AngularPosition]
    direction_status: str
    angular_extent: Optional[AngularExtent]
    depth: Estimate
    dimensions: tuple                   # (width, height) Estimates, metres
    orientation: Estimate
    motion_image: tuple                 # sorted (key, value) pairs of MotionEstimate.as_dict(); image frame only
    freshness: Freshness
    provenance: Provenance
    segmentation_ref: Optional[str] = None
    uncertainty_notes: tuple = field(default_factory=tuple)

    def __post_init__(self) -> None:
        _text(self.object_id, "object_id")
        _text(self.category, "category")
        _confidence(self.detection_confidence, "detection_confidence")
        if self.lifecycle not in LIFECYCLES:
            raise ValidationError(f"lifecycle must be one of {LIFECYCLES}")
        if self.direction_status not in DIRECTION_STATUS:
            raise ValidationError(f"direction_status must be one of {DIRECTION_STATUS}")
        if (self.direction is None) != (self.direction_status != "available"):
            raise ValidationError("direction must be present exactly when direction_status is 'available'")
        if self.depth.quantity != "depth":
            raise ValidationError("depth estimate has the wrong quantity")
        if len(self.dimensions) != 2 or [d.quantity for d in self.dimensions] != ["width", "height"]:
            raise ValidationError("dimensions must be (width, height) estimates")
        if self.observed_now and self.freshness.status == "expired":
            raise ValidationError("an expired object cannot be observed now")

    @property
    def is_current(self) -> bool:
        return self.freshness.status == "current"

    def as_dict(self) -> dict:
        return {
            "object_id": self.object_id, "tracking_id": self.tracking_id, "category": self.category,
            "detection_confidence": self.detection_confidence,
            "confidence_note": "raw detector score; not a calibrated probability",
            "lifecycle": self.lifecycle, "observed_now": self.observed_now,
            "identity_uncertain": self.identity_uncertain, "box": self.box.as_dict(),
            "box_normalised": self.box_normalised.as_dict(),
            "direction": self.direction.as_dict() if self.direction else None,
            "direction_status": self.direction_status,
            "angular_extent": self.angular_extent.as_dict() if self.angular_extent else None,
            "depth": self.depth.as_dict(), "position_3d": None,
            "position_3d_reason": "requires depth" if not self.depth.known else "not computed in ss.world/0.1",
            "dimensions": [d.as_dict() for d in self.dimensions], "orientation": self.orientation.as_dict(),
            "motion_image": dict(self.motion_image), "freshness": self.freshness.as_dict(),
            "provenance": self.provenance.as_dict(), "segmentation_ref": self.segmentation_ref,
            "uncertainty_notes": list(self.uncertainty_notes),
        }


@dataclass(frozen=True)
class Relation:
    kind: str
    subject_id: str
    object_id: str
    frame: str                       # "image": relationship between image regions, not physical space
    evidence: tuple                  # sorted (key, value) pairs
    third_id: Optional[str] = None   # for "between": subject lies between object_id and third_id

    def __post_init__(self) -> None:
        if self.kind not in RELATION_KINDS:
            raise ValidationError(f"relation kind must be one of {RELATION_KINDS}")
        if self.frame != "image":
            raise ValidationError("only image-frame relations exist in ss.world/0.1")
        if self.subject_id == self.object_id or (self.kind == "between") != (self.third_id is not None):
            raise ValidationError(f"malformed {self.kind} relation")

    def as_dict(self) -> dict:
        return {"kind": self.kind, "subject": self.subject_id, "object": self.object_id, "third": self.third_id,
                "frame": self.frame, "evidence": dict(self.evidence)}


@dataclass(frozen=True)
class Health:
    validity: str            # current | stale | unavailable | invalid
    camera: str              # ok | disconnected | unknown
    calibration: str         # valid | none | mismatch | invalid
    input: str               # accepted | rejected | none
    reasons: tuple = ()

    def __post_init__(self) -> None:
        if self.validity not in VALIDITY:
            raise ValidationError(f"validity must be one of {VALIDITY}")
        if self.validity != "current" and not self.reasons:
            raise ValidationError("a snapshot that is not current must say why")

    def as_dict(self) -> dict:
        return {"validity": self.validity, "camera": self.camera, "calibration": self.calibration,
                "input": self.input, "reasons": list(self.reasons)}


@dataclass(frozen=True)
class WorldSnapshot:
    sequence: int
    session_id: str
    builder_version: str
    config_digest: str
    snapshot_time: float
    frame_time: Optional[float]
    frame_index: Optional[int]
    frame_size: Optional[FrameSize]
    valid_until: Optional[float]   # after this builder-clock time the snapshot is stale for any consumer
    calibration: Optional[dict]
    health: Health
    objects: tuple = ()
    relations: tuple = ()
    unassessed_relations: tuple = ()   # (kind, reason) pairs that the evidence cannot support
    rejected_inputs: tuple = ()        # (index, reason) pairs from input validation
    identity_changes: tuple = ()       # (kind, track_id, related, detail)
    expired_ids: tuple = ()
    schema: str = SCHEMA

    def __post_init__(self) -> None:
        finite(self.snapshot_time, "snapshot_time")
        if self.health.validity == "current":
            if self.frame_time is None or self.valid_until is None:
                raise ValidationError("a current snapshot needs a frame time and an expiry")
        ids = [o.object_id for o in self.objects]
        if len(ids) != len(set(ids)):
            raise ValidationError("duplicate object_id in snapshot")
        if ids != sorted(ids):
            raise ValidationError("objects must be ordered by object_id (determinism)")

    # ----------------------------------------------------------------- consumers
    def validity_at(self, now: float) -> str:
        """Validity as seen by a consumer at builder-clock time `now`."""
        now = finite(now, "now")
        if self.health.validity != "current":
            return self.health.validity
        if now < self.snapshot_time:
            return "invalid"  # consumer clock is behind the producer: clocks are inconsistent
        if now > self.valid_until:
            return "stale"
        return "current"

    def current_objects(self, now: float) -> tuple:
        """The only safe way to read 'what is there now': empty unless the snapshot is current at `now`."""
        if self.validity_at(now) != "current":
            return ()
        return tuple(o for o in self.objects if o.is_current)

    def object(self, object_id: str) -> SpatialObject:
        for candidate in self.objects:
            if candidate.object_id == object_id:
                return candidate
        raise KeyError(object_id)

    # ---------------------------------------------------------------- serialise
    def content_dict(self) -> dict:
        return {
            "schema": self.schema, "session_id": self.session_id, "builder_version": self.builder_version,
            "config_digest": self.config_digest, "snapshot_time": self.snapshot_time,
            "frame_time": self.frame_time, "frame_index": self.frame_index,
            "frame_size": self.frame_size.as_dict() if self.frame_size else None,
            "valid_until": self.valid_until, "calibration": self.calibration, "health": self.health.as_dict(),
            "objects": [o.as_dict() for o in self.objects], "relations": [r.as_dict() for r in self.relations],
            "unassessed_relations": [{"kind": k, "reason": r} for k, r in self.unassessed_relations],
            "rejected_inputs": [{"index": i, "reason": r} for i, r in self.rejected_inputs],
            "identity_changes": [{"kind": k, "track_id": t, "related": list(rel), "detail": d}
                                 for k, t, rel, d in self.identity_changes],
            "expired_ids": list(self.expired_ids),
        }

    @property
    def digest(self) -> str:
        """sha256 of the content (excludes the builder's sequence counter)."""
        return hashlib.sha256(canonical_json(self.content_dict()).encode()).hexdigest()

    def as_dict(self) -> dict:
        return {"snapshot_id": f"snap-{self.digest[:20]}", "sequence": self.sequence, **self.content_dict()}


def canonical_json(value: object) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


# --------------------------------------------------------------------- dict validation
_SNAPSHOT_KEYS = {"snapshot_id", "sequence", "schema", "session_id", "builder_version", "config_digest",
                  "snapshot_time", "frame_time", "frame_index", "frame_size", "valid_until", "calibration",
                  "health", "objects", "relations", "unassessed_relations", "rejected_inputs",
                  "identity_changes", "expired_ids"}
_OBJECT_KEYS = {"object_id", "tracking_id", "category", "detection_confidence", "confidence_note", "lifecycle",
                "observed_now", "identity_uncertain", "box", "box_normalised", "direction", "direction_status",
                "angular_extent", "depth", "position_3d", "position_3d_reason", "dimensions", "orientation",
                "motion_image", "freshness", "provenance", "segmentation_ref", "uncertainty_notes"}


def _number(value, where):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValidationError(f"{where} must be a finite number, got {value!r}")
    return value


def _estimate_dict(e: dict, where: str) -> None:
    if not isinstance(e, dict):
        raise ValidationError(f"{where} must be an object")
    quantity = e.get("quantity")
    if quantity not in QUANTITY_UNITS:
        raise ValidationError(f"{where}: unknown quantity {quantity!r}")
    if e.get("unit") != QUANTITY_UNITS[quantity]:
        raise ValidationError(f"{where}: {quantity} must be in {QUANTITY_UNITS[quantity]!r}, got {e.get('unit')!r}")
    if e.get("basis") not in BASES:
        raise ValidationError(f"{where}: invalid basis {e.get('basis')!r}")
    if e["basis"] == "unknown" and (e.get("value") is not None or e.get("interval") is not None):
        raise ValidationError(f"{where}: an unknown estimate must not carry a value")
    if e["basis"] != "unknown":
        _number(e.get("value"), f"{where}.value")
        interval = e.get("interval")
        if not isinstance(interval, dict) or not (_number(interval.get("low"), where) <= e["value"]
                                                  <= _number(interval.get("high"), where)):
            raise ValidationError(f"{where}: a known estimate needs an interval containing its value")


def validate_snapshot_dict(data: object) -> None:
    """Validate a serialised snapshot (for example one read back from a log). Raises ValidationError."""
    if not isinstance(data, dict):
        raise ValidationError("snapshot must be an object")
    missing, extra = _SNAPSHOT_KEYS - set(data), set(data) - _SNAPSHOT_KEYS
    if missing or extra:
        raise ValidationError(f"snapshot fields: missing {sorted(missing)}, unexpected {sorted(extra)}")
    if data["schema"] != SCHEMA:
        raise ValidationError(f"unsupported schema {data['schema']!r}")
    _number(data["snapshot_time"], "snapshot_time")
    health = data["health"]
    if not isinstance(health, dict) or health.get("validity") not in VALIDITY:
        raise ValidationError("health.validity is missing or invalid")
    if health["validity"] == "current":
        _number(data["frame_time"], "frame_time")
        _number(data["valid_until"], "valid_until")
        if data["valid_until"] < data["frame_time"]:
            raise ValidationError("valid_until precedes frame_time")
    size = data["frame_size"]
    for k, obj in enumerate(data["objects"]):
        where = f"objects[{k}]"
        if not isinstance(obj, dict):
            raise ValidationError(f"{where} must be an object")
        missing, extra = _OBJECT_KEYS - set(obj), set(obj) - _OBJECT_KEYS
        if missing or extra:
            raise ValidationError(f"{where} fields: missing {sorted(missing)}, unexpected {sorted(extra)}")
        conf = _number(obj["detection_confidence"], f"{where}.detection_confidence")
        if not 0.0 <= conf <= 1.0:
            raise ValidationError(f"{where}.detection_confidence must lie in [0, 1], got {conf}")
        if obj["lifecycle"] not in LIFECYCLES:
            raise ValidationError(f"{where}.lifecycle invalid")
        box = obj["box"]
        if box.get("frame") != "image" or box.get("unit") != "px":
            raise ValidationError(f"{where}.box must be in the image frame, in px")
        x1, y1, x2, y2 = (_number(box.get(c), f"{where}.box.{c}") for c in ("x1", "y1", "x2", "y2"))
        if not (0 <= x1 < x2 <= size["width"] and 0 <= y1 < y2 <= size["height"]):
            raise ValidationError(f"{where}.box lies outside the frame or has no area")
        direction = obj["direction"]
        if direction is not None:
            if direction.get("frame") != "angular" or direction.get("unit") != "deg":
                raise ValidationError(f"{where}.direction must be angular, in deg")
            for c in ("azimuth", "elevation"):
                if not -90 < _number(direction.get(c), f"{where}.direction.{c}") < 90:
                    raise ValidationError(f"{where}.direction.{c} out of range")
        _estimate_dict(obj["depth"], f"{where}.depth")
        if obj["position_3d"] is not None and obj["depth"]["basis"] == "unknown":
            raise ValidationError(f"{where}: a 3-D position without depth is fabricated")
        for d in obj["dimensions"]:
            _estimate_dict(d, f"{where}.dimensions")
        _estimate_dict(obj["orientation"], f"{where}.orientation")
        fresh = obj["freshness"]
        for c in ("observed_at", "frame_time", "snapshot_time", "age_s"):
            _number(fresh.get(c), f"{where}.freshness.{c}")
        if fresh["age_s"] < 0:
            raise ValidationError(f"{where}.freshness.age_s is negative")
        if fresh.get("status") not in FRESHNESS:
            raise ValidationError(f"{where}.freshness.status invalid")
    for k, rel in enumerate(data["relations"]):
        if rel.get("kind") not in RELATION_KINDS or rel.get("frame") != "image":
            raise ValidationError(f"relations[{k}] is not a supported image-frame relation")
