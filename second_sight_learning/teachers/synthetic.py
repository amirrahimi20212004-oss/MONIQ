"""Synthetic world and teachers for pipeline tests and the dry-run demo.

SYNTHETIC ONLY. Nothing produced here is evidence of real-world performance
(directive §13). The world renders small greyscale images of rectangular
"objects" in recording sessions: frames in a session are near-duplicates (a
static scene with camera jitter), sessions differ in environment, lighting
and layout, some objects are small or occluded, and some belong to novel
classes outside every closed-set vocabulary.

Synthetic teachers have explicit error profiles: per-class recall, size,
lighting and occlusion penalties, class confusions, confident wrong names for
novel objects, false positives, miscalibrated scores and box noise. Teachers
of one family share "hard" objects, so their misses are correlated, the way
models with common training ancestry behave.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

import numpy as np

from .base import ImageRef, RawPrediction, TeacherSpec

KNOWN = ("cup", "chair", "bottle", "book", "laptop", "person")
NOVEL = ("keys", "wallet")
ENVIRONMENTS = ("kitchen", "office", "hallway", "bedroom")
LIGHTING = ("normal", "normal", "normal", "low_light", "overexposed")
CLASS_SHADE = {"cup": 0.95, "chair": 0.15, "bottle": 0.8, "book": 0.3, "laptop": 0.6, "person": 0.45,
               "keys": 0.9, "wallet": 0.2}


def _seed(*parts) -> int:
    return int.from_bytes(hashlib.sha256(":".join(str(p) for p in parts).encode()).digest()[:8], "big")


@dataclass(frozen=True)
class SynObject:
    label: str
    box: tuple
    occluded: bool = False

    @property
    def area(self) -> float:
        return (self.box[2] - self.box[0]) * (self.box[3] - self.box[1])


@dataclass
class SynFrame:
    path: Path
    session_id: str
    frame_index: int
    environment: str
    lighting: str
    objects: list = field(default_factory=list)


class SyntheticWorld:
    def __init__(self, root: Path, *, seed: int = 0, sessions: int = 12, frames: int = 4, size: tuple = (128, 96),
                 known: tuple = KNOWN, novel: tuple = NOVEL, novel_share: float = 0.35, prefix: str = "S") -> None:
        self.root = Path(root)
        self.seed, self.size, self.known, self.novel = seed, size, known, novel
        self.frames: list[SynFrame] = []
        rng = np.random.default_rng(_seed("world", seed, prefix))
        w, h = size
        for s in range(sessions):
            sid = f"{prefix}{seed:02d}-{s:03d}"
            env = ENVIRONMENTS[int(rng.integers(len(ENVIRONMENTS)))]
            light = LIGHTING[int(rng.integers(len(LIGHTING)))]
            layout = []
            for _ in range(int(rng.integers(2, 5))):
                label = (novel[int(rng.integers(len(novel)))] if novel and rng.random() < novel_share
                         else known[int(rng.integers(len(known)))])
                small = rng.random() < 0.35
                bw = int(rng.integers(10, 18)) if small else int(rng.integers(22, 44))
                bh = int(rng.integers(10, 18)) if small else int(rng.integers(18, 40))
                x1, y1 = int(rng.integers(2, w - bw - 2)), int(rng.integers(2, h - bh - 2))
                layout.append((label, (x1, y1, x1 + bw, y1 + bh)))
            for f in range(frames):
                dx, dy = int(rng.integers(-2, 3)), int(rng.integers(-2, 3))
                objects = []
                boxes = [(lab, (b[0] + dx, b[1] + dy, b[2] + dx, b[3] + dy)) for lab, b in layout]
                for i, (lab, b) in enumerate(boxes):
                    b = (max(0, b[0]), max(0, b[1]), min(w, b[2]), min(h, b[3]))
                    occluded = any(_overlap(b, other) > 0.15 for j, (_, other) in enumerate(boxes) if j > i)
                    objects.append(SynObject(lab, tuple(float(v) for v in b), occluded))
                self.frames.append(SynFrame(self.root / sid / f"f{f:03d}.png", sid, f, env, light, objects))
        self.by_path = {str(fr.path.resolve()): fr for fr in self.frames}

    def render(self) -> "SyntheticWorld":
        w, h = self.size
        for fr in self.frames:
            rng = np.random.default_rng(_seed("render", self.seed, fr.session_id))
            base = 0.35 + 0.1 * ENVIRONMENTS.index(fr.environment)
            texture = rng.random((h // 8 + 1, w // 8 + 1))
            img = base + 0.25 * np.kron(texture, np.ones((8, 8)))[:h, :w]
            jitter = np.random.default_rng(_seed("noise", self.seed, fr.session_id, fr.frame_index))
            img = img + 0.01 * jitter.standard_normal((h, w))
            for obj in fr.objects:
                x1, y1, x2, y2 = (int(round(v)) for v in obj.box)
                img[y1:y2, x1:x2] = CLASS_SHADE.get(obj.label, 0.5)
                img[y1:y2:3, x1:x2] = CLASS_SHADE.get(obj.label, 0.5) * 0.8  # class-specific stripes
            if fr.lighting == "low_light":
                img = img * 0.25
            elif fr.lighting == "overexposed":
                img = np.minimum(1.0, img * 1.9 + 0.2)
            _write(fr.path, np.clip(img, 0.0, 1.0))
        return self

    def frame_for(self, image: ImageRef) -> Optional[SynFrame]:
        return self.by_path.get(str(Path(image.path).resolve()))


def _overlap(a, b) -> float:
    ix = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    area = (a[2] - a[0]) * (a[3] - a[1])
    return ix * iy / area if area > 0 else 0.0


def _write(path: Path, img: np.ndarray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        from PIL import Image
        Image.fromarray((img * 255).astype(np.uint8)).save(path)  # 2-D uint8 -> mode "L"
    except ImportError:  # pragma: no cover - environment dependent
        np.save(path.with_suffix(".npy"), img.astype(np.float32))


@dataclass
class TeacherProfile:
    recall: float = 0.85
    class_recall: dict = field(default_factory=dict)
    small_factor: float = 0.55
    low_light_factor: float = 0.6
    occluded_factor: float = 0.65
    confusion: dict = field(default_factory=dict)      # label -> (wrong_label, probability)
    novel_as: dict = field(default_factory=dict)       # novel label -> (known label, probability)
    fp_per_image: float = 0.4
    tp_score: tuple = (6.0, 1.6)                       # Beta(a, b): overconfident when a/(a+b) > precision
    wrong_score: tuple = (5.0, 2.0)                    # confident wrong names look like correct ones (S1)
    fp_score: tuple = (2.0, 4.0)
    box_noise: float = 0.06
    family_hard_share: float = 0.15


class SyntheticTeacher:
    def __init__(self, spec: TeacherSpec, world: SyntheticWorld, profile: TeacherProfile, seed: int = 0) -> None:
        self.spec, self.world, self.profile, self.seed = spec, world, profile, seed

    def load(self) -> None:
        return None

    def close(self) -> None:
        return None

    def predict(self, image: ImageRef) -> list[RawPrediction]:
        frame = self.world.frame_for(image)
        if frame is None:
            return []
        p = self.profile
        rng = np.random.default_rng(_seed("teacher", self.spec.teacher_id, self.seed, image.sha256))
        out: list[RawPrediction] = []
        vocab = set(self.spec.vocabulary or ())
        for k, obj in enumerate(frame.objects):
            family_rng = np.random.default_rng(_seed("family", self.spec.family, frame.session_id, k))
            if family_rng.random() < p.family_hard_share:
                continue  # hard for the whole family: a correlated miss
            chance = p.class_recall.get(obj.label, p.recall)
            if obj.area < 32 * 32:
                chance *= p.small_factor
            if frame.lighting == "low_light":
                chance *= p.low_light_factor
            if obj.occluded:
                chance *= p.occluded_factor
            label: Optional[str] = obj.label
            score_ab = p.tp_score
            if not self.spec.class_agnostic:
                if obj.label not in vocab:
                    wrong = p.novel_as.get(obj.label)
                    if not wrong or rng.random() >= wrong[1]:
                        continue  # closed-set teacher is silent about novel objects
                    label, score_ab = wrong[0], p.wrong_score
                elif obj.label in p.confusion and rng.random() < p.confusion[obj.label][1]:
                    label, score_ab = p.confusion[obj.label][0], p.wrong_score
            if rng.random() >= chance:
                continue
            x1, y1, x2, y2 = obj.box
            sw, sh = (x2 - x1) * p.box_noise, (y2 - y1) * p.box_noise
            box = (x1 + rng.normal(0, sw), y1 + rng.normal(0, sh), x2 + rng.normal(0, sw), y2 + rng.normal(0, sh))
            out.append(RawPrediction(None if self.spec.class_agnostic else label, box,
                                     float(np.clip(rng.beta(*score_ab), 0.0, 1.0))))
        w, h = self.world.size
        for _ in range(int(rng.poisson(p.fp_per_image))):
            bw, bh = rng.integers(8, 30), rng.integers(8, 30)
            x1, y1 = rng.integers(0, w - bw), rng.integers(0, h - bh)
            label = None if self.spec.class_agnostic else self.world.known[int(rng.integers(len(self.world.known)))]
            if label is not None and vocab and label not in vocab:
                continue
            out.append(RawPrediction(label, (float(x1), float(y1), float(x1 + bw), float(y1 + bh)),
                                     float(np.clip(rng.beta(*p.fp_score), 0.0, 1.0))))
        return out


def default_teachers(world: SyntheticWorld) -> list[SyntheticTeacher]:
    """Two correlated closed-set teachers, one independent closed-set teacher, one class-agnostic proposer."""
    known = world.known
    return [
        SyntheticTeacher(TeacherSpec("syn-coco-a", "1", "syn-family-coco", "detect", "generated", vocabulary=known),
                         world, TeacherProfile(recall=0.85, confusion={"cup": ("bottle", 0.12)},
                                               novel_as={"keys": ("cup", 0.25)}), seed=1),
        SyntheticTeacher(TeacherSpec("syn-coco-b", "1", "syn-family-coco", "detect", "generated", vocabulary=known),
                         world, TeacherProfile(recall=0.8, confusion={"book": ("laptop", 0.15)},
                                               novel_as={"wallet": ("book", 0.3)}), seed=2),
        SyntheticTeacher(TeacherSpec("syn-o365", "1", "syn-family-o365", "detect", "generated", vocabulary=known),
                         world, TeacherProfile(recall=0.75, tp_score=(4.0, 2.0), fp_per_image=0.6,
                                               family_hard_share=0.1), seed=3),
        SyntheticTeacher(TeacherSpec("syn-agnostic", "1", "syn-family-agnostic", "agnostic", "generated",
                                     class_agnostic=True),
                         world, TeacherProfile(recall=0.9, small_factor=0.8, fp_per_image=1.2,
                                               family_hard_share=0.05), seed=4),
    ]
