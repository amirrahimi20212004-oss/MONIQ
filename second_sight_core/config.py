"""Every tunable threshold in one place.

Defaults are starting points, not calibrated values. They must be checked
against recorded footage from the real camera before being trusted.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class TemporalConfig:
    # --- Track lifecycle -------------------------------------------------
    # Observations needed before a track is ACTIVE (filters one-frame noise).
    min_confirmations: int = 3
    # A track is LOST only when BOTH limits are reached, so behaviour is
    # sensible at 30 fps (time dominates) and at 2 fps (frames dominate).
    lost_after_missed_frames: int = 2
    lost_after_seconds: float = 0.4
    # LOST -> EXPIRED after this long without an observation.
    memory_ttl_seconds: float = 5.0
    # EXPIRED records stay visible ("no longer tracked") for this long.
    expired_retention_seconds: float = 2.0
    history_length: int = 30
    max_tracks: int = 32
    # Frames used for the tracking-confidence ratio (seen / elapsed).
    tracking_window_frames: int = 20

    # --- Identity ----------------------------------------------------------
    # Minimum IoU for matching an ID-less detection to an existing record.
    match_iou: float = 0.3
    # A second candidate within this IoU of the best makes a match ambiguous.
    ambiguity_margin: float = 0.1
    # Fallback records younger than this may be adopted by a new tracker ID.
    adopt_within_seconds: float = 1.0
    # If a known ID's box jumps (IoU with its own last box below this) onto
    # another record's last box, the identity is flagged as uncertain.
    identity_jump_iou: float = 0.1

    # --- Image-plane motion -------------------------------------------------
    motion_window_seconds: float = 1.0
    min_motion_samples: int = 3
    min_motion_span_seconds: float = 0.3
    # Speeds are fractions of frame width/height per second. Hysteresis:
    # start moving above `enter`, return to stationary at or below `exit`.
    motion_enter_speed: float = 0.15
    motion_exit_speed: float = 0.07
    # Tracks younger than this with too few samples are labelled NEW.
    new_label_seconds: float = 1.0

    # --- Camera-motion evidence ---------------------------------------------
    camera_min_tracks: int = 2
    # Every moving track must lie within this fraction of the median velocity
    # magnitude for common motion to be flagged.
    camera_agreement_tolerance: float = 0.5

    # --- Time base -------------------------------------------------------------
    # A gap larger than this resets motion windows (velocity across a stall
    # or seek is meaningless).
    max_frame_gap_seconds: float = 1.0

    # --- Events -------------------------------------------------------------------
    # Per-track cooldown for motion, region and identity events.
    event_cooldown_seconds: float = 3.0
    # REGION_CHANGED needs this many consecutive observations in the new region.
    region_confirmations: int = 3

    def __post_init__(self) -> None:
        checks = {
            "min_confirmations >= 1": self.min_confirmations >= 1,
            "lost_after_missed_frames >= 1": self.lost_after_missed_frames >= 1,
            "lost_after_seconds >= 0": self.lost_after_seconds >= 0,
            "memory_ttl_seconds > lost_after_seconds": (
                self.memory_ttl_seconds > self.lost_after_seconds
            ),
            "expired_retention_seconds >= 0": self.expired_retention_seconds >= 0,
            "history_length >= min_motion_samples": (
                self.history_length >= self.min_motion_samples
            ),
            "max_tracks >= 1": self.max_tracks >= 1,
            "tracking_window_frames >= 1": self.tracking_window_frames >= 1,
            "0 < match_iou <= 1": 0 < self.match_iou <= 1,
            "0 <= identity_jump_iou < match_iou": (
                0 <= self.identity_jump_iou < self.match_iou
            ),
            "min_motion_samples >= 2": self.min_motion_samples >= 2,
            "0 < motion_exit_speed < motion_enter_speed": (
                0 < self.motion_exit_speed < self.motion_enter_speed
            ),
            "camera_min_tracks >= 2": self.camera_min_tracks >= 2,
            "max_frame_gap_seconds > 0": self.max_frame_gap_seconds > 0,
            "region_confirmations >= 1": self.region_confirmations >= 1,
        }
        failed = [name for name, ok in checks.items() if not ok]
        if failed:
            raise ValueError("Invalid TemporalConfig: " + ", ".join(failed))
