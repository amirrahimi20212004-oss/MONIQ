"""Metrics for "is Second Sight genuinely getting better?" (directive §10).

Two families, never mixed:
- `evaluation`: independent measurements on blind, exhaustive human ground
  truth (validation or sealed snapshots), per model version;
- `activity`: pipeline volume (images, proposals, reviews, pseudo-labels).
  Activity is not accuracy. A growing pseudo-label count is reported with the
  share humans later contradicted, and never as evidence of improvement.
"""

from __future__ import annotations

import json
from collections import Counter, defaultdict
from pathlib import Path

from second_sight_lab.schema import iou

from .. import provenance as pv
from ..dataset.labels import resolve
from ..store import Store


def _day(utc: str) -> str:
    return utc[:10]


def activity(store: Store) -> dict:
    roles = dict(Counter(r["role"] for r in store.all("SELECT role FROM items")))
    actions = dict(Counter(r["action"] for r in store.all("SELECT action FROM decisions")))
    tasks = dict(Counter(r["state"] for r in store.all("SELECT state FROM review_tasks")))
    human_by_source = Counter()
    pseudo_total = pseudo_contradicted = 0
    for entry in resolve(store).values():
        human = [o for o in entry["objects"] if o["authority"] in pv.HUMAN]
        for o in human:
            human_by_source[o["source_kind"]] += 1
        for r in entry["rejections"]:
            human_by_source[r["source_kind"]] += 1
    for p in store.all("SELECT label, box, item_id FROM labels WHERE authority = 'pseudo'"):
        pseudo_total += 1
        others = store.all("SELECT label, box, retracted FROM labels WHERE item_id = ? AND authority IN "
                           "('human_verified','human_blind') AND box IS NOT NULL", (p["item_id"],))
        if any(iou(tuple(p["box"]), tuple(o["box"])) >= 0.5 and (o["retracted"] or o["label"] != p["label"])
               for o in others):
            pseudo_contradicted += 1
    by_day = defaultdict(lambda: {"proposals": 0, "decisions": 0, "human_labels": 0, "disagreement_sum": 0.0,
                                  "regions": 0})
    for r in store.all("SELECT inference_utc AS t FROM proposals"):
        by_day[_day(r["t"])]["proposals"] += 1
    for r in store.all("SELECT created_utc AS t, signals FROM hypotheses"):
        d = by_day[_day(r["t"])]
        d["decisions"] += 1
        d["disagreement_sum"] += r["signals"]["disagreement"]
        d["regions"] += 1
    for r in store.all("SELECT created_utc AS t FROM labels WHERE authority IN ('human_verified','human_blind')"):
        by_day[_day(r["t"])]["human_labels"] += 1
    trend = [{"day": k, "proposals": v["proposals"], "regions": v["regions"], "human_labels": v["human_labels"],
              "mean_disagreement": round(v["disagreement_sum"] / v["regions"], 4) if v["regions"] else None}
             for k, v in sorted(by_day.items())]
    cert_states = Counter()
    for c in store.all("SELECT cert_id FROM certificates"):
        cert_states[store.scalar("SELECT state FROM certificate_events WHERE cert_id = ? ORDER BY created_utc DESC, "
                                 "rowid DESC LIMIT 1", (c["cert_id"],))] += 1
    return {
        "images_by_role": roles,
        "images_processed_by_teachers": store.scalar("SELECT COUNT(DISTINCT item_id) FROM run_items") or 0,
        "teacher_proposals": store.scalar("SELECT COUNT(*) FROM proposals") or 0,
        "regions_analysed": store.scalar("SELECT COUNT(*) FROM hypotheses") or 0,
        "decisions_by_action": actions,
        "unknown_discoveries": actions.get("discovery", 0),
        "review_tasks_by_state": tasks,
        "human_verified_by_source": dict(human_by_source),
        "pseudo_labels": {"generated": pseudo_total, "contradicted_by_humans": pseudo_contradicted,
                          "note": "volume is not accuracy evidence"},
        "certificates": dict(cert_states),
        "training_runs": store.scalar("SELECT COUNT(*) FROM models") or 0,
        "trend": trend,
    }


def evaluation(store: Store) -> dict:
    models = {m["model_id"]: m for m in store.all("SELECT * FROM models ORDER BY created_utc, rowid")}
    states = {}
    for mid in models:
        states[mid] = store.scalar("SELECT state FROM model_events WHERE model_id = ? ORDER BY created_utc DESC, "
                                   "rowid DESC LIMIT 1", (mid,))
    rows = []
    for e in store.all("SELECT * FROM evaluations ORDER BY created_utc, rowid"):
        try:
            report = json.loads(Path(e["report_path"]).read_text())
        except OSError:
            continue
        per_class = {k[6:]: v["recall"] for k, v in report["recall_slices"].items() if k.startswith("class:")}
        rows.append({"eval_id": e["eval_id"], "model_id": e["model_id"], "role": e["role"],
                     "snapshot_id": e["snapshot_id"], "created_utc": e["created_utc"], "overall": report["overall"],
                     "small_recall": report["recall_slices"].get("small", {}).get("recall"),
                     "occluded_recall": report["recall_slices"].get("occluded", {}).get("recall"),
                     "retained_recall": report["recall_slices"].get("retained", {}).get("recall"),
                     "per_class_recall": per_class, "resources": report["resources"],
                     "evidence": report.get("evidence", "")})
    lineage = []
    for mid, m in models.items():
        parent = models.get(m["parent_model_id"]) if m["parent_model_id"] else None
        classes = set(m["details"].get("classes", []))
        parent_classes = set(parent["details"].get("classes", [])) if parent else set()
        lineage.append({"model_id": mid, "state": states[mid], "parent": m["parent_model_id"],
                        "mode": m["details"].get("mode"), "created_utc": m["created_utc"],
                        "new_classes": sorted(classes - parent_classes) if parent else sorted(classes),
                        "dropped_classes": sorted(parent_classes - classes)})
    verdicts = Counter(s for s in states.values())
    return {"evaluations": rows, "models": lineage,
            "candidates": {"accepted": verdicts.get("approved", 0) + verdicts.get("retired", 0)
                           + verdicts.get("rolled_back", 0),
                           "rejected": verdicts.get("rejected", 0), "awaiting_approval": verdicts.get("awaiting_approval", 0)}}


def collect(store: Store) -> dict:
    return {"generated_utc": store.clock.iso(), "evaluation": evaluation(store), "activity": activity(store)}
