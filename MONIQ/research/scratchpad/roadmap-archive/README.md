# MONIQ roadmap archive (2026-12-03 to 2026-12-06 session documents)

| Item | Value |
|---|---|
| Date archived | 2026-12-07 |
| Status | **Historical record. Not approved.** These are AI-authored planning documents. None records a written owner decision |
| Purpose | Preserve the MONIQ roadmap and Phase 0 planning documents that existed only in temporary session storage, so the roadmap can be cited from the repository |
| Archived by | Repository takeover migration (`moniq/migration`), checklist item B4 |

## Why this folder exists

Before 2026-12-07 these documents existed only in a temporary local scratchpad outside Git. Other Phase 0 documents cite them (for example the decision memo and the Phase 0.9 registers), but the documents themselves were never committed. This scratchpad's `README.md` requires scratchpads to be "published to this repository, not left only in temporary local storage".

The files are copied **byte for byte**. Nothing was edited, corrected or reformatted, including statements that later documents supersede. Verify with:

```bash
cd MONIQ/research/scratchpad/roadmap-archive && sha256sum MONIQ-*.md
```

## Contents

"Local mtime" is the modification time of the local copy when it was archived (container clock, UTC). It is not an authoring date. Authoring dates are stated inside each document.

| File | Local mtime | Lines | SHA-256 |
|---|---|---|---|
| `MONIQ-HEARING-INTEGRATION-RESEARCH.md` | 2026-12-03 01:00 | 161 | `7fa8d5b8e215e861ca5768edc24a7a4d71aded2d33676d50d3f89008cdbec4b2` |
| `MONIQ-INDEPENDENT-STRATEGIC-REASSESSMENT.md` | 2026-12-03 01:22 | 548 | `f0aafa119f783d671b6a81b46508c8f645926275a2154d34cc29d4bc3889316b` |
| `MONIQ-INTEGRATION-ARCHITECTURE.md` | 2026-12-03 00:57 | 168 | `92aa6e67b298264c223546b3f7534cf49e1448f87f7b044fa0592998fd476781` |
| `MONIQ-LEAN-VALIDATION-ROADMAP.md` | 2026-12-03 03:40 | 453 | `b94f8d08c5cc453b12a6e19c931a051427f715746b4f8fef091bb21b2c179b64` |
| `MONIQ-PHASE-0.9-ADVERSARIAL-REVIEW.md` | 2026-12-06 17:11 | 446 | `d971e05f4019cbf1139d6c05b069f0bd96b9922afd18d2e0d7c87c65362a543f` |
| `MONIQ-PHASE0-SECOND-SIGHT-AUDIT.md` | 2026-12-03 00:56 | 124 | `29864869761aaa8fce0f90e991600f270cb811f2dc38876b035d4997b63ca163` |
| `MONIQ-PHASE0.5-PRE-EXECUTION-AUDIT.md` | 2026-12-06 10:32 | 495 | `081e7d94be3d34aa6dc5bf6aae70680208648f1bee29dcf0c915395f935fdaf9` |
| `MONIQ-PHASE0.6-RESEARCH-READINESS.md` | 2026-12-06 10:54 | 651 | `aefaea7f2b63f3f414e6c0625df0f3dba742fcd7c0cc426cd168c2985fc31e5c` |
| `MONIQ-PHASE0.7-ADVERSARIAL-AUDIT.md` | 2026-12-06 15:03 | 547 | `85d6ee465c90ece2a965d6c728e153c5d74ba03f4359bc7c4c40748b722cad1a` |
| `MONIQ-REVIEW-OF-PHASE0.7.md` | 2026-12-06 15:30 | 356 | `6b89c226f1c874e455388c05d235f02ae7cae4a23b26331ec99866afed575fe2` |
| `MONIQ-STRATEGIC-REASSESSMENT-2.0.md` | 2026-12-03 02:32 | 548 | `9fb7e5f5ee636398ce52da74174deb8ea3a831b57cbc3afa39d72074edb15b3a` |

## Which document is the roadmap

| Role | Document | Note |
|---|---|---|
| **Roadmap of record** | `MONIQ-STRATEGIC-REASSESSMENT-2.0.md` §10 (Phases 0–5, later S/V/H/C+) and §12 (owner approvals) | "No phase automatically authorises the next." Phase 0 is marked current |
| Validation detail | `MONIQ-LEAN-VALIDATION-ROADMAP.md` (T0–T5, H1–H5, Gates 1–2; §6.1 maps to the 2.0 phases) | "PLANNING ONLY. AWAITING OWNER REVIEW." |
| Revision of the validation detail | `MONIQ-PHASE0.5-PRE-EXECUTION-AUDIT.md` §10.1 (stages S0–S5) | Verdict REVISE; the Lean roadmap "does not survive as written" |
| Later refinements | Phase 0.6, 0.7, Review of 0.7, Phase 0.9 documents (here and in `../` and `../../phase-0/`) | Refine stage S1–S2 preparation; every gate remains closed |
| Superseded by owner decision | `MONIQ-STRATEGIC-REASSESSMENT-2.0.md` §3.1 "Repository" and "Second Sight" rows; `MONIQ-INTEGRATION-ARCHITECTURE.md` ("MONIQ never edits Second Sight") | Superseded on 2026-12-07 by the owner's instruction to make the Second Sight repository MONIQ's primary repository. See `../../../governance/MONIQ-REPOSITORY-TAKEOVER-RECORD.md` |

## Not included

- `MONIQ-PHASE-0.9-CONSOLIDATED-RECONCILIATION-REGISTER.md` remains an untracked local file. It was produced under an explicit "do not commit" instruction, and publishing it needs a separate owner decision.
- `docs/IVP-001-PHASE-1-REPORT.md` remains untracked under a standing owner instruction.
- Ten documents in the same local folder were already in the repository with identical SHA-256 values, so they are not duplicated here.
