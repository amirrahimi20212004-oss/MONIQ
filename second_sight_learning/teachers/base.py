"""Teacher interface and provenance-rich proposal records.

A teacher is anything with `spec`, `load()`, `predict(image)` and `close()`.
Adding a teacher never changes the pipeline: `run_teacher` validates every
output against the spec and records it with full provenance (directive §3).
Raw scores are stored as produced; nothing here treats them as probabilities.
"""

from __future__ import annotations

import math
import platform
from dataclasses import dataclass, field
from typing import Optional, Protocol, Sequence

from second_sight_lab.errors import ScoringError
from second_sight_lab.schema import check_box

from .. import ENGINE_VERSION
from ..store import Store, new_id
from ..util import EngineError, GovernanceError, sha256_json

TASKS = ("detect", "segment", "agnostic")
TEACHER_ROLES = ("train", "calibration")  # teachers never see validation or sealed items


@dataclass(frozen=True)
class TeacherSpec:
    teacher_id: str
    version: str
    family: str                       # correlated teachers share a family (training ancestry)
    task: str                         # detect | segment | agnostic
    licence: str
    class_agnostic: bool = False      # labels ignored: the teacher proposes regions only
    vocabulary: Optional[tuple] = None
    weights: Optional[dict] = None    # {"name", "bytes", "sha256"} for file-backed models
    config: dict = field(default_factory=dict)
    lineage: Optional[str] = None     # set for trained students; used by the recursion rule

    def __post_init__(self) -> None:
        if self.task not in TASKS:
            raise EngineError(f"{self.teacher_id}: unknown task {self.task!r}")
        if self.task == "agnostic" and not self.class_agnostic:
            raise EngineError(f"{self.teacher_id}: an agnostic teacher must be class_agnostic")

    @property
    def config_sha256(self) -> str:
        return sha256_json({"teacher": self.teacher_id, "version": self.version, "config": self.config,
                            "weights": self.weights, "class_agnostic": self.class_agnostic})


@dataclass(frozen=True)
class ImageRef:
    item_id: str
    path: str
    sha256: str
    width: int
    height: int


@dataclass(frozen=True)
class RawPrediction:
    """What an adapter returns before validation."""

    label: Optional[str]
    box: tuple
    score: float
    mask: Optional[dict] = None


class Teacher(Protocol):
    spec: TeacherSpec

    def load(self) -> None: ...

    def predict(self, image: ImageRef) -> Sequence[RawPrediction]: ...

    def close(self) -> None: ...


def validate_prediction(spec: TeacherSpec, image: ImageRef, raw: RawPrediction) -> Optional[dict]:
    """Return a clean record or None for a degenerate box; raise on malformed output."""
    if not isinstance(raw.score, (int, float)) or not math.isfinite(raw.score) or not 0.0 <= raw.score <= 1.0:
        raise EngineError(f"{spec.teacher_id}: score out of range {raw.score!r}")
    try:
        x1, y1, x2, y2 = check_box(tuple(raw.box), f"{spec.teacher_id} box", allow_empty=True)
    except ScoringError as error:
        raise EngineError(str(error)) from error
    x1, x2 = max(0.0, min(x1, image.width)), max(0.0, min(x2, image.width))
    y1, y2 = max(0.0, min(y1, image.height)), max(0.0, min(y2, image.height))
    if x2 <= x1 or y2 <= y1:
        return None  # zero-area after clipping overlaps nothing (pycocotools convention)
    label = None if spec.class_agnostic else raw.label
    if not spec.class_agnostic:
        if not label:
            raise EngineError(f"{spec.teacher_id}: a naming teacher returned no label")
        if spec.vocabulary is not None and label not in spec.vocabulary:
            raise EngineError(f"{spec.teacher_id}: label {label!r} outside its vocabulary")
    if raw.mask is not None and not (isinstance(raw.mask, dict) and raw.mask.get("format") in ("polygon", "rle")):
        raise EngineError(f"{spec.teacher_id}: mask must be a polygon or RLE mapping")
    return {"label": label, "box": [round(v, 3) for v in (x1, y1, x2, y2)], "score": float(raw.score),
            "mask": raw.mask}


def software_versions() -> dict:
    info = {"python": platform.python_version(), "engine": ENGINE_VERSION}
    for module in ("numpy", "torch", "ultralytics"):
        try:
            info[module] = getattr(__import__(module), "__version__", "unknown")
        except Exception:
            info[module] = "unavailable"
    return info


def run_teacher(store: Store, teacher: Teacher, images: Sequence[ImageRef], *, weights_sha256: Optional[str] = None,
                run_id: Optional[str] = None) -> dict:
    """Run one teacher over items and record every proposal with provenance.

    The whole run is one transaction: an interrupted run records nothing, so
    a retry can never leave half a run behind.
    """
    spec = teacher.spec
    if spec.lineage:
        raise GovernanceError(f"{spec.teacher_id}: trained students are not teachers (no recursive pseudo-labels)")
    roles = {r["item_id"]: r["role"] for r in store.all(
        f"SELECT item_id, role FROM items WHERE item_id IN ({','.join('?' for _ in images)})",
        [i.item_id for i in images])} if images else {}
    bad = [i.item_id for i in images if roles.get(i.item_id) not in TEACHER_ROLES]
    if bad:
        raise GovernanceError(f"teachers run only on train and calibration items; refused {bad[:3]}")
    run_id = run_id or new_id("trun")
    versions = software_versions()
    records = []
    per_item = {}
    for image in images:
        utc = store.clock.iso()
        per_item[image.item_id] = 0
        for raw in teacher.predict(image):
            clean = validate_prediction(spec, image, raw)
            if clean is None:
                continue
            per_item[image.item_id] += 1
            records.append({
                "proposal_id": new_id("prop"), "item_id": image.item_id, "run_id": run_id,
                "teacher_id": spec.teacher_id, "teacher_version": spec.version, "family": spec.family,
                "label": clean["label"], "box": clean["box"], "mask": clean["mask"], "raw_score": clean["score"],
                "inference_utc": utc, "config_sha256": spec.config_sha256,
                "provenance": {"image_sha256": image.sha256, "weights_sha256": weights_sha256,
                               "software": versions, "task": spec.task, "class_agnostic": spec.class_agnostic},
            })
    with store.tx():
        store.insert("teacher_runs", {"run_id": run_id, "teacher_id": spec.teacher_id, "teacher_version": spec.version,
                                      "family": spec.family, "config_sha256": spec.config_sha256,
                                      "weights_sha256": weights_sha256,
                                      "details": {"items": len(images), "proposals": len(records),
                                                  "licence": spec.licence, "config": spec.config, "task": spec.task,
                                                  "class_agnostic": spec.class_agnostic},
                                      "created_utc": store.clock.iso()})
        for item_id, n in per_item.items():
            store.insert("run_items", {"run_id": run_id, "item_id": item_id, "proposals": n})
        for rec in records:
            store.insert("proposals", rec)
    return {"run_id": run_id, "items": len(images), "proposals": len(records)}


def image_refs(store: Store, item_ids: Sequence[str]) -> list[ImageRef]:
    rows = {r["item_id"]: r for r in store.all(
        f"SELECT item_id, path, sha256, width, height FROM items WHERE item_id IN ({','.join('?' for _ in item_ids)})",
        list(item_ids))} if item_ids else {}
    missing = [i for i in item_ids if i not in rows]
    if missing:
        raise EngineError(f"unknown items {missing[:3]}")
    return [ImageRef(r["item_id"], r["path"], r["sha256"], r["width"], r["height"]) for r in (rows[i] for i in item_ids)]
