"""Human approvals and the reviewer registry (directive §14).

Approvals are append-only records written only by an explicit human action:
the CLI asks the owner to type the confirmation phrase. The orchestrator sets
SS_LEARNING_ORCHESTRATOR in its process, and every function here refuses to
run when that variable is present, so autonomous operation can never approve
anything (pinned by tests, including a static check of the orchestrator code).
"""

from __future__ import annotations

import os
from typing import Optional

from .. import provenance as pv
from ..store import Store, new_id
from ..util import GovernanceError

ORCHESTRATOR_ENV = "SS_LEARNING_ORCHESTRATOR"
CONFIRMATION = "I APPROVE"

KINDS = {
    "new_data_source": "introduce a new data source",
    "sealed_access": "read sealed evaluation data once, for one named decision",
    "promote_model": "replace the approved model (never deploys to user-facing functionality)",
    "rollback_model": "restore the previously approved model",
    "change_thresholds": "activate a configuration that changes decision, reliability or gate thresholds",
    "enable_auto_pseudolabel": "approve one reliability certificate",
    "synthetic_data": "approve a synthetic data generator for training",
    "protocol_change": "change a research protocol",
    "external_service": "send data to an external service",
    "spend": "spend money",
}
ROLES = {"annotator", "adjudicator", "owner"}


def _refuse_autonomous() -> None:
    if os.environ.get(ORCHESTRATOR_ENV):
        raise GovernanceError("approvals and registrations are human actions; refused inside the orchestrator")


def _require_owner(store: Store, person: str) -> None:
    row = store.one("SELECT roles FROM reviewers WHERE reviewer_id = ?", (person,))
    if not row or "owner" not in row["roles"]:
        raise GovernanceError(f"{person!r} is not a registered owner")


def register_reviewer(store: Store, *, reviewer_id: str, roles: list, registered_by: str, confirmation: str) -> dict:
    _refuse_autonomous()
    if confirmation != CONFIRMATION:
        raise GovernanceError(f"type {CONFIRMATION!r} to confirm a registration")
    pv.require_valid_reviewer_id(reviewer_id)
    if not roles or not set(roles) <= ROLES:
        raise GovernanceError(f"roles must be a non-empty subset of {sorted(ROLES)}")
    has_owner = store.scalar("SELECT COUNT(*) FROM reviewers WHERE roles LIKE '%\"owner\"%'")
    if has_owner:
        _require_owner(store, registered_by)
    elif not ("owner" in roles and registered_by == reviewer_id):
        raise GovernanceError("the first registration must be the owner registering themselves")
    if store.one("SELECT 1 FROM reviewers WHERE reviewer_id = ?", (reviewer_id,)):
        raise GovernanceError(f"reviewer {reviewer_id!r} already registered")
    row = {"reviewer_id": reviewer_id, "kind": "human", "roles": sorted(roles), "registered_by": registered_by,
           "created_utc": store.clock.iso()}
    store.insert("reviewers", row)
    store.audit("reviewer_registered", {"reviewer_id": reviewer_id, "roles": sorted(roles), "by": registered_by})
    return row


def record_approval(store: Store, *, kind: str, subject: str, approver_id: str, reason: str, confirmation: str,
                    details: Optional[dict] = None) -> dict:
    _refuse_autonomous()
    if kind not in KINDS:
        raise GovernanceError(f"unknown approval kind {kind!r}; known: {sorted(KINDS)}")
    if confirmation != CONFIRMATION:
        raise GovernanceError(f"type {CONFIRMATION!r} to confirm an approval")
    if not subject or not subject.strip():
        raise GovernanceError("an approval must name its subject")
    if len((reason or "").strip()) < 10:
        raise GovernanceError("an approval needs a reason of at least 10 characters")
    pv.require_valid_reviewer_id(approver_id)
    _require_owner(store, approver_id)
    row = {"approval_id": new_id("appr"), "kind": kind, "subject": subject.strip(), "approver_id": approver_id,
           "reason": reason.strip(), "details": details or {}, "created_utc": store.clock.iso()}
    store.insert("approvals", row)
    store.audit("approval_recorded", {"approval_id": row["approval_id"], "kind": kind, "subject": subject})
    return row


def find_approval(store: Store, kind: str, subject: str) -> Optional[dict]:
    return store.one("SELECT * FROM approvals WHERE kind = ? AND subject = ? ORDER BY created_utc DESC, rowid DESC "
                     "LIMIT 1", (kind, subject))


def require_approval(store: Store, kind: str, subject: str) -> dict:
    row = find_approval(store, kind, subject)
    if not row:
        raise GovernanceError(f"needs a {kind!r} approval for {subject!r} ({KINDS.get(kind, kind)})")
    return row
