"""Build WorldSnapshots from second_sight_core's TrackMemory and UpdateResult.

The builder reads TrackMemory; it never writes to it. Every snapshot is a
pure function of (memory state, update, builder time, frame size, camera
status, calibration, config, rejected inputs) plus the builder's ordering
state (last accepted frame), so identical inputs give identical snapshots.

Time base: `now` must be on the same clock as the frame timestamps that
TrackMemory received (time.monotonic() for CameraSource; the replay clock for
VideoSource and ImageSource). Ages are differences on that one clock.

Failure policy: a rejected, duplicate, out-of-order or clock-inconsistent
update produces an INVALID snapshot with no objects. The previous snapshot
is never re-served as if it were new.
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
from .relations import RelationConfig, derive_relations
from .schema import (Estimate, Freshness, Health, Provenance, SpatialObject, WorldSnapshot, canonical_json)

BUILDER_VERSION = "ss-spatial-001/0.1"
SOURCE = "second_sight_core.TrackMemory"
CAMERA_STATES = ("ok", "disconnected", "unknown")
NO_DEPTH = "no depth source: monocular RGB only; a camera angle is a direction, not a distance"


@dataclass(frozen=True)
class WorldConfig:
    # A frame older than this (builder time - frame time) makes the snapshot stale.
    max_frame_age_s: float = 0.25
    # Consumers must treat a snapshot as stale after frame_time + this.
    validity_window_s: float = 0.25
    # Builder time may lag frame time by at most this before clocks are declared inconsistent.
    clock_tolerance_s: float = 0.005
    include_tentative: bool = True
    # Half-width bound (px) on a box centre's position. None = unknown, so angle uncertainty is unknown.
    centre_bound_px: Optional[float] = None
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
        if calibration is not None and not isinstance(calibration, CameraCalibration):
            raise CalibrationError("calibration must be a CameraCalibration (or None for no calibration)")
        self.calibration = calibration
        self.config = config or WorldConfig()
        self.session_id = session_id
        self.sequence = 0
        self.last_frame_index: Optional[int] = None
        self.last_frame_time: Optional[float] = None
        self.latest: Optional[WorldSnapshot] = None

    # ------------------------------------------------------------------ helpers
    def _snapshot(self, *, now: float, health: Health, update: Optional[UpdateResult] = None,
                  size: Optional[FrameSize] = None, **parts) -> WorldSnapshot:
        self.sequence += 1
        frame_time = update.timestamp if update is not None and _is_finite(update.timestamp) else None
        snap = WorldSnapshot(
            sequence=self.sequence, session_id=self.session_id, builder_version=BUILDER_VERSION,
            config_digest=self.config.digest, snapshot_time=now, frame_time=frame_time,
            frame_index=update.frame_index if update is not None else None, frame_size=size,
            valid_until=(frame_time + self.config.validity_window_s
                         if health.validity == "current" and frame_time is not None else None),
            calibration=({"ref": self.calibration.ref, "digest": self.calibration.digest,
                          "source": self.calibration.source} if self.calibration else None),
            health=health, **parts)
        self.latest = snap
        return snap

    def _refuse(self, now: float, reason: str, *, validity: str = "invalid", camera: str = "unknown",
                update: Optional[UpdateResult] = None, input_state: str = "rejected",
                rejected_inputs: tuple = ()) -> WorldSnapshot:
        safe_now = now if _is_finite(now) else 0.0
        reasons = (reason,) if _is_finite(now) else (reason, "builder time missing or non-finite; recorded as 0.0")
        return self._snapshot(now=safe_now, update=update,
                              health=Health(validity, camera, self._calibration_state(None), input_state, reasons),
                              rejected_inputs=tuple(rejected_inputs))

    def _calibration_state(self, size: Optional[FrameSize]) -> str:
        if self.calibration is None:
            return "none"
        if size is None:
            return "valid"
        try:
            self.calibration.check_matches(size)
        except CalibrationError:
            return "mismatch"
        return "valid"

    # -------------------------------------------------------------------- public
    def unavailable(self, now: float, reason: str, *, camera: str = "disconnected") -> WorldSnapshot:
        """The world model has no current information (camera lost, model failure, shutdown)."""
        return self._refuse(now, reason, validity="unavailable", camera=camera, input_state="none")

    def build(self, memory: TrackMemory, update: Optional[UpdateResult], *, now: float, frame_size,
              camera: str = "ok", rejected_inputs: tuple = ()) -> WorldSnapshot:
        if camera not in CAMERA_STATES:
            raise ValidationError(f"camera must be one of {CAMERA_STATES}")
        if not _is_finite(now):
            return self._refuse(now, "missing or non-finite builder time", camera=camera)
        if camera == "disconnected":
            return self.unavailable(now, "camera disconnected")
        if update is None:
            return self._refuse(now, "no perception update supplied", camera=camera)
        if not _is_finite(update.timestamp):
            return self._refuse(now, "perception update has a missing or non-finite timestamp", camera=camera)
        if update.rejected:
            return self._refuse(now, f"TrackMemory rejected the frame: {update.rejection_reason}",
                                camera=camera, update=update, rejected_inputs=rejected_inputs)
        if self.last_frame_index is not None and update.frame_index <= self.last_frame_index:
            return self._refuse(now, f"duplicate or out-of-order update: frame {update.frame_index} "
                                     f"<= last built frame {self.last_frame_index}", camera=camera, update=update)
        if self.last_frame_time is not None and update.timestamp < self.last_frame_time:
            return self._refuse(now, f"out-of-order update: frame time {update.timestamp} precedes "
                                     f"{self.last_frame_time}", camera=camera, update=update)
        if now + self.config.clock_tolerance_s < update.timestamp:
            return self._refuse(now, f"clock inconsistency: builder time {now} precedes frame time "
                                     f"{update.timestamp}", camera=camera, update=update)
        if memory.frame_index != update.frame_index:
            return self._refuse(now, f"memory is at frame {memory.frame_index}, update is for frame "
                                     f"{update.frame_index}; they do not describe the same moment",
                                camera=camera, update=update)
        try:
            size = frame_size if isinstance(frame_size, FrameSize) else FrameSize(*frame_size)
        except (TypeError, ValidationError) as error:
            return self._refuse(now, f"invalid frame size: {error}", camera=camera, update=update)

        self.last_frame_index, self.last_frame_time = update.frame_index, update.timestamp
        reasons = []
        frame_age = now - update.timestamp
        validity = "current"
        if frame_age > self.config.max_frame_age_s:
            validity = "stale"
            reasons.append(f"frame is {frame_age:.3f} s old (limit {self.config.max_frame_age_s} s)")
        if camera == "unknown":
            validity = "stale" if validity == "current" else validity
            reasons.append("camera status unknown")
        calibration_state = self._calibration_state(size)
        if calibration_state == "mismatch":
            reasons.append(f"calibration {self.calibration.ref} does not match the {size.width}x{size.height} "
                           "frame; directions withheld")
        elif calibration_state == "none":
            reasons.append("no calibration: directions unavailable, image coordinates only")

        objects, excluded, expired = [], list(rejected_inputs), []
        for track_id in sorted(memory.records):
            record = memory.records[track_id]
            if record.state is TrackState.EXPIRED:
                expired.append(track_id)
                continue
            if record.state is TrackState.TENTATIVE and not self.config.include_tentative:
                continue
            try:
                objects.append(self._object(record, update, now, size, validity, calibration_state))
            except ValidationError as error:
                excluded.append((-1, f"track {track_id} excluded: {error}"))
        relations, unassessed = derive_relations(tuple(objects), self.config.relations)
        changes = [("renamed", old, (new,), "tracker id adopted a fallback record")
                   for old, new in sorted(update.renamed.items())]
        changes += [(n.kind, n.track_id, tuple(n.related_ids), n.detail) for n in update.identity_notes]
        return self._snapshot(
            now=now, update=update, size=size,
            health=Health(validity, camera, calibration_state, "accepted", tuple(reasons)),
            objects=tuple(objects), relations=relations, unassessed_relations=unassessed,
            rejected_inputs=tuple(excluded), identity_changes=tuple(changes), expired_ids=tuple(expired))

    def _object(self, record, update: UpdateResult, now: float, size: FrameSize, validity: str,
                calibration_state: str) -> SpatialObject:
        last = record.last_observation
        box = ImageBox.from_detector(last.bbox, size)
        observed_now = record.observed_in_frame(update.frame_index)
        status = "current" if observed_now and validity == "current" else "stale"
        notes = []
        direction = extent = None
        direction_status = {"none": "no_calibration", "mismatch": "calibration_mismatch"}.get(calibration_state,
                                                                                               "available")
        if direction_status == "available":
            cx, cy = box.centre
            direction = self.calibration.pixel_to_angle(cx, cy, size, self.config.centre_bound_px)
            extent = self.calibration.box_extent(box)
            if not direction.uncertainty_known:
                notes.append("direction uncertainty unknown (no calibration or centre-position bound)")
        if not observed_now:
            notes.append(f"not observed in frame {update.frame_index}: position is the last observation "
                         f"(frame {last.frame_index}), not a current measurement")
        if record.identity_uncertain:
            notes.append("tracker identity may refer to a different physical object")
        if record.is_fallback:
            notes.append("no tracker identity: IoU-matched fallback record")
        if record.state is TrackState.TENTATIVE:
            notes.append("tentative: not yet confirmed")
        if box.clipped:
            notes.append("box marginally outside the frame; clipped for geometry (raw box kept in provenance)")
        if update.camera_status is CameraStatus.SUSPECTED:
            notes.append("camera motion suspected: image motion may be the wearer's")
        notes.append("motion is image-plane only (fractions of frame per second), not world motion")
        return SpatialObject(
            object_id=record.track_id, tracking_id=None if record.is_fallback else record.track_id,
            category=record.label, detection_confidence=last.confidence, lifecycle=record.state.value,
            observed_now=observed_now, identity_uncertain=record.identity_uncertain, box=box,
            box_normalised=box.normalised(), direction=direction, direction_status=direction_status,
            angular_extent=extent, depth=Estimate.unknown("depth", NO_DEPTH),
            dimensions=(Estimate.unknown("width", "physical size needs depth"),
                        Estimate.unknown("height", "physical size needs depth")),
            orientation=Estimate.unknown("yaw", "orientation is not estimated"),
            motion_image=tuple(sorted(record.motion.as_dict().items())),
            freshness=Freshness(observed_at=last.timestamp, first_seen=record.first_seen,
                                frame_time=update.timestamp, snapshot_time=now, age_s=now - last.timestamp,
                                status=status, hits=record.hits, tracking_confidence=record.tracking_confidence),
            provenance=Provenance(source=SOURCE, track_id=record.track_id, aliases=tuple(record.aliases),
                                  frame_index=last.frame_index, raw_label=last.label, raw_confidence=last.confidence,
                                  raw_bbox=tuple(last.bbox), observation_digest=observation_digest(record.track_id, last),
                                  calibration_ref=self.calibration.ref if direction is not None else None),
            uncertainty_notes=tuple(notes))


def _is_finite(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)
