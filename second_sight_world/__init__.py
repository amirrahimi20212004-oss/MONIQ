"""Second Sight environmental spatial world model: SS-SPATIAL-001, remediated by SS-SPATIAL-002.

Research code; not wired into the runtime. Pure Python (standard library +
second_sight_core): no camera, model, audio or hardware imports.

Consumers read the present ONLY through `snapshot.view(now)`, which is empty unless
the snapshot is valid at `now` and keeps unconfirmed tracks apart. Distance,
physical size, 3-D position and world motion stay explicitly unknown. Nothing here
is a navigation or collision-safety signal.
"""

from .builder import BUILDER_VERSION, WorldConfig, WorldModelBuilder
from .calibration import ANGLE_CONVENTION, CalibrationUncertainty, CameraCalibration, StreamTransform
from .coords import AngularExtent, AngularPosition, Frame, FrameSize, ImageBox, Interval, NormalisedBox
from .errors import (CalibrationError, CoordinateFrameError, DistortionDomainError, OrderingError, ValidationError,
                     WorldModelError)
from .ingest import inspect_detections, validate_detections
from .integration import SpatialPerception
from .relations import Relation, RelationConfig, derive_relations, relations_of
from .schema import (SCHEMA, CalibrationRef, Diagnostic, Estimate, Freshness, Health, Provenance, SnapshotView,
                     SpatialObject, WorldSnapshot, validate_snapshot_dict)

__all__ = [
    "ANGLE_CONVENTION", "BUILDER_VERSION", "SCHEMA", "AngularExtent", "AngularPosition", "CalibrationError",
    "CalibrationRef", "CalibrationUncertainty", "CameraCalibration", "CoordinateFrameError", "Diagnostic",
    "DistortionDomainError", "Estimate", "Frame", "FrameSize", "Freshness", "Health", "ImageBox", "Interval",
    "NormalisedBox", "OrderingError", "Provenance", "Relation", "RelationConfig", "SnapshotView", "SpatialObject",
    "SpatialPerception", "StreamTransform", "ValidationError", "WorldConfig", "WorldModelBuilder", "WorldModelError",
    "WorldSnapshot", "derive_relations", "inspect_detections", "relations_of", "validate_detections",
    "validate_snapshot_dict",
]
