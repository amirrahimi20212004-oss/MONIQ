"""SS-SPATIAL-001: Second Sight environmental spatial world model (research; not wired into the runtime).

Pure Python (standard library + second_sight_core). No camera, model, audio
or hardware imports, so every behaviour is testable with synthetic inputs.

What it represents: detected objects in image, normalised and camera-relative
angular coordinates, with provenance, freshness and uncertainty. What it does
NOT represent: distance, physical size, 3-D position or world motion. Those
stay explicitly unknown until a validated depth source exists. Nothing here
is a navigation or collision-safety signal.
"""

from .builder import BUILDER_VERSION, WorldConfig, WorldModelBuilder
from .calibration import CalibrationUncertainty, CameraCalibration
from .coords import AngularExtent, AngularPosition, Frame, FrameSize, ImageBox, Interval, NormalisedBox
from .errors import CalibrationError, CoordinateFrameError, OrderingError, ValidationError, WorldModelError
from .ingest import validate_detections
from .integration import SpatialPerception
from .relations import RelationConfig, derive_relations
from .schema import SCHEMA, Estimate, Freshness, Health, Provenance, Relation, SpatialObject, WorldSnapshot, validate_snapshot_dict

__all__ = [
    "BUILDER_VERSION", "SCHEMA", "AngularExtent", "AngularPosition", "CalibrationError", "CalibrationUncertainty",
    "CameraCalibration", "CoordinateFrameError", "Estimate", "Frame", "FrameSize", "Freshness", "Health",
    "ImageBox", "Interval", "NormalisedBox", "OrderingError", "Provenance", "Relation", "RelationConfig",
    "SpatialObject", "SpatialPerception", "ValidationError", "WorldConfig", "WorldModelBuilder",
    "WorldModelError", "WorldSnapshot", "derive_relations", "validate_detections", "validate_snapshot_dict",
]
