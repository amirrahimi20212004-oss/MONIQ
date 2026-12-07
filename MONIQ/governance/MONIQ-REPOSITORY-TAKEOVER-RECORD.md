# MONIQ repository takeover record

| Item | Value |
|---|---|
| Date | 2026-12-07 |
| Status | Record of an owner instruction and of the migration it authorised. Not a research approval |
| Purpose | State what the owner decided, which earlier documents it supersedes, where MONIQ stands on its roadmap, and what the migration did and did not change |
| Branch | `moniq/migration`, created from `moniq/phase-0.9-adversarial-audit` @ `2131a92` (which is `main` @ `6e68f36` plus MONIQ research documents only) |

## 1. Owner instruction (2026-12-07)

The owner instructed that the existing repository `Second-Sight` becomes **MONIQ's primary development repository**: not a new repository, not a fresh architecture, not a history rewrite. Second Sight is the predecessor project; MONIQ is the active project. The owner authorised the migration once a readiness checklist was satisfied, and kept these restrictions:

- no participant recruitment, interviews, participant testing, deployment or external research;
- no merge to the default branch, no branch deletion, no repository rename or default-branch change until the migration branch is verified (those are separate finalisation actions).

## 2. What this supersedes, and what it does not

| Earlier statement | Source | Effect of the 2026-12-07 instruction |
|---|---|---|
| "One independent MONIQ repository (monorepo) … Creating it requires the owner" | Strategic Reassessment 2.0 §3.1, §12 item 2 | **Superseded.** The owner chose this repository instead of a new one |
| "Second Sight: No dependency, no parent architecture, no shared runtime code … may be read and its ideas re-implemented" | 2.0 §3.1, §12 item 3 | **Superseded in part.** Second Sight code now lives in MONIQ's repository and may be retained or adapted. Module boundaries (§3.2) and the build order (Conversation first) are **not** changed |
| "MONIQ never edits Second Sight; consumes components only through pinned versions and adapters" | `MONIQ-INTEGRATION-ARCHITECTURE.md` (2026-12-03) | **Superseded.** That document was already replaced by 2.0 §3.1 and is kept as history |
| "No phase automatically authorises the next. Each transition requires a written owner decision" | 2.0 §10 | **Unchanged.** The takeover is not a phase transition |
| All participant-facing gates (Phase 0.5 S2 onwards, Phase 0.9 register) | Phase 0.5–0.9 documents | **Unchanged.** Every gate remains closed |

Sources: `MONIQ/research/scratchpad/roadmap-archive/` (byte-identical archive; SHA-256 values in its README).

## 3. Roadmap position (evidence-derived)

| Level | Position | Evidence |
|---|---|---|
| Roadmap of record | **Phase 0, Strategic and technical audit**, not exited | 2.0 §10 marks Phase 0 "current"; its exit needs the owner to accept or amend 2.0 and take the §12 decisions. No document in the repository records that acceptance |
| Phase 0 sub-staging | Phase 0.5 §10.1 stages: S0 owner decisions → S1 evidence synthesis → S2 critical-incident interviews → … | S1 desk scan exists (`MONIQ/research/phase-0/MONIQ-DESK-SCAN-*`), awaiting founder review. Phase 0.9 documents prepare S2; all say "awaiting founder review" and every gate is closed |
| Engineering | **No engineering phase is active.** The Conversation prototype is Phase 3, whose entry needs Phases 1 and 2 passed | 2.0 §10 Phase 3 entry criteria |
| Outstanding Phase 0 requirements | Owner accepts/amends 2.0; owner takes the §12 decisions (items 2 and 3 now answered by §1 above); founder review of the Phase 0.9 pack; resolution of the Phase 0.9 REVISE verdict | 2.0 §12; Phase 0.9 registers |

**Conflicting versions, recorded not resolved:** the Lean Validation Roadmap (T0–T5, H1–H5, Gates 1–2) was judged by the Phase 0.5 audit not to "survive as written" (verdict REVISE); Phase 0.5 §10.1 S0–S5 replaced its sequencing. Phase 0.6/0.7 deferred and removed the optional offline benchmark track S2-T. The Phase 0.8 desk scan's D1–D5 definitions are cited (revision log line 11) but the defining text is not in the repository. **Missing evidence.**

## 4. What the migration changed

Identity and organisation only. It did not start Phase 3, create `moniq_*` packages, or change any Second Sight runtime behaviour. 2.0 §3.1 says Core grows only to serve Conversation's needs, and §3.2 says "no interface is created until two concrete implementations exist". Creating empty MONIQ packages now would contradict both.

See `MONIQ/migration/` for the component map, the readiness checklist and the migration log.
