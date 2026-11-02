"""Development / holdout separation and the evaluation access log.

Units (images, sequences, recording sessions) are assigned by a salted hash,
so membership never depends on results. Split files are committed (IDs only,
never data). Every evaluation that reads a split is appended to the access
log. Holdout may only be read for a declared final decision, never while
tuning, and each decision may read it once.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable, Optional

from .errors import SplitViolation

SPLITS_DIR = Path(__file__).resolve().parent / "splits"
DEVELOPMENT, HOLDOUT = "development", "holdout"
PURPOSES = {"tuning", "development_report", "holdout_final"}


def assign(unit_id: str, salt: str, holdout_fraction: float) -> str:
    if not 0.0 < holdout_fraction < 1.0:
        raise SplitViolation("holdout fraction must be between 0 and 1")
    digest = hashlib.sha256(f"{salt}:{unit_id}".encode()).digest()
    value = int.from_bytes(digest[:8], "big") / 2**64
    return HOLDOUT if value < holdout_fraction else DEVELOPMENT


def make_split(dataset: str, units: Iterable[str], salt: str, holdout_fraction: float,
               unit_type: str, overrides: Optional[dict] = None) -> dict:
    units = sorted(set(units))
    assignment = {u: assign(u, salt, holdout_fraction) for u in units}
    for unit, split in (overrides or {}).items():
        if unit not in assignment or split not in (DEVELOPMENT, HOLDOUT):
            raise SplitViolation(f"bad override {unit} -> {split}")
        assignment[unit] = split
    return {
        "dataset": dataset, "unit_type": unit_type, "salt": salt,
        "holdout_fraction": holdout_fraction,
        "overrides": dict(sorted((overrides or {}).items())),
        DEVELOPMENT: sorted(u for u, s in assignment.items() if s == DEVELOPMENT),
        HOLDOUT: sorted(u for u, s in assignment.items() if s == HOLDOUT),
    }


def load_split(dataset: str, splits_dir: Path = SPLITS_DIR) -> dict:
    path = Path(splits_dir) / f"{dataset}.json"
    if not path.exists():
        raise SplitViolation(f"no committed split for dataset {dataset!r}")
    split = json.loads(path.read_text())
    overlap = set(split[DEVELOPMENT]) & set(split[HOLDOUT])
    if overlap:
        raise SplitViolation(f"{dataset}: units in both splits: {sorted(overlap)[:5]}")
    return split


class AccessLog:
    """Append-only JSONL record of every split read."""

    def __init__(self, path: Path) -> None:
        self.path = Path(path)

    def entries(self) -> list[dict]:
        if not self.path.exists():
            return []
        return [json.loads(line) for line in self.path.read_text().splitlines() if line.strip()]

    def request(self, *, dataset: str, split: str, purpose: str, run_id: str,
                decision_id: Optional[str] = None, reason: str = "") -> dict:
        if purpose not in PURPOSES:
            raise SplitViolation(f"unknown purpose {purpose!r}")
        if split not in (DEVELOPMENT, HOLDOUT):
            raise SplitViolation(f"unknown split {split!r}")
        if split == HOLDOUT:
            if purpose != "holdout_final":
                raise SplitViolation("holdout may only be read for a declared final decision, never for tuning")
            if not decision_id or not reason.strip():
                raise SplitViolation("holdout access needs a decision id and a reason")
            prior = [e for e in self.entries()
                     if e["split"] == HOLDOUT and e["dataset"] == dataset and e.get("decision_id") == decision_id]
            if prior:
                raise SplitViolation(f"decision {decision_id!r} already read the {dataset} holdout")
        elif purpose == "holdout_final":
            raise SplitViolation("purpose holdout_final requires the holdout split")
        entry = {
            "utc": datetime.now(timezone.utc).isoformat(),
            "dataset": dataset, "split": split, "purpose": purpose,
            "run_id": run_id, "decision_id": decision_id, "reason": reason,
        }
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(entry, sort_keys=True) + "\n")
        return entry
