"""Reference student: a deterministic numpy learner for pipeline validation.

SYNTHETIC-WORLD ONLY. It exists so the full learning cycle (train, evaluate,
gate, approve, roll back) can be exercised and tested without torch. It is
never a candidate for the runtime.

- Region finder (fixed, label-free): horizontal runs of near-constant pixels
  at least `min_run` long, joined into connected components; each component's
  bounding box is a region. (Synthetic objects are flat rectangles on a
  textured background.)
- Classifier (learned): weighted k-nearest neighbours over training exemplars
  (brightness relative to the image median, stripe contrast, aspect),
  taken from the snapshot's labels with their weights. Labels it never saw
  cannot be predicted, so verified labels improve it and wrong pseudo-labels
  degrade it, which is what the governance gates need to see.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from ..data.imagehash import load_gray

FLAT = 0.003  # synthetic objects are exactly flat within a row; background noise is not


def regions(gray: np.ndarray, min_run: int = 9, min_rows: int = 6) -> list:
    h, w = gray.shape
    flat = np.abs(np.diff(gray, axis=1)) < FLAT
    mask = np.zeros((h, w), dtype=bool)
    for y in range(h):
        x = 0
        row = flat[y]
        while x < w - 1:
            if row[x]:
                start = x
                while x < w - 1 and row[x]:
                    x += 1
                if x - start + 1 >= min_run:
                    mask[y, start:x + 1] = True
            else:
                x += 1
    # stripes (every third row darker) break vertical continuity of flatness: close gaps of up to 2 rows
    closed = mask.copy()
    for gap in (1, 2):
        closed[gap:-gap] |= mask[:-2 * gap] & mask[2 * gap:]
    labels = np.zeros((h, w), dtype=np.int32)
    boxes, current = [], 0
    for y in range(h):
        for x in range(w):
            if closed[y, x] and not labels[y, x]:
                current += 1
                stack = [(y, x)]
                labels[y, x] = current
                ys, xs = [], []
                while stack:
                    cy, cx = stack.pop()
                    ys.append(cy)
                    xs.append(cx)
                    for ny, nx in ((cy + 1, cx), (cy - 1, cx), (cy, cx + 1), (cy, cx - 1)):
                        if 0 <= ny < h and 0 <= nx < w and closed[ny, nx] and not labels[ny, nx]:
                            labels[ny, nx] = current
                            stack.append((ny, nx))
                y1, y2, x1, x2 = min(ys), max(ys) + 1, min(xs), max(xs) + 1
                if y2 - y1 >= min_rows and x2 - x1 >= min_run and (y2 - y1) * (x2 - x1) < 0.6 * h * w:
                    boxes.append((float(x1), float(y1), float(x2), float(y2)))
    return boxes


def features(gray: np.ndarray, box) -> np.ndarray:
    x1, y1, x2, y2 = (int(round(v)) for v in box)
    patch = gray[max(0, y1):max(y1 + 1, y2), max(0, x1):max(x1 + 1, x2)]
    median = float(np.median(gray)) or 1e-3
    rows = patch.mean(axis=1) if patch.size else np.zeros(1)
    stripe = float(rows.max() - rows.min()) / (float(rows.max()) + 1e-3) if rows.size else 0.0
    return np.array([float(patch.mean()) / median, stripe, (x2 - x1) / max(1.0, (y2 - y1)) / 3.0])


class ReferenceStudent:
    """Weighted k-nearest-neighbour classifier over stored training exemplars (handles multimodal appearance)."""

    kind = "reference-nearest-centroid"  # registry kind name kept stable
    K = 3
    MAX_EXEMPLARS = 4000

    def __init__(self, exemplars: list, version: str = "2") -> None:
        self.exemplars = [(lab, np.asarray(f, dtype=float), float(w)) for lab, f, w in exemplars]
        self.version = version

    @property
    def classes(self) -> list:
        return sorted({lab for lab, _, _ in self.exemplars})

    @classmethod
    def fit(cls, items: list, parent: "ReferenceStudent" = None, parent_weight: float = 0.0) -> "ReferenceStudent":
        exemplars = []
        for it in sorted(items, key=lambda it: it["item_id"]):
            gray = load_gray(Path(it["path"]))
            for o in it["objects"]:
                exemplars.append((o["label"], features(gray, o["box"]), o["weight"]))
        if parent is not None and parent_weight > 0:  # replay: keep a deterministic share of earlier knowledge
            keep = parent.exemplars[::max(1, int(round(1 / parent_weight)))]
            exemplars.extend(keep)
        if len(exemplars) > cls.MAX_EXEMPLARS:
            step = len(exemplars) / cls.MAX_EXEMPLARS
            exemplars = [exemplars[int(i * step)] for i in range(cls.MAX_EXEMPLARS)]
        return cls(exemplars)

    def predict(self, path: str) -> list:
        if not self.exemplars:
            return []
        gray = load_gray(Path(path))
        feats = np.stack([f for _, f, _ in self.exemplars])
        labels = [lab for lab, _, _ in self.exemplars]
        weights = np.array([w for _, _, w in self.exemplars])
        out = []
        for box in regions(gray):
            d = np.linalg.norm(feats - features(gray, box), axis=1)
            nearest = np.argsort(d, kind="mergesort")[: self.K]
            votes: dict = {}
            for i in nearest:
                votes[labels[i]] = votes.get(labels[i], 0.0) + weights[i] / (1e-3 + d[i])
            label = max(sorted(votes), key=lambda k: votes[k])
            out.append((label, list(box), float(votes[label] / sum(votes.values()))))
        return out

    def to_json(self) -> str:
        return json.dumps({"kind": self.kind, "version": self.version,
                           "exemplars": [[lab, [round(float(x), 8) for x in f], w] for lab, f, w in self.exemplars]},
                          sort_keys=True)

    @classmethod
    def from_json(cls, text: str) -> "ReferenceStudent":
        doc = json.loads(text)
        return cls(doc["exemplars"], doc.get("version", "2"))
