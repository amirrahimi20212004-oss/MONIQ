"""Event triggers. Each returns jobs to enqueue; every evaluation is logged.

- new data: train/calibration items not yet processed by a configured teacher
- review: enough pending review tasks and no batch awaiting a human
- calibration: new human labels on calibration items since the last fit
- training: enough new verified human labels on train items since the last candidate
- discoveries: many new unknown-object discoveries (prioritised for review)
- disagreement: recent mean disagreement rose against the earlier baseline (refit calibration)
- candidates: models in the candidate state are evaluated
- schedule: the approved model is re-measured after the evaluation interval
Idempotency keys make repeated firing harmless.
"""

from __future__ import annotations

from ..util import parse_utc



def evaluate(store, cfg: dict, teachers: list, chunk: int = 64) -> list:
    o, t = cfg["orchestrator"], cfg["training"]
    jobs, log = [], []

    for teacher_id in teachers:
        todo = [r["item_id"] for r in store.all(
            "SELECT i.item_id FROM items i WHERE i.role IN ('train','calibration') AND NOT EXISTS ("
            "SELECT 1 FROM run_items ri JOIN teacher_runs r ON r.run_id = ri.run_id "
            "WHERE ri.item_id = i.item_id AND r.teacher_id = ?) ORDER BY i.ingested_utc, i.rowid", (teacher_id,))]
        for k in range(0, len(todo), chunk):
            part = todo[k:k + chunk]
            jobs.append(("teacher_inference", {"teacher_id": teacher_id, "item_ids": part},
                         f"infer:{teacher_id}:{part[0]}:{part[-1]}:{len(part)}"))
        log.append(("new_data", bool(todo), {"teacher": teacher_id, "items": len(todo)}))

    pending = store.scalar("SELECT COUNT(*) FROM review_tasks WHERE state = 'pending' AND mode = 'assisted'") or 0
    waiting = store.scalar("SELECT COUNT(*) FROM review_tasks WHERE state = 'exported'") or 0
    last_batch = store.scalar("SELECT MAX(created_utc) FROM review_batches WHERE mode = 'assisted'")
    last_analysis = store.scalar("SELECT MAX(created_utc) FROM analyses")
    stalled = bool(last_batch and last_analysis and last_analysis <= last_batch)  # queue no longer growing
    fire = review_fired = waiting == 0 and pending > 0 and (pending >= cfg["selection"]["batch_size"] or stalled)
    if fire:
        jobs.append(("export_review", {}, f"review:{pending}:{last_batch}"))
    log.append(("review", fire, {"pending": pending, "awaiting_human": waiting, "queue_stalled": stalled}))

    # exhaustive (blind) annotation of the most valuable train images: the default training policy admits only these
    blind_open = store.scalar("SELECT COUNT(*) FROM review_tasks WHERE mode = 'blind' AND state IN ('pending','exported')") or 0
    candidates = store.scalar(
        "SELECT COUNT(DISTINCT a.item_id) FROM analyses a JOIN items i ON i.item_id = a.item_id WHERE i.role = 'train' "
        "AND NOT EXISTS (SELECT 1 FROM image_flags f WHERE f.item_id = a.item_id AND f.kind = 'exhaustive') "
        "AND NOT EXISTS (SELECT 1 FROM review_tasks r WHERE r.item_id = a.item_id AND r.mode = 'blind')") or 0
    fire = blind_open == 0 and candidates >= 10
    if fire:
        jobs.append(("export_exhaustive", {}, f"exhaustive:{candidates}:{store.scalar('SELECT COUNT(*) FROM review_batches')}"))
    log.append(("exhaustive_annotation", fire, {"candidate_images": candidates, "open_blind_tasks": blind_open}))

    last_fit = store.scalar("SELECT MAX(created_utc) FROM calibrations")
    new_cal = store.scalar("SELECT COUNT(*) FROM labels l JOIN items i ON i.item_id = l.item_id WHERE i.role = 'calibration' "
                           "AND l.authority IN ('human_verified','human_blind')" + (" AND l.created_utc > ?" if last_fit else ""),
                           (last_fit,) if last_fit else ()) or 0
    fire = new_cal >= cfg["calibration"]["min_samples_pooled"]
    if fire:
        jobs.append(("fit_calibration", {}, f"calibrate:{new_cal}:{last_fit}"))
    log.append(("calibration", fire, {"new_human_labels": new_cal}))

    last_model = store.scalar("SELECT MAX(created_utc) FROM models")
    new_train = store.scalar("SELECT COUNT(*) FROM labels l JOIN items i ON i.item_id = l.item_id WHERE i.role = 'train' "
                             "AND l.authority IN ('human_verified','human_blind')" + (" AND l.created_utc > ?" if last_model else ""),
                             (last_model,) if last_model else ()) or 0
    fire = new_train >= t["min_new_verified_labels"]
    if fire:
        jobs.append(("train_candidate", {"modes": ["full", "incremental"]}, f"train:{new_train}:{last_model}"))
    log.append(("training", fire, {"new_verified_labels": new_train, "threshold": t["min_new_verified_labels"]}))

    discoveries = store.scalar(
        "SELECT COUNT(*) FROM decisions WHERE action = 'discovery'" + (" AND created_utc > ?" if last_model else ""),
        (last_model,) if last_model else ()) or 0
    log.append(("discoveries", discoveries >= o["unknown_discovery_trigger"], {"unknown_discoveries": discoveries}))
    if discoveries >= o["unknown_discovery_trigger"] and waiting == 0 and pending and not review_fired:
        jobs.append(("export_review", {}, f"review-discoveries:{discoveries // o['unknown_discovery_trigger']}"))

    rows = store.all("SELECT signals FROM hypotheses ORDER BY created_utc DESC, rowid DESC LIMIT 400")
    if len(rows) >= 200:
        recent = sum(r["signals"]["disagreement"] for r in rows[:200]) / 200
        earlier = sum(r["signals"]["disagreement"] for r in rows[200:]) / len(rows[200:])
        fire = recent - earlier >= o["disagreement_increase_trigger"]
        if fire:
            jobs.append(("fit_calibration", {}, f"disagreement:{rows[0]['signals']['disagreement']}:{len(rows)}"))
        log.append(("disagreement", fire, {"recent": round(recent, 4), "earlier": round(earlier, 4)}))

    for m in store.all("SELECT model_id FROM models"):
        state = store.scalar("SELECT state FROM model_events WHERE model_id = ? ORDER BY created_utc DESC, rowid DESC "
                             "LIMIT 1", (m["model_id"],))
        if state == "candidate":
            jobs.append(("evaluate_candidate", {"model_id": m["model_id"]}, f"evaluate:{m['model_id']}"))

    approved = [m["model_id"] for m in store.all("SELECT DISTINCT model_id FROM model_events WHERE state = 'approved'")]
    if approved:
        last_eval = store.scalar("SELECT MAX(created_utc) FROM evaluations")
        due = last_eval is None or (store.clock.now() - parse_utc(last_eval)).total_seconds() >= \
            o["evaluation_interval_hours"] * 3600
        if due:
            jobs.append(("monitor_approved", {}, f"monitor:{store.clock.iso()[:10]}"))
        log.append(("schedule", due, {"last_evaluation": last_eval}))

    now = store.clock.iso()
    with store.tx():
        for name, fired, detail in log:
            store.insert("trigger_log", {"trigger": name, "fired": int(bool(fired)), "detail": detail, "created_utc": now})
    return jobs
