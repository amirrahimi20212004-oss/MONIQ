"""Label authority and provenance rules (SS-LEARNING-001 §3.1).

The rules answer the failure modes the research already observed: several
concordant observations from the same model are not verification (SS-004 E1,
S1), and assistant judgements are not independent annotation. Hence:

- only a registered human verifies;
- authority never increases without a human record;
- pseudo-labels are training-only and keep their authority level forever;
- a student lineage never pseudo-labels its own training data.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Optional

from .util import GovernanceError

PROPOSAL, PSEUDO, SYNTHETIC, HUMAN_VERIFIED, HUMAN_BLIND = (
    "proposal", "pseudo", "synthetic", "human_verified", "human_blind")
AUTHORITIES = (PROPOSAL, PSEUDO, SYNTHETIC, HUMAN_VERIFIED, HUMAN_BLIND)
RANK = {PROPOSAL: 0, PSEUDO: 1, SYNTHETIC: 1, HUMAN_VERIFIED: 2, HUMAN_BLIND: 3}
HUMAN = frozenset({HUMAN_VERIFIED, HUMAN_BLIND})

TRAIN, CALIBRATION, EVALUATION = "train", "calibration", "evaluation"
USES: dict[str, frozenset] = {
    PROPOSAL: frozenset(),
    PSEUDO: frozenset({TRAIN}),
    SYNTHETIC: frozenset({TRAIN}),
    HUMAN_VERIFIED: frozenset({TRAIN, CALIBRATION}),
    HUMAN_BLIND: frozenset({TRAIN, CALIBRATION, EVALUATION}),
}

# Pseudonymous reviewer ids, kept separate from the P2-B registry (P2B-...).
REVIEWER_ID = re.compile(r"^SSR-[A-HJ-NP-Z2-9]{6}$")
PLACEHOLDER_IDS = {"SSR-XXXXXX", "SSR-AAAAAA", "SSR-ABCDEF", "SSR-TESTAB", "SSR-SAMPLE"}
AUTOMATED_MARKERS = re.compile(r"claude|assistant|gpt|llm|\bbot\b|model|auto", re.I)


@dataclass(frozen=True)
class Producer:
    """Who made a label: a registered human, a model, or an approved generator."""

    kind: str                      # human | model | generator
    id: str
    version: str = ""
    family: Optional[str] = None   # model family (correlated teachers share one)
    lineage: Optional[str] = None  # student lineage for trained models
    members: tuple = field(default_factory=tuple)  # teacher ids behind a consensus

    def __post_init__(self) -> None:
        if self.kind not in ("human", "model", "generator"):
            raise GovernanceError(f"unknown producer kind {self.kind!r}")
        if self.kind == "human":
            require_valid_reviewer_id(self.id)

    def as_dict(self) -> dict:
        return {"kind": self.kind, "id": self.id, "version": self.version, "family": self.family,
                "lineage": self.lineage, "members": list(self.members)}


def require_valid_reviewer_id(reviewer_id: str) -> None:
    if AUTOMATED_MARKERS.search(reviewer_id or ""):
        raise GovernanceError(f"reviewer id {reviewer_id!r} names an automated system; only humans verify")
    if not REVIEWER_ID.match(reviewer_id or ""):
        raise GovernanceError(f"reviewer id {reviewer_id!r} is not a pseudonymous id (SSR- plus 6 of A-H J-N P-Z 2-9)")
    if reviewer_id in PLACEHOLDER_IDS or len(set(reviewer_id[4:])) == 1:
        raise GovernanceError(f"reviewer id {reviewer_id!r} is a placeholder")


def require_use(authority: str, use: str) -> None:
    if authority not in USES:
        raise GovernanceError(f"unknown authority {authority!r}")
    if use not in USES[authority]:
        raise GovernanceError(f"{authority} labels may not be used for {use}")


def require_human_verifier(producer: Producer) -> None:
    if producer.kind != "human":
        raise GovernanceError("a model cannot verify predictions (its own or another model's); only a registered human can")


def require_supersede_allowed(old_authority: str, new_authority: str) -> None:
    """A non-human record may never supersede a human one; authority only rises through humans."""
    if old_authority in HUMAN and new_authority not in HUMAN:
        raise GovernanceError(f"a {new_authority} record cannot supersede a {old_authority} record")
    if new_authority == PROPOSAL:
        raise GovernanceError("raw proposals are never stored as labels")


def require_independent_pseudo_source(source_lineages: set, student_lineage: Optional[str]) -> None:
    if student_lineage and student_lineage in source_lineages:
        raise GovernanceError(
            f"recursive ground truth: lineage {student_lineage!r} would train on its own pseudo-labels")
