"""Review batches: export to the offline review page, validated import of decisions.

Batch (`ss-review-batch-v1`): written once, SHA-256 recorded. Assisted tasks
show one region and its proposed label (used for training and calibration
evidence only). Blind tasks show the image alone, with no model output, and
are the only source of evaluation ground truth.

Decisions (`ss-review-decisions-v1`) are imported fail-closed. The file must
name a registered human reviewer and carry the exact SHA-256 of the batch file
it answers. Unknown fields (for example a score, teacher or rank), malformed
or out-of-image boxes, unknown tasks and duplicate decisions all refuse the
whole file, and nothing is written. A valid import is one transaction and is
idempotent by file hash. A second reviewer's decisions on the same tasks are
compared; a disagreement opens an adjudication task, and items with open
adjudications are kept out of datasets.
"""

from __future__ import annotations

import base64
import io
import json
import math
from pathlib import Path
from typing import Optional

from second_sight_lab.schema import iou

from .. import ENGINE_VERSION
from .. import provenance as pv
from ..dataset.labels import add_label
from ..store import Store, new_id
from ..util import EngineError, GovernanceError, atomic_write_text, sha256_bytes
from .selection import select

BATCH_SCHEMA, DECISIONS_SCHEMA = "ss-review-batch-v1", "ss-review-decisions-v1"
ASSISTED_ACTIONS = ("confirm", "correct_class", "adjust_box", "reject", "mark_unknown", "ambiguous",
                    "poor_quality", "skip")
BLIND_ACTIONS = ("annotate", "poor_quality", "skip")
DECISION_KEYS = {"task_id", "action", "label", "box", "missed", "objects", "exhaustive", "note"}
OBJECT_KEYS = {"label", "box", "flags"}
FLAG_KEYS = {"occluded", "truncated", "group", "depicted", "reflection", "part"}
MIN_BOX_PX = 4.0


# ---------------------------------------------------------------------------------------------- export
def _image_payload(item: dict, embed: bool) -> dict:
    payload = {"width": item["width"], "height": item["height"], "sha256": item["sha256"], "scale": 1.0,
               "src": Path(item["path"]).as_uri()}
    if not embed:
        return payload
    try:
        from PIL import Image
    except ImportError:
        return payload
    path = Path(item["path"])
    if path.suffix.lower() == ".npy":
        import numpy as np
        array = (np.clip(np.load(path), 0, 1) * 255).astype("uint8")
        image = Image.fromarray(array)
    else:
        image = Image.open(path)
    with image:
        image = image.convert("RGB")
        scale = min(1.0, 1024.0 / max(image.size))
        if scale < 1.0:
            image = image.resize((max(1, round(image.width * scale)), max(1, round(image.height * scale))))
        buffer = io.BytesIO()
        image.save(buffer, format="JPEG", quality=88)
    payload.update(scale=round(scale, 6), src="data:image/jpeg;base64," + base64.b64encode(buffer.getvalue()).decode())
    return payload


def _write_batch(store: Store, home: Path, mode: str, tasks: list, repeat_of: Optional[str]) -> dict:
    batch_id = new_id("batch")
    items = {i["item_id"]: i for i in store.all(
        f"SELECT * FROM items WHERE item_id IN ({','.join('?' for _ in tasks)})", [t["item_id"] for t in tasks])}
    labels = sorted({r["label"] for r in store.all("SELECT DISTINCT label FROM labels WHERE retracted = 0")} - {"unknown"})
    body_tasks = []
    for t in tasks:
        entry = {"task_id": t["task_id"], "item_id": t["item_id"], "kind": t["kind"],
                 "image": _image_payload(items[t["item_id"]], embed=True)}
        if mode == "assisted":
            hyp = t.get("hypothesis") or store.one("SELECT * FROM hypotheses WHERE hyp_id = ?", (t["hyp_id"],))
            entry["region"] = {"box": hyp["box"], "proposed_label": hyp["top_label"]}
        body_tasks.append(entry)
    body = {"schema": BATCH_SCHEMA, "batch_id": batch_id, "mode": mode, "created_utc": store.clock.iso(),
            "engine_version": ENGINE_VERSION, "repeat_of": repeat_of,
            "actions": list(ASSISTED_ACTIONS if mode == "assisted" else BLIND_ACTIONS),
            "known_labels": labels, "tasks": body_tasks}
    text = json.dumps(body, indent=1, sort_keys=True)
    path = Path(home) / "review" / "batches" / f"{batch_id}.json"
    atomic_write_text(path, text)
    digest = sha256_bytes(text.encode("utf-8"))
    now = store.clock.iso()
    with store.tx():
        store.insert("review_batches", {"batch_id": batch_id, "mode": mode, "sha256": digest,
                                        "tasks": {"task_ids": [t["task_id"] for t in tasks], "repeat_of": repeat_of,
                                                  "path": str(path)}, "created_utc": now})
        if repeat_of is None:
            for t in tasks:
                store.update("review_tasks", "task_id", t["task_id"], {"state": "exported", "batch_id": batch_id,
                                                                       "priority": t.get("priority", t["priority"]),
                                                                       "priority_terms": t.get("priority_terms", {}),
                                                                       "updated_utc": now})
    return {"batch_id": batch_id, "path": str(path), "sha256": digest, "tasks": len(tasks), "mode": mode}


def export_assisted(store: Store, cfg: dict, home: Path, limit: Optional[int] = None) -> Optional[dict]:
    tasks = select(store, cfg, limit or cfg["selection"]["batch_size"])
    return _write_batch(store, home, "assisted", tasks, None) if tasks else None


def create_blind_tasks(store: Store, item_ids: list) -> list:
    """Exhaustive blind annotation tasks (no model output) for evaluation or calibration ground truth."""
    now = store.clock.iso()
    created = []
    with store.tx():
        for item_id in item_ids:
            if store.one("SELECT 1 FROM review_tasks WHERE item_id = ? AND mode = 'blind' AND kind = 'annotate' "
                         "AND state IN ('pending','exported','done')", (item_id,)):
                continue
            row = {"task_id": new_id("task"), "item_id": item_id, "hyp_id": None, "kind": "annotate", "mode": "blind",
                   "priority": 0.0, "priority_terms": {}, "state": "pending", "batch_id": None, "created_utc": now,
                   "updated_utc": now}
            store.insert("review_tasks", row)
            created.append(row)
    return created


def export_blind(store: Store, home: Path, limit: int = 50) -> Optional[dict]:
    tasks = store.all("SELECT * FROM review_tasks WHERE state = 'pending' AND mode = 'blind' ORDER BY created_utc, "
                      "task_id LIMIT ?", (limit,))
    return _write_batch(store, home, "blind", tasks, None) if tasks else None


def export_second_opinion(store: Store, home: Path, batch_id: str) -> dict:
    batch = store.one("SELECT * FROM review_batches WHERE batch_id = ?", (batch_id,))
    if not batch:
        raise EngineError(f"unknown batch {batch_id}")
    ids = batch["tasks"]["task_ids"]
    tasks = store.all(f"SELECT * FROM review_tasks WHERE task_id IN ({','.join('?' for _ in ids)})", ids)
    return _write_batch(store, home, batch["mode"], tasks, batch_id)


# ---------------------------------------------------------------------------------------------- import
def _label(value, where: str) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > 64:
        raise EngineError(f"{where}: label must be a non-empty string of at most 64 characters")
    return value.strip().lower()


def _box(value, item: dict, where: str) -> list:
    if (not isinstance(value, list) or len(value) != 4
            or not all(isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) for v in value)):
        raise EngineError(f"{where}: box must be four finite numbers")
    x1, y1, x2, y2 = (float(v) for v in value)
    if x1 < -1 or y1 < -1 or x2 > item["width"] + 1 or y2 > item["height"] + 1:
        raise EngineError(f"{where}: box outside the image")
    if x2 - x1 < MIN_BOX_PX or y2 - y1 < MIN_BOX_PX:
        raise EngineError(f"{where}: box smaller than {MIN_BOX_PX:g} px")
    return [max(0.0, x1), max(0.0, y1), min(float(item["width"]), x2), min(float(item["height"]), y2)]


def _objects(value, item: dict, where: str) -> list:
    if not isinstance(value, list):
        raise EngineError(f"{where}: objects must be a list")
    out = []
    for k, obj in enumerate(value):
        if not isinstance(obj, dict) or set(obj) - OBJECT_KEYS or "box" not in obj or "label" not in obj:
            raise EngineError(f"{where}[{k}]: object needs label and box, and nothing else but flags")
        flags = obj.get("flags", {})
        if not isinstance(flags, dict) or set(flags) - FLAG_KEYS or not all(isinstance(v, bool) for v in flags.values()):
            raise EngineError(f"{where}[{k}]: flags must be booleans among {sorted(FLAG_KEYS)}")
        out.append({"label": _label(obj["label"], f"{where}[{k}]"), "box": _box(obj["box"], item, f"{where}[{k}]"),
                    "flags": flags})
    return out


def validate_decisions(store: Store, raw: bytes) -> dict:
    """Parse and validate a decisions file; return a normalised plan or raise. Writes nothing."""
    try:
        doc = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise EngineError(f"decisions file is not JSON: {error}") from error
    expected = {"schema", "batch_id", "batch_sha256", "reviewer_id", "tool", "decisions"}
    if not isinstance(doc, dict) or set(doc) != expected:
        raise EngineError(f"decisions file must have exactly the fields {sorted(expected)}")
    if doc["schema"] != DECISIONS_SCHEMA:
        raise EngineError(f"unsupported schema {doc['schema']!r}")
    batch = store.one("SELECT * FROM review_batches WHERE batch_id = ?", (doc["batch_id"],))
    if not batch:
        raise EngineError(f"unknown batch {doc['batch_id']!r}")
    if doc["batch_sha256"] != batch["sha256"]:
        raise EngineError("batch_sha256 does not match the exported batch: the file answers a different batch")
    pv.require_valid_reviewer_id(doc["reviewer_id"])
    if not store.one("SELECT 1 FROM reviewers WHERE reviewer_id = ?", (doc["reviewer_id"],)):
        raise GovernanceError(f"reviewer {doc['reviewer_id']!r} is not registered")
    if not isinstance(doc["decisions"], list) or not doc["decisions"]:
        raise EngineError("decisions must be a non-empty list")
    allowed = set(batch["tasks"]["task_ids"])
    tasks = {t["task_id"]: t for t in store.all(
        f"SELECT * FROM review_tasks WHERE task_id IN ({','.join('?' for _ in allowed)})", list(allowed))}
    items = {i["item_id"]: i for i in store.all(
        f"SELECT * FROM items WHERE item_id IN ({','.join('?' for _ in tasks)})", [t["item_id"] for t in tasks.values()])}
    actions = ASSISTED_ACTIONS if batch["mode"] == "assisted" else BLIND_ACTIONS
    seen, plan = set(), []
    for k, d in enumerate(doc["decisions"]):
        where = f"decisions[{k}]"
        if not isinstance(d, dict) or set(d) - DECISION_KEYS or "task_id" not in d or "action" not in d:
            raise EngineError(f"{where}: unknown or missing fields (allowed: {sorted(DECISION_KEYS)})")
        if d["task_id"] not in allowed:
            raise EngineError(f"{where}: task {d['task_id']!r} is not in this batch")
        if d["task_id"] in seen:
            raise EngineError(f"{where}: duplicate decision for task {d['task_id']!r}")
        seen.add(d["task_id"])
        if d["action"] not in actions:
            raise EngineError(f"{where}: action {d['action']!r} not allowed in a {batch['mode']} batch")
        task = tasks[d["task_id"]]
        item = items[task["item_id"]]
        hyp = store.one("SELECT * FROM hypotheses WHERE hyp_id = ?", (task["hyp_id"],)) if task["hyp_id"] else None
        step = {"task": task, "item": item, "hyp": hyp, "action": d["action"], "note": str(d.get("note", ""))[:500]}
        if "label" in d:
            if d["action"] not in ("correct_class", "adjust_box"):
                raise EngineError(f"{where}: a label belongs only to correct_class or adjust_box")
            step["label"] = _label(d["label"], where)
        if d["action"] == "correct_class" and "label" not in step:
            raise EngineError(f"{where}: correct_class needs a label")
        if "box" in d:
            if d["action"] not in ("adjust_box", "mark_unknown"):
                raise EngineError(f"{where}: a box belongs only to adjust_box or mark_unknown")
            step["box"] = _box(d["box"], item, where)
        if d["action"] == "adjust_box" and "box" not in step:
            raise EngineError(f"{where}: adjust_box needs a box")
        if d["action"] == "confirm" and (hyp is None or hyp["top_label"] is None):
            raise EngineError(f"{where}: nothing to confirm; name the object (correct_class) or mark it unknown")
        if d["action"] == "annotate":
            step["objects"] = _objects(d.get("objects", []), item, where)
            if not isinstance(d.get("exhaustive"), bool):
                raise EngineError(f"{where}: annotate needs exhaustive true or false")
            step["exhaustive"] = d["exhaustive"]
        elif "objects" in d or "exhaustive" in d:
            raise EngineError(f"{where}: objects and exhaustive belong to blind annotate decisions")
        if "missed" in d:
            if batch["mode"] != "assisted":
                raise EngineError(f"{where}: missed objects belong to assisted batches (blind annotations are complete)")
            step["missed"] = _objects(d["missed"], item, f"{where}.missed")
        plan.append(step)
    return {"doc": doc, "batch": batch, "plan": plan, "sha256": sha256_bytes(raw)}


def _agrees(a: dict, b: dict) -> bool:
    if a["action"] != b["action"] or a.get("label") != b.get("label"):
        return False
    if a.get("box") and b.get("box"):
        return iou(tuple(a["box"]), tuple(b["box"])) >= 0.5
    return True


def import_decisions(store: Store, raw: bytes) -> dict:
    v = validate_decisions(store, raw)
    existing = store.one("SELECT * FROM review_imports WHERE sha256 = ?", (v["sha256"],))
    if existing:
        return {"import_id": existing["import_id"], "duplicate": True, **existing["summary"]}
    reviewer = v["doc"]["reviewer_id"]
    producer = pv.Producer("human", reviewer)
    import_id = new_id("imp")
    now = store.clock.iso()
    counts: dict = {}
    agreements = {"compared": 0, "agreed": 0, "adjudications": 0}
    with store.tx():
        summary_holder: dict = {}
        for step in v["plan"]:
            task, item, hyp, action = step["task"], step["item"], step["hyp"], step["action"]
            counts[action] = counts.get(action, 0) + 1
            previous = store.one("SELECT detail FROM audit WHERE kind = 'review_decision' AND "
                                 "json_extract(detail, '$.task_id') = ? AND json_extract(detail, '$.reviewer_id') <> ? "
                                 "ORDER BY event_id DESC LIMIT 1", (task["task_id"], reviewer))
            if previous:
                agreements["compared"] += 1
                if _agrees(previous["detail"]["outcome"], {"action": action, "label": step.get("label"),
                                                           "box": step.get("box")}):
                    agreements["agreed"] += 1
                else:
                    agreements["adjudications"] += 1
                    store.insert("review_tasks", {"task_id": new_id("task"), "item_id": item["item_id"],
                                                  "hyp_id": task["hyp_id"], "kind": "adjudicate", "mode": task["mode"],
                                                  "priority": 10.0, "priority_terms": {"dispute_of": task["task_id"]},
                                                  "state": "pending", "batch_id": None, "created_utc": now,
                                                  "updated_utc": now})
            common = {"item_id": item["item_id"], "producer": producer, "task_id": task["task_id"],
                      "import_id": import_id}
            proposed = hyp["top_label"] if hyp else None
            region = hyp["box"] if hyp else None
            if action == "confirm":
                add_label(store, authority=pv.HUMAN_VERIFIED, source_kind="human_confirmed", label=proposed,
                          box=region, **common)
            elif action == "correct_class":
                add_label(store, authority=pv.HUMAN_VERIFIED, source_kind="human_corrected", label=step["label"],
                          box=region, flags={"proposed_label": proposed}, **common)
            elif action == "adjust_box":
                add_label(store, authority=pv.HUMAN_VERIFIED, source_kind="human_adjusted",
                          label=step.get("label") or proposed or "unknown", box=step["box"],
                          flags={"proposed_box": region}, **common)
            elif action == "reject":
                if region is None:
                    raise EngineError("reject needs a region")
                add_label(store, authority=pv.HUMAN_VERIFIED, source_kind="human_rejected", label=proposed or "object",
                          box=region, retracted=True, **common)
            elif action == "mark_unknown":
                add_label(store, authority=pv.HUMAN_VERIFIED, source_kind="human_unknown", label="unknown",
                          box=step.get("box") or region, **common)
            elif action in ("ambiguous", "poor_quality"):
                store.insert("image_flags", {"flag_id": new_id("flag"), "item_id": item["item_id"], "kind": action,
                                             "reviewer_id": reviewer, "task_id": task["task_id"],
                                             "import_id": import_id, "created_utc": now})
            elif action == "annotate":
                for obj in step["objects"]:
                    add_label(store, authority=pv.HUMAN_BLIND, source_kind="human_blind", label=obj["label"],
                              box=obj["box"], flags=obj["flags"], **common)
                if step["exhaustive"]:
                    store.insert("image_flags", {"flag_id": new_id("flag"), "item_id": item["item_id"],
                                                 "kind": "exhaustive", "reviewer_id": reviewer,
                                                 "task_id": task["task_id"], "import_id": import_id,
                                                 "created_utc": now})
            for obj in step.get("missed", []):
                add_label(store, authority=pv.HUMAN_VERIFIED, source_kind="human_missed", label=obj["label"],
                          box=obj["box"], flags=obj["flags"], **common)
            store.audit("review_decision", {"task_id": task["task_id"], "reviewer_id": reviewer, "import_id": import_id,
                                            "outcome": {"action": action, "label": step.get("label"),
                                                        "box": step.get("box")}})
            if action != "skip" and task["state"] == "exported":
                store.update("review_tasks", "task_id", task["task_id"], {"state": "done", "updated_utc": now})
            elif action == "skip" and task["state"] == "exported":
                store.update("review_tasks", "task_id", task["task_id"], {"state": "pending", "batch_id": None,
                                                                          "updated_utc": now})
        summary_holder.update({"reviewer_id": reviewer, "batch_id": v["batch"]["batch_id"], "actions": counts,
                               "agreement": agreements})
        store.insert("review_imports", {"import_id": import_id, "batch_id": v["batch"]["batch_id"],
                                        "reviewer_id": reviewer, "sha256": v["sha256"], "summary": summary_holder,
                                        "created_utc": now})
    return {"import_id": import_id, "duplicate": False, **summary_holder}
