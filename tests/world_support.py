"""Synthetic fixtures for SS-SPATIAL-001 tests. No camera, model, dataset or hardware."""

from __future__ import annotations

from second_sight_core import RawDetection

from second_sight_world import (CalibrationUncertainty, CameraCalibration, SpatialPerception, WorldConfig,
                                WorldModelBuilder)

W, H = 640, 480
DT = 0.1


def calibration(width: int = W, height: int = H, hfov: float = 60.0, vfov=None, bounded: bool = True,
                cid: str = "syn-cam") -> CameraCalibration:
    return CameraCalibration.from_fov(
        calibration_id=cid, version=1, width=width, height=height, hfov_deg=hfov, vfov_deg=vfov,
        source="synthetic", provenance="SS-SPATIAL-001 synthetic test fixture",
        uncertainty=CalibrationUncertainty(5.0, 3.0, "synthetic bound") if bounded else None)


def det(cx: float, cy: float = 240.0, w: float = 60.0, h: float = 60.0, tid=1, label: str = "chair",
        conf: float = 0.8) -> RawDetection:
    return RawDetection(label, conf, (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2), tid)


def perception(cal="default", **config) -> SpatialPerception:
    cal = calibration() if cal == "default" else cal
    return SpatialPerception(WorldModelBuilder(calibration=cal, config=WorldConfig(**config)))


def run(sp: SpatialPerception, frames: list, start: int = 0, dt: float = DT, width: int = W, height: int = H):
    """Feed a list of per-frame detection lists; return the list of snapshots."""
    out = []
    for k, detections in enumerate(frames):
        i = start + k
        snap, _ = sp.step(detections, frame_time=i * dt, frame_index=i, width=width, height=height)
        out.append(snap)
    return out


# ---- SS-SPATIAL-002 accessors for tests (snapshots no longer expose .objects / .object() / .relations)
def records(snapshot) -> tuple:
    """Raw historical records (for assertions about what was built, never about 'now')."""
    return snapshot.historical_records()


def record(snapshot, entity_id: str):
    for o in snapshot.historical_records():
        if o.entity_id == entity_id:
            return o
    raise KeyError(entity_id)


def rel(snapshot) -> tuple:
    """All relations among the objects of the view at the snapshot's own time."""
    return snapshot.view(snapshot.snapshot_time).relations()


def unassessed(snapshot) -> tuple:
    return snapshot.view(snapshot.snapshot_time).unassessed_relations()
