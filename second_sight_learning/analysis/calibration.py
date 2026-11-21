"""Confidence calibration fitted on independently human-verified data only.

Raw scores are not probabilities (X1: AUROC 0.757; S1: confident errors had
the same support as correct claims). A calibrator maps a teacher's raw score
to an estimate of P(correct), learned from calibration-split items with human
labels. Evidence rules:

- named teacher: correct = a current human object of the same label at
  IoU >= 0.5 (one-to-one, highest score first);
- class-agnostic teacher: correct = any current human object at IoU >= 0.5;
- an unmatched proposal counts as wrong only if the image is marked
  exhaustive or a human rejected that region; otherwise it is excluded,
  because unannotated is not empty (X2a, X4).

Per-class calibrators need `min_samples_per_class`; otherwise a pooled
teacher-level calibrator is used if it has `min_samples_pooled`; otherwise the
teacher stays uncalibrated, which the router treats as "no confidence".
Reported ECE is out of sample (folds grouped by recording session) and uses
the lab's binning (`second_sight_lab.detection.calibration`).
"""

from __future__ import annotations

import math
from collections import defaultdict
from typing import Optional

import numpy as np

from second_sight_lab.detection import FP, TP, MatchedPrediction
from second_sight_lab.detection import calibration as lab_calibration

from .. import provenance as pv
from ..dataset.labels import resolve
from ..store import Store, new_id
from ..util import EngineError, GovernanceError, sha256_json
from .consensus import best_match

EPS = 1e-6


# ---------------------------------------------------------------------------------------------- calibrators
class Calibrator:
    method = "identity"

    def fit(self, s: np.ndarray, y: np.ndarray) -> "Calibrator":
        return self

    def predict(self, s: np.ndarray) -> np.ndarray:
        return np.clip(np.asarray(s, dtype=np.float64), 0.0, 1.0)

    def params(self) -> dict:
        return {}


class Isotonic(Calibrator):
    method = "isotonic"

    def fit(self, s, y):
        order = np.argsort(s, kind="mergesort")
        xs, ys = np.asarray(s, float)[order], np.asarray(y, float)[order]
        blocks = []  # [sum_y, count, x_min, x_max]
        for x, v in zip(xs, ys):
            blocks.append([v, 1.0, x, x])
            while len(blocks) > 1 and blocks[-2][0] / blocks[-2][1] > blocks[-1][0] / blocks[-1][1]:
                b = blocks.pop()
                blocks[-1][0] += b[0]
                blocks[-1][1] += b[1]
                blocks[-1][3] = b[3]
        self.x = [(b[2] + b[3]) / 2.0 for b in blocks]
        self.y = [b[0] / b[1] for b in blocks]
        return self

    def predict(self, s):
        return np.clip(np.interp(np.asarray(s, float), self.x, self.y), 0.0, 1.0)

    def params(self):
        return {"x": [round(v, 6) for v in self.x], "y": [round(v, 6) for v in self.y]}


class Platt(Calibrator):
    method = "platt"

    def fit(self, s, y):
        z = np.log(np.clip(s, EPS, 1 - EPS) / (1 - np.clip(s, EPS, 1 - EPS)))
        y = np.asarray(y, float)
        a, b = 1.0, 0.0
        for _ in range(100):
            p = 1.0 / (1.0 + np.exp(-(a * z + b)))
            g = np.array([np.sum((p - y) * z) + 1e-4 * a, np.sum(p - y) + 1e-4 * b])
            w = p * (1 - p)
            h = np.array([[np.sum(w * z * z) + 1e-4, np.sum(w * z)], [np.sum(w * z), np.sum(w) + 1e-4]])
            step = np.linalg.solve(h, g)
            a, b = a - step[0], b - step[1]
            if np.max(np.abs(step)) < 1e-9:
                break
        self.a, self.b = float(a), float(b)
        return self

    def predict(self, s):
        z = np.log(np.clip(s, EPS, 1 - EPS) / (1 - np.clip(s, EPS, 1 - EPS)))
        return 1.0 / (1.0 + np.exp(-(self.a * z + self.b)))

    def params(self):
        return {"a": round(self.a, 8), "b": round(self.b, 8)}


class Histogram(Calibrator):
    method = "histogram"

    def __init__(self, bins: int = 10) -> None:
        self.bins = bins

    def fit(self, s, y):
        s, y = np.asarray(s, float), np.asarray(y, float)
        idx = np.minimum((s * self.bins).astype(int), self.bins - 1)
        overall = (y.sum() + 1) / (len(y) + 2)
        self.values = [float((y[idx == k].sum() + 1) / ((idx == k).sum() + 2)) if (idx == k).any() else float(overall)
                       for k in range(self.bins)]
        return self

    def predict(self, s):
        idx = np.minimum((np.asarray(s, float) * self.bins).astype(int), self.bins - 1)
        return np.asarray(self.values)[idx]

    def params(self):
        return {"bins": self.bins, "values": [round(v, 6) for v in self.values]}


def make(method: str, bins: int = 10) -> Calibrator:
    if method == "isotonic":
        return Isotonic()
    if method == "platt":
        return Platt()
    if method == "histogram":
        return Histogram(bins)
    if method == "identity":
        return Calibrator()
    raise EngineError(f"unknown calibration method {method!r}")


def from_params(method: str, params: dict) -> Calibrator:
    cal = make(method, params.get("bins", 10))
    if method == "isotonic":
        cal.x, cal.y = params["x"], params["y"]
    elif method == "platt":
        cal.a, cal.b = params["a"], params["b"]
    elif method == "histogram":
        cal.values = params["values"]
    return cal


def ece(scores, outcomes, bins: int = 10) -> Optional[float]:
    """Expected calibration error with the lab's binning convention."""
    matched = [MatchedPrediction("", i, "", float(min(max(sc, 0.0), 1.0)), TP if o else FP, None, 0.0)
               for i, (sc, o) in enumerate(zip(scores, outcomes))]
    return lab_calibration(matched, bins)["ece"] if matched else None


def brier(scores, outcomes) -> Optional[float]:
    if len(scores) == 0:
        return None
    s, y = np.asarray(scores, float), np.asarray(outcomes, float)
    return float(np.mean((s - y) ** 2))


# ---------------------------------------------------------------------------------------------- evidence
def latest_runs(store: Store, item_ids: list) -> dict:
    """item_id -> {teacher_id: run_id} using each teacher's most recent run on the item."""
    out: dict = defaultdict(dict)
    if not item_ids:
        return out
    marks = ",".join("?" for _ in item_ids)
    rows = store.all(f"SELECT ri.item_id, r.teacher_id, ri.run_id FROM run_items ri "
                     f"JOIN teacher_runs r ON r.run_id = ri.run_id WHERE ri.item_id IN ({marks}) "
                     f"ORDER BY r.created_utc, r.rowid", item_ids)
    for r in rows:
        out[r["item_id"]][r["teacher_id"]] = r["run_id"]
    return out


def calibration_examples(store: Store) -> list:
    """(teacher, version, label, raw score, outcome, session) from calibration items with human evidence."""
    items = store.all("SELECT item_id, session_id FROM items WHERE role = 'calibration'")
    sessions = {i["item_id"]: i["session_id"] for i in items}
    resolved = resolve(store, list(sessions))
    runs = latest_runs(store, list(sessions))
    examples = []
    for item_id, entry in resolved.items():
        human = [o for o in entry["objects"] if o["authority"] in pv.HUMAN and o["box"]]
        for o in human:
            pv.require_use(o["authority"], pv.CALIBRATION)
        rejections = [r["box"] for r in entry["rejections"] if r["box"]]
        if not human and not rejections and not entry["exhaustive"]:
            continue
        for teacher, run_id in runs.get(item_id, {}).items():
            props = store.all("SELECT * FROM proposals WHERE run_id = ? AND item_id = ? ORDER BY raw_score DESC",
                              (run_id, item_id))
            taken: set = set()
            for p in props:
                pool = [(k, o) for k, o in enumerate(human) if k not in taken
                        and (p["label"] is None or o["label"] == p["label"])]
                hit = best_match(p["box"], [o["box"] for _, o in pool], 0.5)
                if hit is not None:
                    taken.add(pool[hit][0])
                    outcome = 1
                elif entry["exhaustive"] or best_match(p["box"], rejections, 0.5) is not None:
                    outcome = 0
                else:
                    continue  # absence of a label is not evidence of absence
                examples.append({"teacher_id": teacher, "teacher_version": p["teacher_version"], "label": p["label"],
                                 "score": p["raw_score"], "outcome": outcome, "session": sessions[item_id],
                                 "item_id": item_id})
    return examples


def _cv_ece(examples: list, method: str, bins: int, folds: int = 5) -> Optional[float]:
    sessions = sorted({e["session"] for e in examples})
    if len(sessions) < 2:
        return None
    k = min(folds, len(sessions))
    scores, outcomes = [], []
    for f in range(k):
        held = set(sessions[f::k])
        train = [e for e in examples if e["session"] not in held]
        test = [e for e in examples if e["session"] in held]
        if not train or not test or len({e["outcome"] for e in train}) < 2:
            continue
        cal = make(method, bins).fit(np.array([e["score"] for e in train]), np.array([e["outcome"] for e in train]))
        scores.extend(cal.predict(np.array([e["score"] for e in test])).tolist())
        outcomes.extend(e["outcome"] for e in test)
    return ece(scores, outcomes, bins) if scores else None


def fit_calibrations(store: Store, cfg: dict) -> list:
    """Fit and record calibrators for every teacher with enough human evidence."""
    c = cfg["calibration"]
    examples = calibration_examples(store)
    roles = {r["item_id"]: r["role"] for r in store.all("SELECT item_id, role FROM items")}
    if any(roles[e["item_id"]] != "calibration" for e in examples):
        raise GovernanceError("calibration evidence must come from calibration-split items only")
    groups: dict = defaultdict(list)
    for e in examples:
        groups[(e["teacher_id"], e["teacher_version"], None)].append(e)
        if e["label"] is not None:
            groups[(e["teacher_id"], e["teacher_version"], e["label"])].append(e)
    fitted = []
    for (teacher, version, label), ex in sorted(groups.items(), key=lambda kv: (kv[0][0], kv[0][1], kv[0][2] or "")):
        need = c["min_samples_pooled"] if label is None else c["min_samples_per_class"]
        if len(ex) < need or len({e["outcome"] for e in ex}) < 2:
            continue
        s, y = np.array([e["score"] for e in ex]), np.array([e["outcome"] for e in ex])
        cal = make(c["method"], c["bins"]).fit(s, y)
        metrics = {"ece_raw": ece(s, y, c["bins"]), "ece_cv": _cv_ece(ex, c["method"], c["bins"]),
                   "brier_raw": brier(s, y), "positives": int(y.sum()), "sessions": len({e["session"] for e in ex}),
                   "precision": float(y.mean())}
        evidence = {"items_sha256": sha256_json(sorted({e["item_id"] for e in ex})), "n_items": len({e["item_id"] for e in ex}),
                    "split": "calibration", "authorities": sorted(pv.HUMAN)}
        row = {"calib_id": new_id("cal"), "teacher_id": teacher, "teacher_version": version, "label": label,
               "method": c["method"], "params": cal.params(), "n": len(ex), "metrics": metrics, "evidence": evidence,
               "created_utc": store.clock.iso()}
        store.insert("calibrations", row)
        fitted.append(row)
    store.audit("calibrations_fitted", {"count": len(fitted), "examples": len(examples)})
    return fitted


class CalibrationSet:
    """The most recent calibrator per (teacher, version, label); label None = pooled."""

    def __init__(self, store: Store) -> None:
        self.by_key: dict = {}
        for row in store.all("SELECT * FROM calibrations ORDER BY created_utc, rowid"):
            self.by_key[(row["teacher_id"], row["teacher_version"], row["label"])] = row

    def calibrate(self, teacher_id: str, version: str, label: Optional[str], raw: float) -> tuple:
        """(probability or None, calib_id or None). None means uncalibrated: no confidence claim."""
        row = self.by_key.get((teacher_id, version, label)) or self.by_key.get((teacher_id, version, None))
        if row is None:
            return None, None
        value = float(from_params(row["method"], row["params"]).predict(np.array([raw]))[0])
        return (value if math.isfinite(value) else None), row["calib_id"]

    def ids(self) -> list:
        return sorted(r["calib_id"] for r in self.by_key.values())
