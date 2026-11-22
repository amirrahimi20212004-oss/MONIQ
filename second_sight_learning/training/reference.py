"""Reference student: a deterministic numpy learner for pipeline validation.

SYNTHETIC-WORLD ONLY. It exists so the full learning cycle (train, evaluate,
gate, approve, roll back) can be exercised and tested without torch. It is
never a candidate for the runtime.

- Region finder (fixed, label-free): horizontal runs of near-constant pixels
  at least `min_run` long, joined into connected components; each component's
  bounding box is a region. (Synthetic objects are flat rectangles on a
  textured background.)
- Classifier (learned): nearest centroid on features of the region interior
  (brightness relative to the image median, stripe contrast, aspect),
  fitted from the snapshot's labels with their weights. Labels it never saw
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
    kind = "reference-nearest-centroid"

    def __init__(self, centroids: dict, counts: dict, version: str = "1") -> None:
        self.centroids = {k: np.asarray(v, dtype=float) for k, v in centroids.items()}
        self.counts = counts
        self.version = version

    @classmethod
    def fit(cls, items: list, parent: "ReferenceStudent" = None, parent_weight: float = 0.0) -> "ReferenceStudent":
        sums: dict = {}
        weights: dict = {}
        for it in items:
            gray = load_gray(Path(it["path"]))
            for o in it["objects"]:
                f = features(gray, o["box"]) * o["weight"]
                sums[o["label"]] = sums.get(o["label"], 0) + f
                weights[o["label"]] = weights.get(o["label"], 0.0) + o["weight"]
        if parent is not None and parent_weight > 0:
            for label, c in parent.centroids.items():
                n = parent.counts.get(label, 1.0) * parent_weight
                sums[label] = sums.get(label, 0) + c * n
                weights[label] = weights.get(label, 0.0) + n
        centroids = {k: (sums[k] / weights[k]).tolist() for k in sorted(sums) if weights[k] > 0}
        return cls(centroids, {k: round(weights[k], 4) for k in centroids})

    def predict(self, path: str) -> list:
        gray = load_gray(Path(path))
        if not self.centroids:
            return []
        labels = sorted(self.centroids)
        matrix = np.stack([self.centroids[k] for k in labels])
        out = []
        for box in regions(gray):
            d = np.linalg.norm(matrix - features(gray, box), axis=1)
            logits = -d / 0.05
            probs = np.exp(logits - logits.max())
            probs /= probs.sum()
            k = int(np.argmax(probs))
            out.append((labels[k], list(box), float(min(1.0, probs[k]))))
        return out

    def to_json(self) -> str:
        return json.dumps({"kind": self.kind, "version": self.version, "counts": self.counts,
                           "centroids": {k: [round(float(x), 8) for x in v] for k, v in sorted(self.centroids.items())}},
                          sort_keys=True, indent=1)

    @classmethod
    def from_json(cls, text: str) -> "ReferenceStudent":
        doc = json.loads(text)
        return cls(doc["centroids"], doc["counts"], doc.get("version", "1"))
