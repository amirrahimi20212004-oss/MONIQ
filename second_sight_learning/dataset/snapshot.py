"""Content-addressed dataset snapshots with lineage and integrity checks.

A snapshot is a frozen manifest: items, their current objects with authority
and source, exclusions with reasons, class and source counts, repeat factors
for class balance. Its id is the SHA-256 of its content, so the same content
always gives the same id and training is reproducible from the manifest.

Purposes and admission rules:
- training: `train` items only. Images must be human-exhaustive, or (policy
  `resolved_regions`) have every analysed region resolved by a human record
  or a certificate-backed pseudo-label. Pseudo-label share is capped.
- validation / sealed: blind, exhaustive human annotation only (the store
  already refuses any other label there). Building a sealed snapshot reads
  sealed labels, so it needs a logged `holdout_final` access entry.

Integrity (all fail the build): roles outside the purpose, protected paths or
datasets, authorities not allowed for the use, training images that are
near-duplicates of evaluation images, pseudo-labels from the lineage being
trained, and items with open adjudications.
"""

from __future__ import annotations

import json
import math
from collections import Counter
from pathlib import Path
from typing import Optional

from second_sight_lab.schema import iou

from .. import provenance as pv
from ..data.imagehash import hamming, hamming_many
from ..protected import ProtectedGuard
from ..store import Store
from ..util import EngineError, GovernanceError, atomic_write_text, sha256_bytes, sha256_json
from .labels import resolve

PURPOSES = {"training": ("train",), "validation": ("validation",), "sealed": ("sealed",)}
USE = {"training": pv.TRAIN, "validation": pv.EVALUATION, "sealed": pv.EVALUATION}


def _dedupe(objects: list) -> list:
    """Two reviewers agreeing on one object give two records; keep one (highest authority, earliest)."""
    kept: list = []
    for o in sorted(objects, key=lambda o: (-pv.RANK[o["authority"]], o["created_utc"])):
        if not any(k["label"] == o["label"] and iou(tuple(k["box"]), tuple(o["box"])) >= 0.7 for k in kept):
            kept.append(o)
    return kept


def _resolved_regions(store: Store, item_id: str, objects: list, rejections: list) -> bool:
    analysis = store.one("SELECT analysis_id FROM analyses WHERE item_id = ? ORDER BY created_utc DESC, rowid DESC "
                         "LIMIT 1", (item_id,))
    if not analysis or store.one("SELECT 1 FROM review_tasks WHERE item_id = ? AND state IN ('pending','exported')",
                                 (item_id,)):
        return False
    boxes = [o["box"] for o in objects] + [r["box"] for r in rejections if r["box"]]
    return all(any(iou(tuple(h["box"]), tuple(b)) >= 0.5 for b in boxes)
               for h in store.all("SELECT box FROM hypotheses WHERE analysis_id = ?", (analysis["analysis_id"],)))


def _clusters(rows: list, limit: int) -> tuple:
    kept, dropped, reps = [], [], []
    for row in rows:
        group = next((g for g in reps if row["phash"] and hamming(row["phash"], g["phash"]) <= limit), None)
        if group is None:
            reps.append({"phash": row["phash"], "n": 1})
            kept.append(row)
        else:
            group["n"] += 1
            (kept if group["n"] <= row["_cap"] else dropped).append(row)
    return kept, dropped


def build_snapshot(store: Store, cfg: dict, home: Path, purpose: str, *, parent_id: Optional[str] = None,
                   lineage: Optional[str] = None, access: Optional[dict] = None,
                   guard: Optional[ProtectedGuard] = None) -> dict:
    if purpose not in PURPOSES:
        raise EngineError(f"unknown snapshot purpose {purpose!r}")
    if purpose == "sealed" and not (access and access.get("split") == "holdout" and access.get("purpose") == "holdout_final"):
        raise GovernanceError("a sealed snapshot needs a logged holdout_final access entry (approved sealed_access)")
    t, s = cfg["training"], cfg["selection"]
    guard = guard or ProtectedGuard.from_home(home)
    roles = PURPOSES[purpose]
    items = store.all(f"SELECT * FROM items WHERE role IN ({','.join('?' for _ in roles)}) ORDER BY ingested_utc, rowid",
                      list(roles))
    resolved = resolve(store, [i["item_id"] for i in items])
    disputed = {r["item_id"] for r in store.all("SELECT item_id FROM review_tasks WHERE kind = 'adjudicate' "
                                                "AND state IN ('pending','exported')")}
    eval_hashes = [r["phash"] for r in store.all("SELECT phash FROM items WHERE role IN ('validation','sealed') "
                                                 "AND phash IS NOT NULL")] if purpose == "training" else []
    exclusions: Counter = Counter()
    admitted = []
    for item in items:
        entry = resolved.get(item["item_id"], {"objects": [], "rejections": [], "flags": set(), "exhaustive": False})
        if {"poor_quality", "ambiguous"} & entry["flags"]:
            exclusions["poor_quality_or_ambiguous"] += 1
            continue
        if item["item_id"] in disputed:
            exclusions["open_adjudication"] += 1
            continue
        objects = _dedupe([o for o in entry["objects"] if o["box"]])
        if purpose != "training":
            if not entry["exhaustive"]:
                exclusions["not_exhaustively_annotated"] += 1
                continue
            tier = "human_blind_exhaustive"
        elif entry["exhaustive"]:
            tier = "human_exhaustive"
        elif t["image_policy"] == "resolved_regions" and _resolved_regions(store, item["item_id"], objects,
                                                                           entry["rejections"]):
            tier = "teacher_bounded"
        else:
            exclusions["incomplete_annotation"] += 1
            continue
        if eval_hashes and item["phash"] and (hamming_many(item["phash"], eval_hashes) <= s["near_duplicate_hamming"]).any():
            exclusions["near_duplicate_of_evaluation"] += 1
            continue
        admitted.append({**item, "_tier": tier, "_objects": objects, "_cap": t["max_per_cluster"] if purpose == "training"
                         else 10**9})
    if purpose == "training":
        admitted, dropped = _clusters(admitted, s["near_duplicate_hamming"])
        exclusions["near_duplicate_cluster_cap"] += len(dropped)
        # pseudo-label share cap: drop teacher-bounded images with the least confident pseudo-labels first
        def pseudo_count(rows):
            return sum(o["authority"] == pv.PSEUDO for r in rows for o in r["_objects"])
        total = lambda rows: sum(len(r["_objects"]) for r in rows) or 1  # noqa: E731
        bounded = sorted([r for r in admitted if r["_tier"] == "teacher_bounded"],
                         key=lambda r: min([o["flags"].get("confidence") or 0 for o in r["_objects"]
                                            if o["authority"] == pv.PSEUDO] or [1.0]))
        while bounded and pseudo_count(admitted) / total(admitted) > t["max_pseudo_share"]:
            admitted.remove(bounded.pop(0))
            exclusions["pseudo_share_cap"] += 1
    weights = {pv.HUMAN_BLIND: 1.0, pv.HUMAN_VERIFIED: 1.0, pv.PSEUDO: t["pseudo_weight"],
               pv.SYNTHETIC: t["synthetic_weight"]}
    out_items = []
    for r in admitted:
        out_items.append({
            "item_id": r["item_id"], "sha256": r["sha256"], "path": r["path"], "width": r["width"],
            "height": r["height"], "session_id": r["session_id"], "role": r["role"], "tier": r["_tier"],
            "environment": {"room": r["environment"].get("room", "unknown"),
                            "quality_tags": r["environment"].get("quality_tags", [])},
            "objects": [{"label_id": o["label_id"], "label": o["label"], "box": o["box"], "authority": o["authority"],
                         "source_kind": o["source_kind"], "weight": weights[o["authority"]],
                         "flags": {k: v for k, v in o["flags"].items() if isinstance(v, bool)},
                         "producer": o["producer"]} for o in r["_objects"]],
        })
    class_counts = Counter(o["label"] for it in out_items for o in it["objects"])
    images_with = Counter(lab for it in out_items for lab in {o["label"] for o in it["objects"]})
    n_images = max(1, len(out_items))
    repeat = {lab: round(max(1.0, math.sqrt(0.1 / (n / n_images))), 4) for lab, n in images_with.items()}
    content = {"purpose": purpose, "items": out_items}
    snapshot_id = "snap-" + sha256_json(content)[:24]
    manifest = {"schema": "ss-snapshot-v1", "snapshot_id": snapshot_id, "parent_id": parent_id, "lineage": lineage,
                **content, "class_counts": dict(sorted(class_counts.items())),
                "source_counts": dict(Counter(o["authority"] for it in out_items for o in it["objects"])),
                "tier_counts": dict(Counter(it["tier"] for it in out_items)),
                "exclusions": dict(exclusions), "repeat_factors": repeat, "access": access,
                "policy": {"image_policy": t["image_policy"], "max_pseudo_share": t["max_pseudo_share"],
                           "pseudo_weight": t["pseudo_weight"], "max_per_cluster": t["max_per_cluster"]}}
    problems = check_snapshot(store, cfg, manifest, guard, lineage)
    if problems:
        raise GovernanceError("snapshot integrity failed: " + "; ".join(problems[:10]))
    existing = store.one("SELECT * FROM snapshots WHERE snapshot_id = ?", (snapshot_id,))
    path = Path(home) / "snapshots" / f"{snapshot_id}.json"
    text = json.dumps(manifest, indent=1, sort_keys=True, default=str)
    if existing:
        return {**manifest, "path": existing["manifest_path"], "reused": True}
    atomic_write_text(path, text)
    store.insert("snapshots", {"snapshot_id": snapshot_id, "parent_id": parent_id, "purpose": purpose,
                               "manifest_path": str(path), "manifest_sha256": sha256_bytes(text.encode()),
                               "summary": {"items": len(out_items), "objects": sum(class_counts.values()),
                                           "class_counts": manifest["class_counts"],
                                           "source_counts": manifest["source_counts"],
                                           "exclusions": manifest["exclusions"], "lineage": lineage},
                               "created_utc": store.clock.iso()})
    return {**manifest, "path": str(path), "reused": False}


def check_snapshot(store: Store, cfg: dict, manifest: dict, guard: ProtectedGuard, lineage: Optional[str]) -> list:
    problems = []
    purpose = manifest["purpose"]
    allowed_roles = PURPOSES[purpose]
    roles = {r["item_id"]: r["role"] for r in store.all("SELECT item_id, role FROM items")}
    eval_hashes = [r["phash"] for r in store.all("SELECT phash FROM items WHERE role IN ('validation','sealed') "
                                                 "AND phash IS NOT NULL")]
    for it in manifest["items"]:
        if roles.get(it["item_id"]) not in allowed_roles:
            problems.append(f"{it['item_id']}: role {roles.get(it['item_id'])} not allowed for {purpose}")
        try:
            guard.check_path(Path(it["path"]), allow_coco_file_names=True)
            guard.check_sha256(it["sha256"])
        except Exception as error:  # ProtectedDataViolation
            problems.append(str(error))
        for o in it["objects"]:
            try:
                pv.require_use(o["authority"], USE[purpose])
            except GovernanceError as error:
                problems.append(f"{it['item_id']}: {error}")
            if o["authority"] == pv.PSEUDO and lineage and lineage in (o["producer"].get("members") or []):
                problems.append(f"{it['item_id']}: recursive pseudo-label from lineage {lineage}")
        if purpose == "training":
            item = store.one("SELECT phash FROM items WHERE item_id = ?", (it["item_id"],))
            if item and item["phash"] and eval_hashes and \
                    (hamming_many(item["phash"], eval_hashes) <= cfg["selection"]["near_duplicate_hamming"]).any():
                problems.append(f"{it['item_id']}: near-duplicate of an evaluation image")
    return problems


def load_manifest(store: Store, snapshot_id: str) -> dict:
    row = store.one("SELECT * FROM snapshots WHERE snapshot_id = ?", (snapshot_id,))
    if not row:
        raise EngineError(f"unknown snapshot {snapshot_id}")
    text = Path(row["manifest_path"]).read_text()
    if sha256_bytes(text.encode()) != row["manifest_sha256"]:
        raise EngineError(f"snapshot {snapshot_id}: manifest altered on disk")
    return json.loads(text)
