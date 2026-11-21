"""Guarded Ultralytics adapter (YOLO, YOLOE prompt-free, FastSAM).

Loading checks the pinned size and SHA-256, then imports and runs Ultralytics
only inside the offline environment with the network blocked. Ultralytics is
imported lazily, so the engine and its tests work without it.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from ..util import EngineError
from .base import ImageRef, RawPrediction, TeacherSpec
from .guards import guarded_environment, verify_weights

LOADERS = {"ultralytics.YOLO": "YOLO", "ultralytics.YOLOE": "YOLOE", "ultralytics.FastSAM": "FastSAM"}


class UltralyticsTeacher:
    def __init__(self, spec: TeacherSpec, weights_path: Path, loader: str = "ultralytics.YOLO") -> None:
        if loader not in LOADERS:
            raise EngineError(f"unknown Ultralytics loader {loader!r}")
        self.spec, self.weights_path, self.loader = spec, Path(weights_path), loader
        self.model = None
        self.weights_sha256: Optional[str] = None

    def load(self) -> None:
        self.weights_sha256 = verify_weights(self.weights_path, self.spec.weights)
        with guarded_environment():
            try:
                import ultralytics
            except ImportError as error:
                raise EngineError("ultralytics is not installed; install the pinned requirements first") from error
            cls = getattr(ultralytics, LOADERS[self.loader])
            self.model = cls(str(self.weights_path))
        task = getattr(self.model, "task", None)
        expected = {"detect": "detect", "segment": "segment"}.get(self.spec.task)
        if expected and task not in (None, expected):
            raise EngineError(f"{self.spec.teacher_id}: model task {task!r} != spec task {expected!r}")

    def predict(self, image: ImageRef) -> list[RawPrediction]:
        if self.model is None:
            raise EngineError(f"{self.spec.teacher_id}: load() first")
        cfg = dict(self.spec.config)
        with guarded_environment():
            results = self.model.predict(source=image.path, device="cpu", verbose=False, **cfg)
        out: list[RawPrediction] = []
        for result in results:
            names = getattr(result, "names", None) or getattr(self.model, "names", {}) or {}
            boxes = getattr(result, "boxes", None)
            if boxes is None:
                continue
            xyxy = _array(boxes.xyxy)
            conf = _array(boxes.conf)
            cls = _array(boxes.cls) if getattr(boxes, "cls", None) is not None else None
            polygons = None
            masks = getattr(result, "masks", None)
            if masks is not None and getattr(masks, "xy", None) is not None:
                polygons = masks.xy
            for i in range(len(conf)):
                label = None
                if not self.spec.class_agnostic and cls is not None:
                    label = str(names[int(cls[i])])
                mask = None
                if polygons is not None and i < len(polygons):
                    mask = {"format": "polygon", "points": [[round(float(x), 2), round(float(y), 2)]
                                                            for x, y in _array(polygons[i])]}
                out.append(RawPrediction(label=label, box=tuple(float(v) for v in xyxy[i]), score=float(conf[i]),
                                         mask=mask))
        return out

    def close(self) -> None:
        self.model = None


def _array(value):
    """Torch tensors, numpy arrays and lists to a plain numpy array."""
    import numpy as np
    if hasattr(value, "cpu"):
        value = value.cpu()
    if hasattr(value, "numpy"):
        value = value.numpy()
    return np.asarray(value)
