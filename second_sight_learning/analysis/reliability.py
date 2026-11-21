"""Reliability certificates: the only route to automatic pseudo-labelling.

A certificate covers one (label, room, lighting) scope for one teacher set
(teacher ids and versions). It is proposed only when, on human-verified
calibration items, the regions the router would call HIGH were correct with a
one-sided Clopper-Pearson lower bound >= target precision, with at least
`min_samples` resolved cases from at least `min_sessions` sessions.

Frames of one session are near-duplicates, so they are not independent. The
bound is therefore computed over sessions, and a session counts as correct
only if every one of its cases in the scope was correct (conservative). A proposed certificate does nothing until a
human approves it (`enable_auto_pseudolabel`). The engine may revoke a
certificate on its own (the safe direction): teacher set changed, expired, or
calibration drift beyond the limit. It can never approve one.
"""

from __future__ import annotations

import math
from collections import defaultdict
from datetime import timedelta
from typing import Optional

from .. import provenance as pv
from ..dataset.labels import resolve
from ..store import Store, new_id
from ..util import GovernanceError, parse_utc, sha256_json
from .consensus import best_match
from .decision import high_eligible


def _log_binom_pmf(i: int, n: int, p: float) -> float:
    return (math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1)
            + (i * math.log(p) if i else 0.0) + ((n - i) * math.log1p(-p) if n - i else 0.0))


def _upper_tail(k: int, n: int, p: float) -> float:
    if p <= 0.0:
        return 0.0 if k > 0 else 1.0
    if p >= 1.0:
        return 1.0
    return min(1.0, sum(math.exp(_log_binom_pmf(i, n, p)) for i in range(k, n + 1)))


def clopper_pearson_lower(k: int, n: int, confidence: float) -> float:
    """One-sided exact lower bound for a binomial proportion."""
    if n <= 0 or k <= 0:
        return 0.0
    alpha = 1.0 - confidence
    lo, hi = 0.0, k / n
    for _ in range(80):
        mid = (lo + hi) / 2.0
        if _upper_tail(k, n, mid) < alpha:
            lo = mid
        else:
            hi = mid
    return lo


def lighting_of(item: dict) -> str:
    tags = item["environment"].get("quality_tags", [])
    for tag in ("low_light", "overexposed", "motion_blur"):
        if tag in tags:
            return tag
    return "normal"


def scope_keys(label: str, item: dict) -> list:
    room = item["environment"].get("room", "unknown")
    light = lighting_of(item)
    return [(label, room, light), (label, "*", light)]


def teacher_signature(teachers: dict) -> str:
    """teachers: teacher_id -> version."""
    return sha256_json(sorted(teachers.items()))


def certificate_evidence(store: Store, cfg: dict) -> dict:
    """scope -> list of 0/1 outcomes for HIGH-eligible regions on calibration items."""
    items = {i["item_id"]: i for i in store.all("SELECT * FROM items WHERE role = 'calibration'")}
    resolved = resolve(store, list(items))
    latest = {}
    for a in store.all("SELECT * FROM analyses ORDER BY created_utc, rowid"):
        if a["item_id"] in items:
            latest[a["item_id"]] = a["analysis_id"]
    evidence: dict = defaultdict(list)
    for item_id, analysis_id in latest.items():
        entry = resolved.get(item_id, {"objects": [], "rejections": [], "exhaustive": False})
        human = [o for o in entry["objects"] if o["authority"] in pv.HUMAN and o["box"]]
        rejections = [r["box"] for r in entry["rejections"] if r["box"]]
        for h in store.all("SELECT * FROM hypotheses WHERE analysis_id = ?", (analysis_id,)):
            if h["top_label"] is None or not high_eligible(h["signals"], cfg)[0]:
                continue  # exactly the router's HIGH rule, so evidence and routing cannot drift apart
            same = best_match(h["box"], [o["box"] for o in human if o["label"] == h["top_label"]], 0.5)
            other = best_match(h["box"], [o["box"] for o in human if o["label"] != h["top_label"]], 0.5)
            if same is not None:
                outcome = 1
            elif other is not None or entry["exhaustive"] or best_match(h["box"], rejections, 0.5) is not None:
                outcome = 0
            else:
                continue
            for key in scope_keys(h["top_label"], items[item_id]):
                evidence[key].append((items[item_id]["session_id"], outcome))
    return evidence


def propose_certificates(store: Store, cfg: dict, teachers: dict) -> list:
    r = cfg["reliability"]
    signature = teacher_signature(teachers)
    proposed = []
    for (label, room, light), cases in sorted(certificate_evidence(store, cfg).items()):
        n, k = len(cases), sum(o for _, o in cases)
        by_session: dict = defaultdict(list)
        for session, outcome in cases:
            by_session[session].append(outcome)
        n_sessions = len(by_session)
        clean_sessions = sum(all(v) for v in by_session.values())
        lower = clopper_pearson_lower(clean_sessions, n_sessions, r["confidence"])
        if n < r["min_samples"] or n_sessions < r["min_sessions"] or lower < r["target_precision"]:
            continue
        cert = {"cert_id": new_id("cert"),
                "scope": {"label": label, "room": room, "lighting": light, "teacher_signature": signature,
                          "teachers": dict(sorted(teachers.items()))},
                "stats": {"cases": n, "cases_correct": k, "case_precision": k / n, "sessions": n_sessions,
                          "clean_sessions": clean_sessions, "lower_bound_sessions": lower,
                          "confidence": r["confidence"], "target": r["target_precision"]},
                "expires_utc": (store.clock.now() + timedelta(days=r["max_age_days"])).isoformat().replace("+00:00", "Z"),
                "created_utc": store.clock.iso()}
        with store.tx():
            store.insert("certificates", cert)
            store.insert("certificate_events", {"event_id": new_id("cev"), "cert_id": cert["cert_id"], "state": "proposed",
                                                "actor": "engine", "approval_id": None,
                                                "reason": "lower bound meets target", "created_utc": store.clock.iso()})
        proposed.append(cert)
    return proposed


def state(store: Store, cert_id: str) -> Optional[str]:
    return store.scalar("SELECT state FROM certificate_events WHERE cert_id = ? ORDER BY created_utc DESC, rowid DESC "
                        "LIMIT 1", (cert_id,))


def approve(store: Store, cert_id: str, approval_id: str) -> None:
    """Called only from governance.approvals after a human approval was recorded."""
    ok = store.one("SELECT * FROM approvals WHERE approval_id = ? AND kind = 'enable_auto_pseudolabel' AND subject = ?",
                   (approval_id, cert_id))
    if not ok:
        raise GovernanceError(f"certificate {cert_id} needs an enable_auto_pseudolabel approval naming it")
    if state(store, cert_id) != "proposed":
        raise GovernanceError(f"certificate {cert_id} is not in the proposed state")
    store.insert("certificate_events", {"event_id": new_id("cev"), "cert_id": cert_id, "state": "approved",
                                        "actor": ok["approver_id"], "approval_id": approval_id,
                                        "reason": ok["reason"], "created_utc": store.clock.iso()})


def revoke(store: Store, cert_id: str, reason: str, actor: str = "engine") -> None:
    if state(store, cert_id) == "revoked":
        return
    store.insert("certificate_events", {"event_id": new_id("cev"), "cert_id": cert_id, "state": "revoked",
                                        "actor": actor, "approval_id": None, "reason": reason,
                                        "created_utc": store.clock.iso()})


def revoke_stale(store: Store, teachers: dict) -> list:
    signature = teacher_signature(teachers)
    now = store.clock.now()
    revoked = []
    for cert in store.all("SELECT * FROM certificates"):
        if state(store, cert["cert_id"]) == "revoked":
            continue
        if cert["scope"]["teacher_signature"] != signature:
            revoke(store, cert["cert_id"], "teacher set or versions changed")
            revoked.append(cert["cert_id"])
        elif parse_utc(cert["expires_utc"]) <= now:
            revoke(store, cert["cert_id"], "expired")
            revoked.append(cert["cert_id"])
    return revoked


class CertificateIndex:
    """Approved, unexpired certificates for the current teacher set."""

    def __init__(self, store: Store, teachers: dict) -> None:
        signature = teacher_signature(teachers)
        now = store.clock.now()
        self.by_scope: dict = {}
        for cert in store.all("SELECT * FROM certificates ORDER BY created_utc, rowid"):
            if (state(store, cert["cert_id"]) == "approved" and cert["scope"]["teacher_signature"] == signature
                    and parse_utc(cert["expires_utc"]) > now):
                sc = cert["scope"]
                self.by_scope[(sc["label"], sc["room"], sc["lighting"])] = cert

    def lookup(self, label: Optional[str], item: dict) -> Optional[dict]:
        if label is None:
            return None
        for key in scope_keys(label, item):
            if key in self.by_scope:
                return self.by_scope[key]
        return None
