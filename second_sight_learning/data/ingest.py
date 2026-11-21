"""Approved data sources and image ingestion.

- A source other than `synthetic` needs a `new_data_source` approval (§14).
- Every item passes the protected-research guard before anything is stored.
- Split roles are assigned per recording session by a salted hash (the same
  construction as `second_sight_lab.splits.assign`), never per frame.
- A near-duplicate of an earlier item inherits that item's role, so copies of
  one view never straddle train and evaluation.
- A source registered as `sealed` (e.g. future SS-D1 holdout recordings)
  puts every item in the sealed role.
- Ingestion is idempotent by SHA-256.
"""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Optional

from ..protected import ProtectedGuard
from ..store import Store, new_id
from ..util import EngineError, GovernanceError, sha256_file
from . import quality
from .imagehash import dhash, hamming_many, load_gray

SOURCE_KINDS = ("synthetic", "local_recording", "owner_photos", "public_dataset")
ROLE_ORDER = ("sealed", "validation", "calibration")  # remainder: train


def role_for(unit: str, salt: str, fractions: dict) -> str:
    digest = hashlib.sha256(f"{salt}:{unit}".encode()).digest()
    value = int.from_bytes(digest[:8], "big") / 2**64
    edge = 0.0
    for role in ROLE_ORDER:
        edge += fractions[role]
        if value < edge:
            return role
    return "train"


class Ingestor:
    def __init__(self, store: Store, guard: ProtectedGuard, cfg: dict) -> None:
        self.store, self.guard, self.cfg = store, guard, cfg

    # -- sources -------------------------------------------------------------------------------
    def register_source(self, *, source_id: str, kind: str, title: str, licence: str, privacy: str,
                        register_name: Optional[str] = None, approval_id: Optional[str] = None,
                        sealed: bool = False, allow_coco_file_names: bool = False) -> dict:
        if kind not in SOURCE_KINDS:
            raise EngineError(f"unknown source kind {kind!r}")
        self.guard.check_dataset(source_id)
        self.guard.check_dataset(register_name)
        if self.store.one("SELECT 1 FROM sources WHERE source_id = ?", (source_id,)):
            raise EngineError(f"source {source_id!r} already registered")
        if kind != "synthetic" or allow_coco_file_names:
            approval = self.store.one("SELECT * FROM approvals WHERE approval_id = ? AND kind = 'new_data_source' "
                                      "AND subject = ?", (approval_id, source_id))
            if not approval:
                raise GovernanceError(f"source {source_id!r} ({kind}) needs a new_data_source approval naming it")
        if register_name:
            from second_sight_lab.registry import require_registered  # licence and provenance register
            require_registered(register_name)
        row = {"source_id": source_id, "kind": kind, "title": title, "licence": licence, "privacy": privacy,
               "register_name": register_name, "approval_id": approval_id,
               "details": {"sealed": bool(sealed), "allow_coco_file_names": bool(allow_coco_file_names)},
               "created_utc": self.store.clock.iso()}
        self.store.insert("sources", row)
        self.store.audit("source_registered", {"source_id": source_id, "kind": kind, "sealed": sealed})
        return row

    def _source(self, source_id: str) -> dict:
        source = self.store.one("SELECT * FROM sources WHERE source_id = ?", (source_id,))
        if not source:
            raise EngineError(f"unknown source {source_id!r}")
        if self.store.one("SELECT 1 FROM source_revocations WHERE source_id = ?", (source_id,)):
            raise GovernanceError(f"source {source_id!r} has been revoked")
        return source

    # -- items ---------------------------------------------------------------------------------
    def ingest(self, *, source_id: str, path: Path, session_id: str, sequence_id: Optional[str] = None,
               frame_index: Optional[int] = None, timestamp: Optional[float] = None,
               environment: Optional[dict] = None) -> dict:
        source = self._source(source_id)
        path = Path(path)
        if not path.is_file():
            raise EngineError(f"{path}: not a file")
        digest = sha256_file(path)
        self.guard.check_item(path=path, sha256=digest, dataset=source["register_name"] or source_id,
                              allow_coco_file_names=source["details"].get("allow_coco_file_names", False))
        existing = self.store.one("SELECT * FROM items WHERE sha256 = ?", (digest,))
        if existing:
            return existing
        gray = load_gray(path)
        phash = dhash(gray)
        stats = quality.measure(gray, self.cfg)
        unit = f"{source_id}:{session_id}"
        role = "sealed" if source["details"].get("sealed") else role_for(
            unit, self.cfg["split"]["salt"], self.cfg["split"]["fractions"])
        reason = "sealed_source" if source["details"].get("sealed") else "session_hash"
        twin = self._near_duplicate(phash)
        if twin and twin["role"] != role:
            role, reason = twin["role"], f"near_duplicate_of:{twin['item_id']}"
        env = dict(environment or {})
        env["quality_tags"] = stats["tags"]
        env["role_reason"] = reason
        row = {"item_id": new_id("item"), "source_id": source_id, "path": str(path.resolve()), "sha256": digest,
               "phash": phash, "session_id": session_id, "sequence_id": sequence_id, "frame_index": frame_index,
               "timestamp": timestamp, "width": int(gray.shape[1]), "height": int(gray.shape[0]), "role": role,
               "environment": env, "quality": stats, "ingested_utc": self.store.clock.iso()}
        self.store.insert("items", row)
        return row

    def _near_duplicate(self, phash: str) -> Optional[dict]:
        rows = self.store.all("SELECT item_id, role, phash FROM items WHERE phash IS NOT NULL ORDER BY ingested_utc, rowid")
        if not rows:
            return None
        dist = hamming_many(phash, [r["phash"] for r in rows])
        limit = self.cfg["selection"]["near_duplicate_hamming"]
        for row, d in zip(rows, dist):
            if d <= limit:
                return row  # earliest member of the cluster
        return None
