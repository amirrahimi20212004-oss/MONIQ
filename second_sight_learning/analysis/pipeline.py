"""Analyse images: consensus -> calibrated signals -> routing -> recorded decisions.

One image is one transaction: its analysis, regions (hypotheses), decisions,
any certificate-backed pseudo-labels and its candidate review tasks are
written together or not at all. Re-analysing an image supersedes its pending
review tasks, never its history.
"""

from __future__ import annotations

from typing import Optional

from second_sight_lab.schema import iou

from .. import provenance as pv
from ..config import config_sha256
from ..dataset.labels import add_label, resolve
from ..store import Store, new_id
from ..util import EngineError
from . import decision as decisions
from .calibration import CalibrationSet, latest_runs
from .consensus import consensus
from .reliability import CertificateIndex
from .uncertainty import quality_reference, signals


def _ran(store: Store, runs: dict) -> dict:
    out = {}
    for teacher, run_id in runs.items():
        run = store.one("SELECT * FROM teacher_runs WHERE run_id = ?", (run_id,))
        out[teacher] = {"family": run["family"], "version": run["teacher_version"],
                        "class_agnostic": bool(run["details"].get("class_agnostic", False))}
    return out


def _previous_regions(store: Store, item: dict, cache: dict) -> Optional[list]:
    if item["frame_index"] is None:
        return None
    prev = store.one("SELECT item_id FROM items WHERE source_id = ? AND session_id = ? AND frame_index < ? "
                     "ORDER BY frame_index DESC LIMIT 1", (item["source_id"], item["session_id"], item["frame_index"]))
    if not prev:
        return None
    if prev["item_id"] in cache:
        return cache[prev["item_id"]]
    analysis = store.one("SELECT analysis_id FROM analyses WHERE item_id = ? ORDER BY created_utc DESC, rowid DESC "
                         "LIMIT 1", (prev["item_id"],))
    if not analysis:
        return None
    return [{"box": h["box"], "top_label": h["top_label"]}
            for h in store.all("SELECT box, top_label FROM hypotheses WHERE analysis_id = ?", (analysis["analysis_id"],))]


def analyse_items(store: Store, cfg: dict, item_ids: list) -> dict:
    if not item_ids:
        return {"items": 0, "hypotheses": 0, "actions": {}}
    marks = ",".join("?" for _ in item_ids)
    items = store.all(f"SELECT * FROM items WHERE item_id IN ({marks}) ORDER BY source_id, session_id, "
                      f"COALESCE(frame_index, 0), item_id", list(item_ids))
    if len(items) != len(set(item_ids)):
        raise EngineError("unknown items in analysis request")
    calset = CalibrationSet(store)
    qref = quality_reference(store)
    runs_by_item = latest_runs(store, list(item_ids))
    cfg_sha = config_sha256(cfg)
    cert_cache: dict = {}
    region_cache: dict = {}
    counts: dict = {}
    total = 0
    for item in items:
        if item["role"] not in ("train", "calibration"):
            continue  # evaluation items have no proposals by construction
        runs = runs_by_item.get(item["item_id"], {})
        if not runs:
            continue
        ran = _ran(store, runs)
        teachers = {t: info["version"] for t, info in ran.items()}
        key = tuple(sorted(teachers.items()))
        if key not in cert_cache:
            cert_cache[key] = CertificateIndex(store, teachers)
        certs = cert_cache[key]
        proposals = []
        for teacher, run_id in runs.items():
            for p in store.all("SELECT * FROM proposals WHERE run_id = ? AND item_id = ?", (run_id, item["item_id"])):
                value, calib_id = calset.calibrate(teacher, p["teacher_version"], p["label"], p["raw_score"])
                proposals.append({**p, "score": value if value is not None else p["raw_score"],
                                  "calibrated": value is not None, "calib_id": calib_id})
        summaries = consensus(proposals, ran, cfg)
        boxes = [s["box"] for s in summaries]
        previous = _previous_regions(store, item, region_cache)
        existing_pseudo = [o for o in resolve(store, [item["item_id"]]).get(item["item_id"], {"objects": []})["objects"]
                           if o["authority"] == pv.PSEUDO]
        analysis_id = new_id("ana")
        now = store.clock.iso()
        with store.tx():
            store.conn.execute("UPDATE review_tasks SET state = 'superseded', updated_utc = ? "
                               "WHERE item_id = ? AND state = 'pending'", (now, item["item_id"]))
            store.insert("analyses", {"analysis_id": analysis_id, "item_id": item["item_id"],
                                      "teacher_runs": dict(sorted(runs.items())), "config_sha256": cfg_sha,
                                      "calibration_ids": calset.ids(), "created_utc": now})
            for s in summaries:
                sig = signals(s, item=item, all_boxes=boxes, previous=previous, quality_ref=qref, cfg=cfg)
                sig.update({"n_teachers": s["n_teachers"], "n_families": s["n_families"],
                            "contradiction": s["contradiction"], "single_teacher": s["single_teacher"],
                            "agnostic_only": s["agnostic_only"], "silent_named_teachers": s["silent_named_teachers"],
                            "max_raw_score": max(m["raw_score"] for m in s["members"])})
                cert = certs.lookup(s["top_label"], item)
                routed = decisions.route(sig, top_label=s["top_label"], item_role=item["role"], certificate=cert, cfg=cfg)
                hyp_id = new_id("hyp")
                store.insert("hypotheses", {"hyp_id": hyp_id, "analysis_id": analysis_id, "item_id": item["item_id"],
                                            "box": s["box"], "members": s["members"], "label_votes": s["votes"],
                                            "top_label": s["top_label"], "signals": sig, "created_utc": now})
                decision_id = new_id("dec")
                store.insert("decisions", {"decision_id": decision_id, "hyp_id": hyp_id, "item_id": item["item_id"],
                                           "category": routed["category"], "action": routed["action"],
                                           "reasons": routed["reasons"],
                                           "inputs": {"signals": sig, "thresholds": cfg["decision"],
                                                      "top_label": s["top_label"], "role": item["role"]},
                                           "config_sha256": cfg_sha, "certificate_id": routed["certificate_id"],
                                           "created_utc": now})
                counts[routed["action"]] = counts.get(routed["action"], 0) + 1
                total += 1
                if routed["action"] == "pseudo_label":
                    duplicate = any(o["label"] == s["top_label"] and iou(tuple(o["box"]), tuple(s["box"])) >= 0.5
                                    for o in existing_pseudo)
                    if not duplicate:
                        producer = pv.Producer("model", "teacher-consensus", cfg_sha[:12], family="consensus",
                                               members=tuple(sorted({m["teacher_id"] for m in s["members"]})))
                        existing_pseudo.append(add_label(
                            store, item_id=item["item_id"], authority=pv.PSEUDO, source_kind="teacher_consensus",
                            label=s["top_label"], box=s["box"], producer=producer,
                            flags={"certificate_id": routed["certificate_id"], "confidence": sig["confidence"]},
                            decision_id=decision_id))
                elif routed["action"] in ("review", "discovery"):
                    store.insert("review_tasks", {
                        "task_id": new_id("task"), "item_id": item["item_id"], "hyp_id": hyp_id, "kind": "verify",
                        "mode": "assisted", "priority": 0.0,
                        "priority_terms": {"disagreement": sig["disagreement"], "novelty": sig["novelty"],
                                           "confidence": sig["confidence"], "category": routed["category"],
                                           "difficulty": sig["difficulty_tags"], "label": s["top_label"]},
                        "state": "pending", "batch_id": None, "created_utc": now, "updated_utc": now})
        region_cache[item["item_id"]] = [{"box": s["box"], "top_label": s["top_label"]} for s in summaries]
    return {"items": len(items), "hypotheses": total, "actions": counts}
