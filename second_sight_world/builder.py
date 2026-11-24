"""Build WorldSnapshots from second_sight_core's TrackMemory and UpdateResult (SS-SPATIAL-002).

The builder reads TrackMemory; it never writes to it. A snapshot is a pure function
of (memory state, update, builder time, frame size, camera status, calibration,
config, input diagnostics) plus the builder's own history: the last accepted frame
(ordering) and the entity-id map (identity continuity). Identical input sequences
give identical snapshots.

Time base: `now` must be on the same clock as the frame timestamps that TrackMemory
received (time.monotonic() for CameraSource; the replay clock for files).

Failure policy (fail-closed):
- rejected, duplicate, out-of-order or clock-inconsistent updates give an INVALID
  snapshot with no records; the previous snapshot is never re-served;
- an object that cannot be converted (for example a box with no overlap with the
  frame) is excluded AND the snapshot becomes DEGRADED, with a structured
  diagnostic; a consumer view of a degraded snapshot is empty.

Identity: `entity_id` follows TrackMemory's own record continuity. When TrackMemory
adopts a fallback record under a tracker id (UpdateResult.renamed), the entity id is
carried over. No other association is made: ambiguous adoptions, which TrackMemory
refuses to merge, stay separate entities.
"""

from __future__ import annotations

import hashlib
import math
from dataclasses import asdict, dataclass, field
from typing import Optional

from second_sight_core import TrackMemory, TrackState, UpdateResult
from second_sight_core.motion import CameraStatus

from .calibration import CameraCalibration
from .coords import FrameSize, ImageBox
from .errors import CalibrationError, ValidationError
from .relations import RelationConfig
from .schema import (CalibrationRef, Diagnostic, Estimate, Freshness, Health, Provenance, SpatialObject,
                     WorldSnapshot, canonical_json)

BUILDER_VERSION = "ss-spatial-002/0.2"
SOURCE = "second_sight_core.TrackMemory"
CAMERA_STATES = ("ok", "disconnected", "unknown")
NO_DEPTH = "no depth source: monocular RGB only; a camera angle is a direction, not a distance"


@dataclass(frozen=True)
class WorldConfig:
    max_frame_age_s: float = 0.25        # frame older than this at build time -> snapshot stale
    validity_window_s: float = 0.25      # consumers treat the snapshot as stale after frame_time + this
    clock_tolerance_s: float = 0.005     # builder time may lag frame time by at most this
    include_tentative: bool = True       # keep tentative tracks as records (always separated in views)
    centre_bound_px: Optional[float] = None  # bound on a box centre's position; None = unknown
    relations: RelationConfig = field(default_factory=RelationConfig)

    def __post_init__(self) -> None:
        for name in ("max_frame_age_s", "validity_window_s", "clock_tolerance_s"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
                raise ValidationError(f"{name} must be a finite number >= 0")
        if self.max_frame_age_s == 0 or self.validity_window_s == 0:
            raise ValidationError("freshness thresholds must be positive")
        if self.centre_bound_px is not None and (not math.isfinite(self.centre_bound_px) or self.centre_bound_px < 0):
            raise ValidationError("centre_bound_px must be None or a finite number >= 0")

    @property
    def digest(self) -> str:
        return hashlib.sha256(canonical_json(asdict(self)).encode()).hexdigest()


def observation_digest(track_id: str, observation) -> str:
    body = {"track_id": track_id, "frame_index": observation.frame_index, "timestamp": observation.timestamp,
            "label": observation.label, "confidence": observation.confidence, "bbox": list(observation.bbox)}
    return hashlib.sha256(canonical_json(body).encode()).hexdigest()


class WorldModelBuilder:
    def __init__(self, *, calibration: Optional[CameraCalibration] = None, config: Optional[WorldConfig] = None,
                 session_id: str = "session") -> None:
        self.config = config or WorldConfig()
        self.session_id = session_id
        self.sequence = 0
        self.last_frame_index: Optional[int] = None
        self.last_frame_time: Optional[float] = None
        self.latest: Optional[WorldSnapshot] = None
        self._entities: dict = {}           # track_id -> entity_id
        self._calibration: Optional[CameraCalibration] = None
        self._calibration_digest: Optional[str] = None
        self._calibration_identities: dict = {}   # ref -> digest
        self._pending: list = []            # diagnostics to attach to the next snapshot
        if calibration is not None:
            self._install(calibration, initial=True)

    # -------------------------------------------------------------- calibration
    @property
    def calibration(self) -> Optional[CameraCalibration]:
        return self._calibration

    @calibration.setter
    def calibration(self, value) -> None:
        raise AttributeError("calibration is read-only; use set_calibration(calibration, reason=...)")

    def _install(self, calibration, *, initial: bool = False, reason: str = "") -> None:
        if not isinstance(calibration, CameraCalibration):
            raise CalibrationError("calibration must be a CameraCalibration (or None for no calibration)")
        known = self._calibration_identities.get(calibration.ref)
        if known is not None and known != calibration.digest:
            raise CalibrationError(f"calibration identity collision: {calibration.ref} was already used with "
                                   "different parameters; give the new calibration a new version")
        self._calibration_identities[calibration.ref] = calibration.digest
        previous = self._calibration.ref if self._calibration is not None else "none"
        self._calibration, self._calibration_digest = calibration, calibration.digest
        if not initial:
            self._pending.append(Diagnostic("calibration_changed", calibration.ref,
                                            f"calibration changed from {previous} to {calibration.ref}: {reason}"))

    def set_calibration(self, calibration: Optional[CameraCalibration], *, reason: str) -> None:
        """Explicitly change (or remove) the calibration. The change is recorded in the next snapshot."""
        if not isinstance(reason, str) or not reason.strip():
            raise CalibrationError("a calibration change must state its reason")
        if calibration is None:
            previous = self._calibration.ref if self._calibration is not None else "none"
            self._calibration = self._calibration_digest = None
            self._pending.append(Diagnostic("calibration_changed", previous, f"calibration removed: {reason}"))
            return
        self._install(calibration, reason=reason)

    def _calibration_state(self, size: FrameSize) -> tuple:
        cal = self._calibration
        if cal is None:
            return "none", Diagnostic("calibration_none", "calibration", "no calibration: directions unavailable")
        if not isinstance(cal, CameraCalibration) or cal.digest != self._calibration_digest:
            return "invalid", Diagnostic("calibration_invalid", "calibration",
                                         "calibration object was altered outside set_calibration; directions withheld")
        try:
            cal.check_matches(size)
        except CalibrationError as error:
            return "mismatch", Diagnostic("calibration_mismatch", cal.ref, str(error))
        return "valid", None

    # ------------------------------------------------------------------ helpers
    def _snapshot(self, *, now: float, health: Health, update: Optional[UpdateResult] = None,
                  size: Optional[FrameSize] = None, records: tuple = (), diagnostics: tuple = (),
                  expired: tuple = ()) -> WorldSnapshot:
        self.sequence += 1
        frame_time = update.timestamp if update is not None and _is_finite(update.timestamp) else None
        cal = self._calibration if isinstance(self._calibration, CameraCalibration) else None
        snap = WorldSnapshot(
            sequence=self.sequence, session_id=self.session_id, builder_version=BUILDER_VERSION,
            config_digest=self.config.digest, snapshot_time=now, frame_time=frame_time,
            frame_index=update.frame_index if update is not None else None, frame_size=size,
            valid_until=(frame_time + self.config.validity_window_s
                         if health.validity == "current" and frame_time is not None else None),
            calibration=CalibrationRef(cal.ref, cal.digest, cal.source) if cal else None,
            health=health, _records=records, diagnostics=tuple(self._pending) + tuple(diagnostics),
            expired_ids=expired, relation_config=self.config.relations,
            clock_tolerance_s=self.config.clock_tolerance_s)
        self._pending = []
        self.latest = snap
        return snap

    def _refuse(self, now: float, reason: str, *, validity: str = "invalid", camera: str = "unknown",
                update: Optional[UpdateResult] = None, input_state: str = "rejected",
                diagnostics: tuple = ()) -> WorldSnapshot:
        safe_now = now if _is_finite(now) else 0.0
        reasons = (reason,) if _is_finite(now) else (reason, "builder time missing or non-finite; recorded as 0.0")
        state = "none" if self._calibration is None else "valid"
        return self._snapshot(now=safe_now, update=update, health=Health(validity, camera, state, input_state, reasons),
                              diagnostics=diagnostics)

    # -------------------------------------------------------------------- public
    def unavailable(self, now: float, reason: str, *, camera: str = "disconnected") -> WorldSnapshot:
        return self._refuse(now, reason, validity="unavailable", camera=camera, input_state="none")

    def build(self, memory: TrackMemory, update: Optional[UpdateResult], *, now: float, frame_size,
              camera: str = "ok", diagnostics: tuple = ()) -> WorldSnapshot:
        if camera not in CAMERA_STATES:
            raise ValidationError(f"camera must be one of {CAMERA_STATES}")
        diagnostics = tuple(diagnostics)
        if not _is_finite(now):
            return self._refuse(now, "missing or non-finite builder time", camera=camera, diagnostics=diagnostics)
        if camera == "disconnected":
            return self._refuse(now, "camera disconnected", validity="unavailable", camera="disconnected",
                                input_state="none", diagnostics=diagnostics)
        if update is None:
            return self._refuse(now, "no perception update supplied", camera=camera, diagnostics=diagnostics)
        if not _is_finite(update.timestamp):
            return self._refuse(now, "perception update has a missing or non-finite timestamp", camera=camera,
                                diagnostics=diagnostics)
        if update.rejected:
            return self._refuse(now, f"TrackMemory rejected the frame: {update.rejection_reason}", camera=camera,
                                update=update, diagnostics=diagnostics)
        if self.last_frame_index is not None and update.frame_index <= self.last_frame_index:
            return self._refuse(now, f"duplicate or out-of-order update: frame {update.frame_index} "
                                     f"<= last built frame {self.last_frame_index}", camera=camera, update=update,
                                diagnostics=diagnostics)
        if self.last_frame_time is not None and update.timestamp < self.last_frame_time:
            return self._refuse(now, f"out-of-order update: frame time {update.timestamp} precedes "
                                     f"{self.last_frame_time}", camera=camera, update=update, diagnostics=diagnostics)
        if now + self.config.clock_tolerance_s < update.timestamp:
            return self._refuse(now, f"clock inconsistency: builder time {now} precedes frame time "
                                     f"{update.timestamp}", camera=camera, update=update, diagnostics=diagnostics)
        if memory.frame_index != update.frame_index:
            return self._refuse(now, f"memory is at frame {memory.frame_index}, update is for frame "
                                     f"{update.frame_index}; they do not describe the same moment",
                                camera=camera, update=update, diagnostics=diagnostics)
        try:
            size = frame_size if isinstance(frame_size, FrameSize) else FrameSize(*frame_size)
        except (TypeError, ValidationError) as error:
            return self._refuse(now, f"invalid frame size: {error}", camera=camera, update=update,
                                diagnostics=diagnostics)

        self.last_frame_index, self.last_frame_time = update.frame_index, update.timestamp
        reasons, extra = [], list(diagnostics)
        validity = "current"
        frame_age = now - update.timestamp
        if frame_age > self.config.max_frame_age_s:
            validity = "stale"
            reasons.append(f"frame is {frame_age:.3f} s old (limit {self.config.max_frame_age_s} s)")
        if camera == "unknown":
            validity = "stale" if validity == "current" else validity
            reasons.append("camera status unknown")
        calibration_state, cal_diag = self._calibration_state(size)
        if cal_diag is not None:
            extra.append(cal_diag)
            reasons.append(cal_diag.detail)

        self._update_entities(memory, update, extra)
        records, expired = [], []
        excluded = 0
        for track_id in sorted(memory.records, key=lambda t: self._entities[t]):
            record = memory.records[track_id]
            if record.state is TrackState.EXPIRED:
                expired.append(track_id)
                continue
            if record.state is TrackState.TENTATIVE and not self.config.include_tentative:
                continue
            try:
                records.append(self._object(record, update, now, size, calibration_state))
            except (ValidationError, CalibrationError) as error:
                excluded += 1
                extra.append(Diagnostic("object_excluded", track_id, f"excluded: {error}"))
        if excluded and validity == "current":
            validity = "degraded"
        if excluded:
            reasons.append(f"{excluded} tracked object(s) could not be represented; see diagnostics")
        return self._snapshot(now=now, update=update, size=size,
                              health=Health(validity, camera, calibration_state, "accepted", tuple(reasons)),
                              records=tuple(records), diagnostics=tuple(extra), expired=tuple(expired))

    def _update_entities(self, memory: TrackMemory, update: UpdateResult, extra: list) -> None:
        for old, new in sorted(update.renamed.items()):
            entity = self._entities.pop(old, old)
            self._entities[new] = entity
            extra.append(Diagnostic("identity_renamed", new, f"TrackMemory adopted {old} as {new}; "
                                                             f"entity {entity} continues"))
        for note in update.identity_notes:
            extra.append(Diagnostic("identity_note", note.track_id,
                                    f"{note.kind}: {note.detail}" + (f" (related {list(note.related_ids)})"
                                                                     if note.related_ids else "")))
        for track_id in memory.records:
            self._entities.setdefault(track_id, track_id)
        for track_id in [t for t in self._entities if t not in memory.records]:
            del self._entities[track_id]

    def _object(self, record, update: UpdateResult, now: float, size: FrameSize, calibration_state: str) -> SpatialObject:
        last = record.last_observation
        box = ImageBox.from_detector(last.bbox, size)
        observed = record.observed_in_frame(update.frame_index)
        entity = self._entities[record.track_id]
        flags, notes = {"motion_image_plane_only"}, []
        direction = extent = None
        direction_status = {"none": "no_calibration", "mismatch": "calibration_mismatch",
                            "invalid": "calibration_invalid"}.get(calibration_state, "available")
        if direction_status == "available":
            cal = self._calibration
            cx, cy = box.centre
            direction = cal.pixel_to_angle(cx, cy, size, self.config.centre_bound_px)
            extent = cal.box_extent(box)
            if not direction.uncertainty_known:
                flags.add("direction_uncertainty_unknown")
            if cal.source == "synthetic":
                flags.add("synthetic_calibration")
        if not observed:
            flags.add("last_known_position")
            notes.append(f"not observed in frame {update.frame_index}: position is from frame {last.frame_index}")
        if record.identity_uncertain:
            flags.add("identity_uncertain")
        if record.is_fallback:
            flags.add("no_tracker_identity")
        if entity != record.track_id:
            flags.add("identity_adopted")
        if record.state is TrackState.TENTATIVE:
            flags.add("tentative")
        if box.clipped:
            flags.add("box_clipped")
            notes.append(f"detector box extended {box.overshoot_px:.3g} px past the frame; clipped for geometry")
        if update.camera_status is CameraStatus.SUSPECTED:
            flags.add("camera_motion_suspected")
        return SpatialObject(
            entity_id=entity, object_id=record.track_id,
            tracking_id=None if record.is_fallback else record.track_id, category=record.label,
            detection_confidence=last.confidence, lifecycle=record.state.value,
            confirmed=record.state in (TrackState.ACTIVE, TrackState.LOST),
            identity_uncertain=record.identity_uncertain, box=box, box_normalised=box.normalised(),
            direction=direction, direction_status=direction_status, angular_extent=extent,
            depth=_UNKNOWN_DEPTH, dimensions=_UNKNOWN_DIMENSIONS, orientation=_UNKNOWN_ORIENTATION,
            motion_image=tuple(sorted(record.motion.as_dict().items())),
            freshness=Freshness(observed_at=last.timestamp, first_seen=record.first_seen,
                                frame_time=update.timestamp, snapshot_time=now, age_at_build_s=now - last.timestamp,
                                observation="observed_in_frame" if observed else "last_known", hits=record.hits,
                                tracking_confidence=record.tracking_confidence),
            provenance=Provenance(source=SOURCE, track_id=record.track_id, aliases=tuple(record.aliases),
                                  frame_index=last.frame_index, raw_label=last.label, raw_confidence=last.confidence,
                                  raw_bbox=tuple(last.bbox), observation_digest=observation_digest(record.track_id, last),
                                  calibration_ref=self._calibration.ref if direction is not None else None),
            flags=tuple(sorted(flags)), notes=tuple(notes))


_UNKNOWN_DEPTH = Estimate.unknown("depth", NO_DEPTH)
_UNKNOWN_DIMENSIONS = (Estimate.unknown("width", "physical size needs depth"),
                       Estimate.unknown("height", "physical size needs depth"))
_UNKNOWN_ORIENTATION = Estimate.unknown("yaw", "orientation is not estimated")


def _is_finite(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)
