"""Model registry, gated evaluation, sealed access, promotion and rollback.

States (append-only events): candidate -> evaluated -> rejected | awaiting_approval
-> approved; an approved model becomes `retired` when replaced (kept for
rollback) or `rolled_back`. Promotion and rollback need a human approval and
refuse to run inside the orchestrator. There is no deployment path: approving
a model never changes the Second Sight runtime (directive §14).
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Optional

from second_sight_lab.splits import HOLDOUT, AccessLog

from ..evaluation import evaluator, gates
from ..store import Store, new_id
from ..util import GovernanceError, EngineError
from .approvals import ORCHESTRATOR_ENV, require_approval

SEALED_DATASET = "ss-learning-sealed"


def state(store: Store, model_id: str) -> Optional[str]:
    return store.scalar("SELECT state FROM model_events WHERE model_id = ? ORDER BY created_utc DESC, rowid DESC LIMIT 1",
                        (model_id,))


def _event(store: Store, model_id: str, new_state: str, actor: str, details: dict, approval_id: Optional[str] = None):
    store.insert("model_events", {"event_id": new_id("mev"), "model_id": model_id, "state": new_state, "actor": actor,
                                  "approval_id": approval_id, "details": details, "created_utc": store.clock.iso()})


def approved_model(store: Store) -> Optional[str]:
    for row in store.all("SELECT DISTINCT model_id FROM model_events"):
        if state(store, row["model_id"]) == "approved":
            return row["model_id"]
    return None


def evaluate_candidate(store: Store, cfg: dict, home: Path, model_id: str, snapshot_id: str) -> dict:
    """Score candidate and approved model on the same validation snapshot, apply gates, record the verdict."""
    if state(store, model_id) != "candidate":
        raise GovernanceError(f"model {model_id} is {state(store, model_id)!r}, not a candidate")
    report = evaluator.evaluate(store, cfg, home, model_id, snapshot_id)
    baseline_id = approved_model(store)
    baseline = evaluator.evaluate(store, cfg, home, baseline_id, snapshot_id) if baseline_id else None
    decision = gates.compare(report, baseline, cfg)
    with store.tx():
        _event(store, model_id, "evaluated", "engine", {"eval_id": report["eval_id"], "baseline": baseline_id})
        _event(store, model_id, decision["verdict"], "engine",
               {"eval_id": report["eval_id"], "baseline_eval_id": baseline["eval_id"] if baseline else None,
                "checks": decision["checks"]})
    return {"model_id": model_id, "baseline_id": baseline_id, **decision, "candidate": report, "baseline": baseline}


def open_sealed(store: Store, home: Path, decision_id: str, reason: str) -> dict:
    """Log one sealed read for one approved decision (AccessLog allows it once per decision)."""
    if os.environ.get(ORCHESTRATOR_ENV):
        raise GovernanceError("sealed evaluation is never opened by the orchestrator")
    require_approval(store, "sealed_access", decision_id)
    log = AccessLog(Path(home) / "access_log.jsonl")
    entry = log.request(dataset=SEALED_DATASET, split=HOLDOUT, purpose="holdout_final", run_id=new_id("sealed"),
                        decision_id=decision_id, reason=reason)
    store.audit("sealed_access", entry)
    return entry


def promote(store: Store, model_id: str) -> dict:
    if os.environ.get(ORCHESTRATOR_ENV):
        raise GovernanceError("promotion is a human action; refused inside the orchestrator")
    if state(store, model_id) != "awaiting_approval":
        raise GovernanceError(f"model {model_id} is {state(store, model_id)!r}; only gated candidates can be promoted")
    approval = require_approval(store, "promote_model", model_id)
    current = approved_model(store)
    with store.tx():
        if current:
            _event(store, current, "retired", approval["approver_id"], {"replaced_by": model_id}, approval["approval_id"])
        _event(store, model_id, "approved", approval["approver_id"], {"replaces": current}, approval["approval_id"])
    return {"approved": model_id, "previous": current, "approval_id": approval["approval_id"],
            "note": "registry only: the Second Sight runtime is unchanged"}


def rollback(store: Store) -> dict:
    if os.environ.get(ORCHESTRATOR_ENV):
        raise GovernanceError("rollback is a human action; refused inside the orchestrator")
    current = approved_model(store)
    if not current:
        raise EngineError("no approved model to roll back")
    approval = require_approval(store, "rollback_model", current)
    previous = store.one("SELECT model_id FROM model_events WHERE state = 'retired' AND "
                         "json_extract(details, '$.replaced_by') = ? ORDER BY created_utc DESC, rowid DESC LIMIT 1",
                         (current,))
    if not previous:
        raise EngineError(f"{current} has no previously approved model to restore")
    with store.tx():
        _event(store, current, "rolled_back", approval["approver_id"], {"restored": previous["model_id"]},
               approval["approval_id"])
        _event(store, previous["model_id"], "approved", approval["approver_id"], {"restored_from": current},
               approval["approval_id"])
    return {"approved": previous["model_id"], "rolled_back": current}


def history(store: Store) -> list:
    out = []
    for m in store.all("SELECT * FROM models ORDER BY created_utc, rowid"):
        events = store.all("SELECT state, actor, created_utc FROM model_events WHERE model_id = ? ORDER BY created_utc, rowid",
                           (m["model_id"],))
        out.append({"model_id": m["model_id"], "lineage": m["lineage_id"], "parent": m["parent_model_id"],
                    "kind": m["kind"], "state": events[-1]["state"] if events else None, "events": events,
                    "details": m["details"]})
    return out


def report_json(store: Store, eval_id: str) -> dict:
    row = store.one("SELECT report_path FROM evaluations WHERE eval_id = ?", (eval_id,))
    return json.loads(Path(row["report_path"]).read_text())
