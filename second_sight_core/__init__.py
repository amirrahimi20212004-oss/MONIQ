"""Second Sight V0.3 temporal-intelligence core.

Pure Python: no OpenCV, YOLO, or audio imports, so every behaviour here can
be tested with synthetic observations and a fake clock.

All positions and motions are in *image* coordinates. Nothing in this package
estimates distance, world-relative velocity, collision risk, or safe paths.
"""

from .config import TemporalConfig
from .events import Event, EventDetector, EventType
from .memory import TrackMemory, UpdateResult
from .motion import CameraStatus, MotionCertainty, MotionEstimate, MotionLabel
from .records import Observation, RawDetection, TrackRecord, TrackState, region_for
from .speech import SpeechPolicy, SpeechRequest

__all__ = [
    "CameraStatus",
    "Event",
    "EventDetector",
    "EventType",
    "MotionCertainty",
    "MotionEstimate",
    "MotionLabel",
    "Observation",
    "RawDetection",
    "SpeechPolicy",
    "SpeechRequest",
    "TemporalConfig",
    "TrackMemory",
    "TrackRecord",
    "TrackState",
    "UpdateResult",
    "region_for",
]
