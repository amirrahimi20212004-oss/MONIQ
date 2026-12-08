# MONIQ V1 — Technical architecture

| Item | Value |
|---|---|
| Version | 0.0 (2026-12-08) |
| Status | **Not started.** Stage 1 deliverable (M1, due 2026-12-17) |

## Inputs for Stage 1 (read, do not copy)

| Input | Location |
|---|---|
| Module boundaries Core / Conversation / Hearing / Eval and their contracts | `MONIQ/research/scratchpad/roadmap-archive/MONIQ-STRATEGIC-REASSESSMENT-2.0.md` §3.2 |
| Observation record and freshness concepts from Second Sight (ADAPT into `moniq_core`) | `MONIQ/migration/SECOND-SIGHT-COMPONENT-MAP.md` §1 |
| Evaluation infrastructure (ADAPT into `moniq_eval`) | `second_sight_lab/manifest.py`, `splits.py`, `stats.py` |
| Requirements | `SYSTEM_REQUIREMENTS.md` v0.1 |
| Hardware options | `HARDWARE_SPECIFICATION.md` §2 |

## What Stage 1 must produce here

1. System context and block diagram (wearable, link, host, display).
2. Data flow with timing budget per stage (to meet SR-COM-02 and SR-ENV-03).
3. Deployment view: which process runs on which device.
4. Interfaces: audio frame format, event message schema (MCU ↔ host), notification schema.
5. Failure and degraded-state model (SR-UI-02).
6. Decisions with justification and rejected alternatives, one row per major component.
