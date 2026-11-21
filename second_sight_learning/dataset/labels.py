"""Label records and their resolution into current objects per image.

Records are append-only. A correction is a new record that `supersedes` the
old one; a human rejection is a `retracted` record (negative evidence: "no
such object here"). Resolution rules:

1. A record superseded by another record is not current.
2. Retracted records are never objects; they are kept as rejections.
3. Human objects win: a pseudo or synthetic object overlapping a current human
   object (IoU >= 0.5) is dropped, and on an image a human marked exhaustive
   only human objects remain.
4. Authority never rises without a human: non-human records cannot supersede
   human ones (provenance.require_supersede_allowed).
"""

from __future__ import annotations

from typing import Iterable, Optional

from second_sight_lab.schema import iou

from .. import provenance as pv
from ..store import Store, new_id
from ..util import EngineError, GovernanceError, sha256_json

SOURCE_KINDS = ("teacher_consensus", "human_confirmed", "human_corrected", "human_adjusted", "human_rejected",
                "human_unknown", "human_missed", "human_blind", "synthetic_generator")


def add_label(store: Store, *, item_id: str, authority: str, source_kind: str, label: str, box: Optional[list],
              producer: pv.Producer, flags: Optional[dict] = None, supersedes: Optional[str] = None,
              retracted: bool = False, task_id: Optional[str] = None, decision_id: Optional[str] = None,
              import_id: Optional[str] = None) -> dict:
    if source_kind not in SOURCE_KINDS:
        raise EngineError(f"unknown label source kind {source_kind!r}")
    if authority == pv.PROPOSAL:
        raise GovernanceError("raw proposals are never stored as labels")
    if authority in pv.HUMAN:
        pv.require_human_verifier(producer)
        if not store.one("SELECT 1 FROM reviewers WHERE reviewer_id = ?", (producer.id,)):
            raise GovernanceError(f"reviewer {producer.id!r} is not registered")
    elif authority == pv.PSEUDO and producer.kind != "model":
        raise GovernanceError("pseudo-labels come from models")
    elif authority == pv.SYNTHETIC and producer.kind != "generator":
        raise GovernanceError("synthetic labels come from an approved generator")
    if supersedes:
        old = store.one("SELECT authority FROM labels WHERE label_id = ?", (supersedes,))
        if not old:
            raise EngineError(f"superseded label {supersedes!r} does not exist")
        pv.require_supersede_allowed(old["authority"], authority)
    if box is not None:
        x1, y1, x2, y2 = (float(v) for v in box)
        if not (x2 > x1 and y2 > y1):
            raise EngineError(f"label box must have positive area: {box!r}")
        box = [round(v, 3) for v in (x1, y1, x2, y2)]
    body = {"item_id": item_id, "authority": authority, "source_kind": source_kind, "label": label, "box": box,
            "flags": flags or {}, "producer": producer.as_dict(), "supersedes": supersedes,
            "retracted": int(bool(retracted)), "task_id": task_id, "decision_id": decision_id, "import_id": import_id}
    row = {"label_id": new_id("lab"), **body, "record_sha256": sha256_json(body), "created_utc": store.clock.iso()}
    store.insert("labels", row)
    return row


def resolve(store: Store, item_ids: Optional[Iterable[str]] = None) -> dict:
    """Current objects, rejections and image flags per item."""
    if item_ids is None:
        rows = store.all("SELECT * FROM labels ORDER BY created_utc, rowid")
        flags = store.all("SELECT item_id, kind FROM image_flags")
    else:
        ids = list(item_ids)
        if not ids:
            return {}
        marks = ",".join("?" for _ in ids)
        rows = store.all(f"SELECT * FROM labels WHERE item_id IN ({marks}) ORDER BY created_utc, rowid", ids)
        flags = store.all(f"SELECT item_id, kind FROM image_flags WHERE item_id IN ({marks})", ids)
    superseded = {r["supersedes"] for r in rows if r["supersedes"]}
    out: dict = {}
    for r in rows:
        entry = out.setdefault(r["item_id"], {"objects": [], "rejections": [], "flags": set(), "exhaustive": False})
        if r["label_id"] in superseded:
            continue
        (entry["rejections"] if r["retracted"] else entry["objects"]).append(r)
    for f in flags:
        entry = out.setdefault(f["item_id"], {"objects": [], "rejections": [], "flags": set(), "exhaustive": False})
        entry["flags"].add(f["kind"])
    for entry in out.values():
        entry["exhaustive"] = "exhaustive" in entry["flags"]
        human = [o for o in entry["objects"] if o["authority"] in pv.HUMAN]
        if entry["exhaustive"]:
            entry["objects"] = human
        else:
            entry["objects"] = human + [
                o for o in entry["objects"] if o["authority"] not in pv.HUMAN and o["box"] is not None
                and not any(h["box"] is not None and iou(tuple(o["box"]), tuple(h["box"])) >= 0.5 for h in human)
                and not any(iou(tuple(o["box"]), tuple(rj["box"])) >= 0.5 for rj in entry["rejections"] if rj["box"])]
    return out
