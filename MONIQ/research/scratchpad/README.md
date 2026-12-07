# MONIQ research scratchpad

| Item | Value |
|---|---|
| Established | 2026-12-06 |
| Branch | `moniq/research-document-handover` |
| Status | Working area. Nothing here is approved |
| Current MONIQ verdict | **REVISE.** Publishing working documents here does not authorise participant research or change any research-stage restriction |

## Purpose

This is the permanent working-document area for MONIQ research.

Scratchpads are version-controlled. They must be published to this repository, not left only in temporary local storage. Every future audit, reconciliation, review, research plan and working decision register should be saved here.

## What this folder is not

- **Not independent validation.** AI-generated work is not independent human validation, however many AI documents agree with each other.
- **Not approval.** A scratchpad document is not an approved research protocol.
- **Not legal advice.**
- **Not authorisation** to contact participants, organisations, advisers or regulators, or to run any pre-test, pilot or interview.

A document moves into a formal documentation area (for example `MONIQ/research/phase-0/`) only after explicit authorisation.

## Layout

| Path | Use |
|---|---|
| `audits/` | Audits, reviews, challenges and reconciliations of published documents |
| `decisions/` | Working decision registers and records of founder decisions |
| `future-work/` | Research plans, proposals and drafts for later stages |
| `roadmap-archive/` | Byte-identical copies of the 2026-12-03 to 2026-12-06 roadmap and Phase 0 planning documents that had existed only in temporary storage (see its README) |
| Top level | Documents published before this structure existed, and this README |

## Required header for every document

Each document must state:

1. **Date.**
2. **Status** (for example: draft, for founder review, superseded).
3. **Purpose.**
4. **Source documents**, with paths.
5. **Relevant Git commit** of the sources it was based on.

## Required evidence labelling

Every document must keep these categories distinct:

| Label | Meaning |
|---|---|
| Verified fact | Checked against a primary source, with its location |
| Source-derived claim | Stated by a source but not independently checked |
| AI analysis | Reasoning or inference by an AI system |
| Proposal | A suggested course of action, not adopted |
| Founder decision | A choice the founder has recorded in writing |
| Unresolved question | Cannot be settled from the available evidence |

## Working rules for future MONIQ work

1. Read the relevant published documents from GitHub before starting.
2. Save substantial working outputs directly into this scratchpad directory.
3. Preserve previous versions through Git history.
4. Never silently overwrite an earlier audit or decision register. Add a new version instead.
5. Give new documents descriptive filenames, and increment versions where appropriate (for example `-v2`).
6. Update the index below when adding substantial new documents.
7. After publication, report the exact branch, commit, file path and GitHub URL.

## Index

| Document | Date | Status | Purpose | Sources (commit) |
|---|---|---|---|---|
| [`MONIQ-PHASE-0.9-RECONCILED-FOUNDER-DECISION-REGISTER.md`](MONIQ-PHASE-0.9-RECONCILED-FOUNDER-DECISION-REGISTER.md) | 2026-12-06 | For founder review. Not approved | Reconciles findings R01–R63 and NI-1 to NI-9; founder decisions; legal and methodological questions; research-stage gates | The nine documents in `MONIQ/research/phase-0/` at `6cb574a11c03d86725bc563e86015d6ba5779c88` |
| [`audits/MONIQ-PHASE-0.9-PASS-1-PRETEST-BLOCKER-AUDIT.md`](audits/MONIQ-PHASE-0.9-PASS-1-PRETEST-BLOCKER-AUDIT.md) | 2026-12-06 | For founder review. Not approved. Pass 1 only | Records ChatGPT's preliminary dispositions of the 15 pre-test findings and audits each against the source documents and primary legal text | The nine documents in `MONIQ/research/phase-0/` and the reconciled register, at `d2042f3cec061b705e8800c7a9a9bd5455d2ae94` |
| [`audits/MONIQ-PHASE-0.9-PASS-2-FULL-64-FINDING-AUDIT.md`](audits/MONIQ-PHASE-0.9-PASS-2-FULL-64-FINDING-AUDIT.md) | 2026-12-06 | For founder review. Not approved | Audits all 64 active findings in the reconciled register, plus merged and withdrawn items; proposes 8 new findings and a revised count of 70 | The nine documents in `MONIQ/research/phase-0/`, the reconciled register and the corrected Pass 1 audit, at `c501f7647e9a60f4438a0808b59c8fc5f1b8bf64` |
| [`decisions/MONIQ-PHASE-0.9-FOUNDER-REVIEW-AND-DECISION-PACK.md`](decisions/MONIQ-PHASE-0.9-FOUNDER-REVIEW-AND-DECISION-PACK.md) | 2026-12-06 | Decision support, for founder review. No decisions made | Reconciles both audits with the register; challenges R03, R06, R07, M1 and M7; sets out founder decisions, accept/reject items, advice questions and provisional counts | The nine documents, the reconciled register, Pass 1 (corrected) and Pass 2, at `cb954d7459f9912c4fcab209a3e34c7211f24205` |

Note: the register above predates this README. Its header records date, sources and commit, but not a separate "Status" field; its status is given here instead. It is published byte-for-byte unchanged.
