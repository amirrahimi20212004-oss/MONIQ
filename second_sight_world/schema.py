"""World-model records (schema ss.world/0.2). Frozen dataclasses; every field validated on construction.

THE ACCESS RULE (SS-SPATIAL-002): a consumer that wants "what is there now" calls

    view = snapshot.view(now)

and reads `view.objects` (confirmed objects observed in the snapshot's frame) or
`view.unconfirmed` (tentative tracks, kept apart). Both are EMPTY unless the
snapshot is valid at `now`. There is no other current-object accessor: the
snapshot does not expose `objects`, `object()` or `current_objects()`, and no
object record carries a "current" flag. Records can only be read raw through
`historical_records()`, whose records say what was observed and when, never
that it is current.

Other rules:
- An Estimate with basis "unknown" has no value and no interval; a known one needs
  an interval containing its value and a method.
- Units are checked per quantity.
- A snapshot is immutable: collections are tuples, the calibration summary is a
  frozen record, as_dict() returns fresh copies. (Python can always be forced with
  object.__setattr__; immutability here is by construction, not tamper-proofing.)
"""

from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass, field
from functools import cached_property
from typing import Iterable, Optional

from .coords import AngularExtent, AngularPosition, FrameSize, ImageBox, Interval, NormalisedBox, finite
from .errors import ValidationError
from .relations import DEPTH_RELATION_KINDS, RELATION_KINDS, Relation, RelationConfig, derive_relations, relations_of, unassessed

SCHEMA = "ss.world/0.2"

BASES = ("measured", "estimated", "unknown")
QUANTITY_UNITS = {"depth": "m", "width": "m", "height": "m", "length": "m", "yaw": "deg", "pitch": "deg", "roll": "deg"}
LIFECYCLES = ("tentative", "active", "lost", "expired")
OBSERVATION = ("observed_in_frame", "last_known")
VALIDITY = ("current", "degraded", "stale", "unavailable", "invalid")
DIRECTION_STATUS = ("available", "no_calibration", "calibration_mismatch", "calibration_invalid")
FLAGS = ("tentative", "last_known_position", "identity_uncertain", "no_tracker_identity", "identity_adopted",
         "box_clipped", "camera_motion_suspected", "direction_uncertainty_unknown", "motion_image_plane_only",
         "synthetic_calibration")
DIAGNOSTIC_KINDS = ("input_rejected", "input_irregular", "input_out_of_frame", "input_duplicate", "input_dropped_by_core",
                    "object_excluded", "identity_renamed", "identity_note", "calibration_changed",
                    "calibration_none", "calibration_mismatch", "calibration_invalid")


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
    reason: Optional[str] = None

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
    """When the object was observed. Facts only: it never claims the object is current."""

    observed_at: float          # source timestamp of the object's last observation
    first_seen: float
    frame_time: float           # source timestamp of the frame the snapshot describes
    snapshot_time: float        # builder clock when the snapshot was made
    age_at_build_s: float       # snapshot_time - observed_at
    observation: str            # observed_in_frame | last_known
    hits: int
    tracking_confidence: float

    def __post_init__(self) -> None:
        for name in ("observed_at", "first_seen", "frame_time", "snapshot_time", "age_at_build_s"):
            finite(getattr(self, name), name)
        if self.age_at_build_s < 0:
            raise ValidationError(f"observation age cannot be negative ({self.age_at_build_s})")
        if self.first_seen > self.observed_at:
            raise ValidationError("first_seen is later than the last observation")
        if self.observation not in OBSERVATION:
            raise ValidationError(f"observation must be one of {OBSERVATION}")
        if isinstance(self.hits, bool) or not isinstance(self.hits, int) or self.hits < 0:
            raise ValidationError("hits must be a non-negative integer")
        _confidence(self.tracking_confidence, "tracking_confidence")

    def age_at(self, now: float) -> float:
        return finite(now, "now") - self.observed_at

    def as_dict(self) -> dict:
        return {"observed_at": self.observed_at, "first_seen": self.first_seen, "frame_time": self.frame_time,
                "snapshot_time": self.snapshot_time, "age_at_build_s": self.age_at_build_s,
                "observation": self.observation, "hits": self.hits,
                "tracking_confidence": self.tracking_confidence}


@dataclass(frozen=True)
class Provenance:
    source: str
    track_id: str
    aliases: tuple
    frame_index: int
    raw_label: str
    raw_confidence: float
    raw_bbox: tuple
    observation_digest: str
    calibration_ref: Optional[str]

    def as_dict(self) -> dict:
        return {"source": self.source, "track_id": self.track_id, "aliases": list(self.aliases),
                "frame_index": self.frame_index, "raw_label": self.raw_label,
                "raw_confidence": self.raw_confidence, "raw_bbox": list(self.raw_bbox),
                "observation_digest": self.observation_digest, "calibration_ref": self.calibration_ref}


@dataclass(frozen=True)
class Diagnostic:
    kind: str
    subject: str     # input index ("input[3]"), track id, or calibration ref
    detail: str

    def __post_init__(self) -> None:
        if self.kind not in DIAGNOSTIC_KINDS:
            raise ValidationError(f"diagnostic kind must be one of {DIAGNOSTIC_KINDS}")
        _text(self.subject, "diagnostic subject")
        _text(self.detail, "diagnostic detail")

    def as_dict(self) -> dict:
        return {"kind": self.kind, "subject": self.subject, "detail": self.detail}


@dataclass(frozen=True)
class CalibrationRef:
    ref: str
    digest: str
    source: str

    def as_dict(self) -> dict:
        return {"ref": self.ref, "digest": self.digest, "source": self.source}


@dataclass(frozen=True)
class SpatialObject:
    entity_id: str                      # stable identity across tracker adoption (see builder)
    object_id: str                      # TrackMemory record id for this frame (may change on adoption)
    tracking_id: Optional[str]          # ByteTrack-derived id; None for fallback (IoU-matched) records
    category: str
    detection_confidence: float         # raw detector score: NOT a calibrated probability
    lifecycle: str
    confirmed: bool                     # the track reached ACTIVE (TrackMemory's confirmation rule)
    identity_uncertain: bool
    box: ImageBox
    box_normalised: NormalisedBox
    direction: Optional[AngularPosition]
    direction_status: str
    angular_extent: Optional[AngularExtent]
    depth: Estimate
    dimensions: tuple
    orientation: Estimate
    motion_image: tuple
    freshness: Freshness
    provenance: Provenance
    flags: tuple = ()
    notes: tuple = ()
    segmentation_ref: Optional[str] = None

    def __post_init__(self) -> None:
        _text(self.entity_id, "entity_id")
        _text(self.object_id, "object_id")
        _text(self.category, "category")
        _confidence(self.detection_confidence, "detection_confidence")
        if self.lifecycle not in LIFECYCLES or self.lifecycle == "expired":
            raise ValidationError(f"lifecycle must be one of tentative/active/lost, got {self.lifecycle!r}")
        if self.confirmed != (self.lifecycle in ("active", "lost")):
            raise ValidationError("confirmed must be True exactly for active and lost tracks")
        if self.direction_status not in DIRECTION_STATUS:
            raise ValidationError(f"direction_status must be one of {DIRECTION_STATUS}")
        if (self.direction is None) != (self.direction_status != "available"):
            raise ValidationError("direction must be present exactly when direction_status is 'available'")
        if self.depth.quantity != "depth":
            raise ValidationError("depth estimate has the wrong quantity")
        if len(self.dimensions) != 2 or [d.quantity for d in self.dimensions] != ["width", "height"]:
            raise ValidationError("dimensions must be (width, height) estimates")
        bad = set(self.flags) - set(FLAGS)
        if bad:
            raise ValidationError(f"unknown flag(s) {sorted(bad)}")
        if list(self.flags) != sorted(set(self.flags)):
            raise ValidationError("flags must be sorted and unique")
        if (self.lifecycle == "tentative") != ("tentative" in self.flags):
            raise ValidationError("the 'tentative' flag must match the lifecycle")
        if (self.freshness.observation == "last_known") != ("last_known_position" in self.flags):
            raise ValidationError("the 'last_known_position' flag must match the observation")

    @property
    def observed_in_frame(self) -> bool:
        return self.freshness.observation == "observed_in_frame"

    def as_dict(self) -> dict:
        return {
            "entity_id": self.entity_id, "object_id": self.object_id, "tracking_id": self.tracking_id,
            "category": self.category, "detection_confidence": self.detection_confidence,
            "confidence_note": "raw detector score; not a calibrated probability",
            "lifecycle": self.lifecycle, "confirmed": self.confirmed,
            "identity_uncertain": self.identity_uncertain, "box": self.box.as_dict(),
            "box_normalised": self.box_normalised.as_dict(),
            "direction": self.direction.as_dict() if self.direction else None,
            "direction_status": self.direction_status,
            "angular_extent": self.angular_extent.as_dict() if self.angular_extent else None,
            "depth": self.depth.as_dict(), "position_3d": None,
            "position_3d_reason": "requires depth" if not self.depth.known else "not computed in ss.world/0.2",
            "dimensions": [d.as_dict() for d in self.dimensions], "orientation": self.orientation.as_dict(),
            "motion_image": dict(self.motion_image), "freshness": self.freshness.as_dict(),
            "provenance": self.provenance.as_dict(), "flags": list(self.flags), "notes": list(self.notes),
            "segmentation_ref": self.segmentation_ref,
        }


@dataclass(frozen=True)
class Health:
    validity: str            # current | degraded | stale | unavailable | invalid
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


class SnapshotView:
    """The ONLY current-scene accessor. Fail-closed: empty unless the snapshot is current at `now`."""

    __slots__ = ("_snapshot", "_now", "_validity", "_objects", "_unconfirmed", "_cache")

    def __init__(self, snapshot: "WorldSnapshot", now: float) -> None:
        self._snapshot = snapshot
        self._now = finite(now, "now")
        self._validity = snapshot.validity_at(self._now)
        if self._validity == "current":
            records = snapshot.historical_records()
            self._objects = tuple(o for o in records if o.observed_in_frame and o.confirmed)
            self._unconfirmed = tuple(o for o in records if o.observed_in_frame and not o.confirmed)
        else:
            self._objects = self._unconfirmed = ()
        self._cache: dict = {}

    def __setattr__(self, name, value):  # read-only after construction
        if hasattr(self, "_cache") and name != "_cache":
            raise AttributeError("SnapshotView is read-only")
        object.__setattr__(self, name, value)

    @property
    def evaluated_at(self) -> float:
        return self._now

    @property
    def validity(self) -> str:
        return self._validity

    @property
    def is_current(self) -> bool:
        return self._validity == "current"

    @property
    def reasons(self) -> tuple:
        reasons = self._snapshot.health.reasons
        if self._validity == "stale" and self._snapshot.health.validity == "current":
            reasons = reasons + (f"evaluated at {self._now}, after valid_until {self._snapshot.valid_until}",)
        if self._validity == "invalid" and self._snapshot.health.validity == "current":
            reasons = reasons + (f"evaluated at {self._now}, before the snapshot was made "
                                 f"({self._snapshot.snapshot_time}): clocks are inconsistent",)
        return reasons

    @property
    def objects(self) -> tuple:
        """Confirmed objects observed in the snapshot's frame; empty unless current."""
        return self._objects

    @property
    def unconfirmed(self) -> tuple:
        """Tentative (not yet confirmed) tracks observed in the frame; empty unless current."""
        return self._unconfirmed

    @property
    def diagnostics(self) -> tuple:
        return self._snapshot.diagnostics

    @property
    def snapshot_digest(self) -> str:
        return self._snapshot.digest

    def get(self, entity_id: str):
        for o in self._objects:
            if o.entity_id == entity_id:
                return o
        raise KeyError(f"{entity_id} is not a confirmed object in this view (validity: {self._validity})")

    def _pool(self, among: Optional[Iterable[str]], include_unconfirmed: bool) -> tuple:
        pool = self._objects + (self._unconfirmed if include_unconfirmed else ())
        if among is None:
            return pool
        wanted = set(among)
        missing = wanted - {o.entity_id for o in pool}
        if missing:
            raise KeyError(f"not in this view: {sorted(missing)}")
        return tuple(o for o in pool if o.entity_id in wanted)

    def relations(self, *, kinds: Optional[Iterable[str]] = None, among: Optional[Iterable[str]] = None,
                  include_unconfirmed: bool = False) -> tuple:
        """Image-frame relations computed on demand among view objects (cached per query)."""
        key = ("all", None if kinds is None else tuple(sorted(kinds)),
               None if among is None else tuple(sorted(among)), include_unconfirmed)
        if key not in self._cache:
            self._cache[key] = derive_relations(self._pool(among, include_unconfirmed),
                                                self._snapshot.relation_config, kinds)
        return self._cache[key]

    def relations_of(self, entity_id: str, *, kinds: Optional[Iterable[str]] = None,
                     include_unconfirmed: bool = False) -> tuple:
        """Pairwise relations involving one object: O(n)."""
        pool = self._pool(None, include_unconfirmed)
        target = next((o for o in pool if o.entity_id == entity_id), None)
        if target is None:
            raise KeyError(f"{entity_id} is not in this view")
        return relations_of(target, pool, self._snapshot.relation_config, kinds)

    def unassessed_relations(self) -> tuple:
        excluded = len(self._snapshot.historical_records()) - len(self._objects)
        return unassessed(self._objects, self._snapshot.relation_config, excluded)

    def as_dict(self) -> dict:
        return {"snapshot_digest": self._snapshot.digest, "evaluated_at": self._now, "validity": self._validity,
                "reasons": list(self.reasons), "objects": [o.as_dict() for o in self._objects],
                "unconfirmed": [o.as_dict() for o in self._unconfirmed],
                "diagnostics": [d.as_dict() for d in self.diagnostics]}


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
    valid_until: Optional[float]
    calibration: Optional[CalibrationRef]
    health: Health
    _records: tuple = field(default=(), repr=False)  # private: read via view(now) or historical_records()
    diagnostics: tuple = ()
    expired_ids: tuple = ()
    relation_config: RelationConfig = field(default_factory=RelationConfig)
    clock_tolerance_s: float = 0.005     # a consumer clock this far behind the snapshot is tolerated
    schema: str = SCHEMA

    def __post_init__(self) -> None:
        finite(self.snapshot_time, "snapshot_time")
        if self.health.validity == "current":
            if self.frame_time is None or self.valid_until is None:
                raise ValidationError("a current snapshot needs a frame time and an expiry")
        if self.calibration is not None and not isinstance(self.calibration, CalibrationRef):
            raise ValidationError("calibration must be a CalibrationRef")
        if any(not isinstance(d, Diagnostic) for d in self.diagnostics):
            raise ValidationError("diagnostics must be Diagnostic records")
        ids = [o.entity_id for o in self._records]
        if len(ids) != len(set(ids)):
            raise ValidationError("duplicate entity_id in snapshot")
        if ids != sorted(ids):
            raise ValidationError("records must be ordered by entity_id (determinism)")

    # ----------------------------------------------------------------- consumers
    def validity_at(self, now: float) -> str:
        now = finite(now, "now")
        if self.health.validity != "current":
            return self.health.validity
        if now < self.snapshot_time - self.clock_tolerance_s:
            return "invalid"
        if now > self.valid_until:
            return "stale"
        return "current"

    def view(self, now: float) -> SnapshotView:
        """The mandatory, time-aware access boundary for downstream consumers."""
        return SnapshotView(self, now)

    def historical_records(self) -> tuple:
        """Raw records for logging, replay and audit. NOT for rendering: they carry no validity;
        use view(now) for anything that describes the present."""
        return self._records

    # ---------------------------------------------------------------- serialise
    def content_dict(self) -> dict:
        return {
            "schema": self.schema, "session_id": self.session_id, "builder_version": self.builder_version,
            "config_digest": self.config_digest, "snapshot_time": self.snapshot_time,
            "frame_time": self.frame_time, "frame_index": self.frame_index,
            "frame_size": self.frame_size.as_dict() if self.frame_size else None,
            "validity_at_build": self.health.validity, "valid_until": self.valid_until,
            "calibration": self.calibration.as_dict() if self.calibration else None,
            "health": self.health.as_dict(), "records": [o.as_dict() for o in self._records],
            "diagnostics": [d.as_dict() for d in self.diagnostics], "expired_ids": list(self.expired_ids),
        }

    @cached_property
    def _content_json(self) -> str:
        return canonical_json(self.content_dict())

    @cached_property
    def digest(self) -> str:
        """sha256 of the content (excludes the builder's sequence counter and any evaluation time)."""
        return hashlib.sha256(self._content_json.encode()).hexdigest()

    def as_dict(self, now: Optional[float] = None) -> dict:
        """Serialise. Validity is explicit: `validity_at_build` and `valid_until` are always present, and
        when `now` is given, `evaluation` states the validity at that time. Records are historical."""
        out = {"snapshot_id": f"snap-{self.digest[:20]}", "sequence": self.sequence, **json.loads(self._content_json)}
        if now is None:
            out["evaluation"] = {"evaluated_at": None, "validity": None,
                                 "note": "records are historical; evaluate validity with view(now) or validity_at(now)"}
        else:
            out["evaluation"] = {"evaluated_at": now, "validity": self.validity_at(now)}
        return out


def canonical_json(value: object) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


# --------------------------------------------------------------------- dict validation
_SNAPSHOT_KEYS = {"snapshot_id", "sequence", "schema", "session_id", "builder_version", "config_digest",
                  "snapshot_time", "frame_time", "frame_index", "frame_size", "validity_at_build", "valid_until",
                  "calibration", "health", "records", "diagnostics", "expired_ids", "evaluation"}
_OBJECT_KEYS = {"entity_id", "object_id", "tracking_id", "category", "detection_confidence", "confidence_note",
                "lifecycle", "confirmed", "identity_uncertain", "box", "box_normalised", "direction",
                "direction_status", "angular_extent", "depth", "position_3d", "position_3d_reason", "dimensions",
                "orientation", "motion_image", "freshness", "provenance", "flags", "notes", "segmentation_ref"}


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
    if data["validity_at_build"] != health["validity"]:
        raise ValidationError("validity_at_build disagrees with health.validity")
    if health["validity"] == "current":
        _number(data["frame_time"], "frame_time")
        _number(data["valid_until"], "valid_until")
        if data["valid_until"] < data["frame_time"]:
            raise ValidationError("valid_until precedes frame_time")
    elif data["valid_until"] is not None:
        raise ValidationError("only a current snapshot has a valid_until")
    size = data["frame_size"]
    for k, obj in enumerate(data["records"]):
        where = f"records[{k}]"
        if not isinstance(obj, dict):
            raise ValidationError(f"{where} must be an object")
        missing, extra = _OBJECT_KEYS - set(obj), set(obj) - _OBJECT_KEYS
        if missing or extra:
            raise ValidationError(f"{where} fields: missing {sorted(missing)}, unexpected {sorted(extra)}")
        conf = _number(obj["detection_confidence"], f"{where}.detection_confidence")
        if not 0.0 <= conf <= 1.0:
            raise ValidationError(f"{where}.detection_confidence must lie in [0, 1], got {conf}")
        if obj["lifecycle"] not in ("tentative", "active", "lost"):
            raise ValidationError(f"{where}.lifecycle invalid")
        if obj["confirmed"] != (obj["lifecycle"] in ("active", "lost")):
            raise ValidationError(f"{where}.confirmed disagrees with lifecycle")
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
        for c in ("observed_at", "frame_time", "snapshot_time", "age_at_build_s"):
            _number(fresh.get(c), f"{where}.freshness.{c}")
        if fresh["age_at_build_s"] < 0:
            raise ValidationError(f"{where}.freshness.age_at_build_s is negative")
        if fresh.get("observation") not in OBSERVATION:
            raise ValidationError(f"{where}.freshness.observation invalid")
        if "status" in fresh or "current" in json.dumps(fresh):
            raise ValidationError(f"{where}.freshness must not claim currency")
        if set(obj["flags"]) - set(FLAGS):
            raise ValidationError(f"{where}.flags contains unknown flags")
    for k, d in enumerate(data["diagnostics"]):
        if not isinstance(d, dict) or d.get("kind") not in DIAGNOSTIC_KINDS:
            raise ValidationError(f"diagnostics[{k}] is malformed")
