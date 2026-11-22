"""Job handlers. Each is a routine, reversible research operation (directive §14).

A handler takes (ctx, payload) and returns (result, follow_ups). Every write
it makes is transactional, so a crash or exception leaves no partial state;
retries are safe. No handler approves, promotes, rolls back, opens sealed
data, registers people or changes thresholds: those paths refuse inside the
orchestrator process.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from ..analysis import calibration, reliability
from ..analysis.pipeline import analyse_items
from ..dataset.snapshot import build_snapshot
from ..governance import registry
from ..review import queue
from ..teachers.base import image_refs, run_teacher
from ..training.runs import run_training, training_manifest
from ..util import EngineError


@dataclass
class Context:
    store: object
    cfg: dict
    home: Path
    teachers: dict = field(default_factory=dict)   # teacher_id -> teacher object (loaded on demand)
    trainer: dict = field(default_factory=lambda: {"backend": "reference", "lineage": "student-main"})


def teacher_inference(ctx: Context, payload: dict):
    teacher = ctx.teachers.get(payload["teacher_id"])
    if teacher is None:
        raise EngineError(f"teacher {payload['teacher_id']!r} is not configured")
    teacher.load()
    try:
        result = run_teacher(ctx.store, teacher, image_refs(ctx.store, payload["item_ids"]),
                             weights_sha256=getattr(teacher, "weights_sha256", None))
    finally:
        teacher.close()
    return result, [("analyse", {"item_ids": payload["item_ids"]}, f"analyse:{result['run_id']}")]


def analyse(ctx: Context, payload: dict):
    return analyse_items(ctx.store, ctx.cfg, payload["item_ids"]), []


def export_review(ctx: Context, payload: dict):
    batch = queue.export_assisted(ctx.store, ctx.cfg, ctx.home, payload.get("limit"))
    return {"batch": batch}, []


def export_exhaustive(ctx: Context, payload: dict):
    """Pick the most informative train images and ask for blind, exhaustive annotation (no model output shown)."""
    rows = ctx.store.all(
        "SELECT a.item_id, MAX(a.created_utc) AS t FROM analyses a JOIN items i ON i.item_id = a.item_id "
        "WHERE i.role = 'train' AND NOT EXISTS (SELECT 1 FROM image_flags f WHERE f.item_id = a.item_id "
        "AND f.kind = 'exhaustive') AND NOT EXISTS (SELECT 1 FROM review_tasks r WHERE r.item_id = a.item_id "
        "AND r.mode = 'blind') GROUP BY a.item_id")
    scored = []
    for r in rows:
        analysis = ctx.store.one("SELECT analysis_id FROM analyses WHERE item_id = ? ORDER BY created_utc DESC, rowid DESC "
                                 "LIMIT 1", (r["item_id"],))
        signals = [h["signals"] for h in ctx.store.all("SELECT signals FROM hypotheses WHERE analysis_id = ?",
                                                        (analysis["analysis_id"],))]
        value = sum(s["disagreement"] + s["novelty"] for s in signals)
        value += 2 * (ctx.store.scalar("SELECT COUNT(*) FROM labels WHERE item_id = ? AND source_kind IN "
                                       "('human_corrected','human_missed','human_rejected')", (r["item_id"],)) or 0)
        scored.append((-value, r["item_id"]))
    chosen = [i for _, i in sorted(scored)[:payload.get("limit", ctx.cfg["selection"]["batch_size"])]]
    queue.create_blind_tasks(ctx.store, chosen)
    batch = queue.export_blind(ctx.store, ctx.home, limit=len(chosen) or 1)
    return {"images": len(chosen), "batch": batch}, []


def fit_calibration(ctx: Context, payload: dict):
    fitted = calibration.fit_calibrations(ctx.store, ctx.cfg)
    cal_items = [r["item_id"] for r in ctx.store.all("SELECT item_id FROM items WHERE role = 'calibration'")]
    analysed = [i for i in cal_items if ctx.store.one("SELECT 1 FROM run_items WHERE item_id = ?", (i,))]
    analyse_items(ctx.store, ctx.cfg, analysed)
    return {"calibrators": len(fitted)}, [("certificates", {}, f"certificates:{ctx.store.clock.iso()}")]


def certificates(ctx: Context, payload: dict):
    teachers = {t: getattr(obj.spec, "version", "") for t, obj in ctx.teachers.items()}
    revoked = reliability.revoke_stale(ctx.store, teachers)
    proposed = reliability.propose_certificates(ctx.store, ctx.cfg, teachers)
    return {"proposed_for_human_approval": [c["cert_id"] for c in proposed], "revoked": revoked}, []


def train_candidate(ctx: Context, payload: dict):
    lineage = ctx.trainer["lineage"]
    snap = build_snapshot(ctx.store, ctx.cfg, ctx.home, "training", lineage=lineage,
                          parent_id=payload.get("parent_snapshot"))
    if not snap["items"]:
        raise EngineError("training snapshot is empty")
    parent = registry.approved_model(ctx.store)
    results = []
    for mode in payload.get("modes", ["full"]):
        if mode == "incremental" and not parent:
            continue
        manifest = training_manifest(snapshot_id=snap["snapshot_id"], backend=ctx.trainer["backend"], mode=mode,
                                     seed=ctx.cfg["training"]["seed"], lineage=lineage,
                                     parent_model_id=parent, base_weights=ctx.trainer.get("base_weights"))
        results.append(run_training(ctx.store, ctx.cfg, ctx.home, manifest))
    follow = [("evaluate_candidate", {"model_id": r["model_id"]}, f"evaluate:{r['model_id']}") for r in results]
    return {"snapshot_id": snap["snapshot_id"], "models": [r["model_id"] for r in results]}, follow


def _validation_snapshot(ctx: Context) -> str:
    snap = build_snapshot(ctx.store, ctx.cfg, ctx.home, "validation")
    if not snap["items"]:
        raise EngineError("no blind, exhaustively annotated validation images yet")
    return snap["snapshot_id"]


def evaluate_candidate(ctx: Context, payload: dict):
    result = registry.evaluate_candidate(ctx.store, ctx.cfg, ctx.home, payload["model_id"], _validation_snapshot(ctx))
    return {"model_id": payload["model_id"], "verdict": result["verdict"],
            "failed_checks": [c["check"] for c in result["checks"] if not c["passed"]]}, []


def monitor_approved(ctx: Context, payload: dict):
    from ..evaluation import evaluator
    model_id = registry.approved_model(ctx.store)
    if not model_id:
        return {"skipped": "no approved model"}, []
    report = evaluator.evaluate(ctx.store, ctx.cfg, ctx.home, model_id, _validation_snapshot(ctx))
    return {"model_id": model_id, "overall": report["overall"]}, []


HANDLERS = {"teacher_inference": teacher_inference, "analyse": analyse, "export_review": export_review,
            "export_exhaustive": export_exhaustive,
            "fit_calibration": fit_calibration, "certificates": certificates, "train_candidate": train_candidate,
            "evaluate_candidate": evaluate_candidate, "monitor_approved": monitor_approved}
