"""Licence and provenance register loader with strict validation."""

from __future__ import annotations

from pathlib import Path

import yaml

from ..errors import ScoringError

REGISTER = Path(__file__).resolve().parent / "datasets.yaml"
REQUIRED_FIELDS = ("title", "source", "annotations_licence", "content_licence", "status", "flags", "notes")
REQUIRED_FLAGS = ("noncommercial", "sharealike", "attribution_required",
                  "privacy_sensitive", "redistribution_restricted", "review_required")
STATUSES = {"not_downloaded", "downloaded", "local_private", "generated", "in_repo_fixture", "local_approved"}
FLAG_VALUES = {True, False, "mixed", "unknown"}


def load_register(path: Path = REGISTER) -> dict:
    data = yaml.safe_load(Path(path).read_text())
    entries = data.get("datasets") or {}
    for name, entry in entries.items():
        missing = [f for f in REQUIRED_FIELDS if f not in entry]
        if missing:
            raise ScoringError(f"register entry {name}: missing {missing}")
        if entry["status"] not in STATUSES:
            raise ScoringError(f"register entry {name}: bad status {entry['status']!r}")
        flags = entry["flags"]
        missing = [f for f in REQUIRED_FLAGS if f not in flags]
        if missing:
            raise ScoringError(f"register entry {name}: missing flags {missing}")
        bad = {k: v for k, v in flags.items() if v not in FLAG_VALUES}
        if bad:
            raise ScoringError(f"register entry {name}: bad flag values {bad}")
    return entries


def require_registered(dataset: str, path: Path = REGISTER) -> dict:
    entries = load_register(path)
    if dataset not in entries:
        raise ScoringError(f"dataset {dataset!r} is not in the provenance register")
    entry = entries[dataset]
    if entry["status"] == "not_downloaded":
        raise ScoringError(f"dataset {dataset!r} is not approved/downloaded for use")
    return entry


def review_flags(path: Path = REGISTER) -> dict:
    """Datasets needing review, with the restrictions that apply."""
    out = {}
    for name, entry in load_register(path).items():
        raised = [k for k, v in entry["flags"].items() if v not in (False,) and k != "review_required"]
        if entry["flags"]["review_required"] or raised:
            out[name] = raised
    return out
