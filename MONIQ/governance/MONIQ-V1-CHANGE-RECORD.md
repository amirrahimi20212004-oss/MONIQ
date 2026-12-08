# MONIQ V1 — Change record

| Item | Value |
|---|---|
| Purpose | One row per change to an existing MONIQ requirement, decision or baseline. Nothing is edited in the target document until its row says **Approved** |
| Opened | 2026-12-08, in response to `MONIQ-V1-ARCHITECTURE-PRESERVATION-DIRECTIVE-2026-12-08.md` §7 |
| Preservation rule | Earlier research (`MONIQ/research/`), audit findings and the Strategic Reassessment 2.0 are **not invalidated** by any entry here. Where V1 departs from them, the entry says so and why |

**Approval status values:** Proposed · Approved (date, by) · Rejected · Withdrawn · Implemented (commit).

**Tags on numbers:** **[EST]** engineering estimate, not measured · **[MEAS]** measured, with run reference · **[SRC]** from a cited source.

---

## CR-001 — Separate development-host limits from product limits

| Field | Content |
|---|---|
| Existing | `HARDWARE_SPECIFICATION.md` §1.1: "Model choice is limited to small/quantised models; large Whisper-class models are ruled out for live use (R-02)". `RISK_REGISTER.md` R-02 mitigation: "Small/quantised models only … offline diarisation for evaluation only" |
| Proposed | Rewrite both as **development-host** statements. Product model choice is made per target host (development, portable, wearable) by benchmark (CR-005). Remove "offline diarisation for evaluation only": live anonymous diarisation stays a core requirement (CR-002). R-02 becomes "the development host cannot run the full pipeline concurrently"; mitigation is scheduling, unloading and per-host model tiers (Stage AP-B), not reduced capability |
| Reason | Directive §Final instruction. The two statements, written by Claude on 2026-12-08, conflated a laptop's memory with the product's ceiling. That was an error |
| Consequences | No requirement changes. Architecture must specify which model tier runs on which host |
| Evidence required | None to correct the wording. Per-host feasibility needs Stage 2 benchmarks |
| Status | **Approved** 2026-12-08 by the owner. Implemented 2026-12-08 (AP-B commit) |

## CR-002 — Make the eight vision capabilities explicit core requirements

| Field | Content |
|---|---|
| Existing | `SYSTEM_REQUIREMENTS.md` v0.1. Already **M**: captions (SR-COM-01/02), anonymous diarisation (SR-COM-03/04), environmental sounds (SR-ENV-01..05), visual + haptic output (SR-HW-03, SR-UI-*), local-first (SR-PRIV-01). **Weaker than the directive:** conversational context is SR-COM-05 (**S**, keyword/name only) and SR-COM-06 (**C**, summary); prioritisation (SR-ENV-04) covers environmental events only; no requirement covers the wearable progression |
| Proposed | v0.2: (a) new **SR-CTX** group, priority **M**, defining a minimum context capability (rolling conversation memory, name/keyword detection, on-demand summary, topic/question-to-user cues as **S**); (b) new **SR-COORD** group, **M**: one coordination layer ranks speech, speaker, context and environment events together against an attention budget (2.0 P2); (c) new **SR-ARCH-01**, **M**: the architecture runs without the MacBook attached to the user; (d) new **SR-ARCH-02**, **M**: a documented, costed path from V1 hardware to a head-worn/glasses wearable |
| Reason | Directive §1 |
| Consequences | **Schedule risk.** Raising summary/context from C to M adds a local language model to an 8 GB pipeline and to Stage 2 (21 days, spanning Christmas). Estimated +3–5 working days in Stage 2 [EST]. Needs a gate (CR-008) so "M" has a measurable minimum, not an open-ended scope |
| Evidence required | Stage 2 benchmark of at least two local summarisation candidates for memory, latency and factual errors |
| Status | **Approved with qualification** 2026-12-08 by the owner. To be applied in AP-E |
| Owner qualification | All eight capabilities stay in MONIQ's **long-term vision**. Requirements are split into three tiers: **(1) Vision requirements**: what the eventual product must deliver; **(2) V1 acceptance requirements**: what must be implemented and demonstrated by 8 March 2027; **(3) Future engineering requirements**: what needs further research, optimisation or hardware. Conversational context remains a core **vision** requirement. **No particular local language model or implementation is forced into V1 before its feasibility is benchmarked.** This supersedes the "(a) SR-CTX priority M" wording above: the V1 tier for context is set in AP-E from benchmark-gated criteria |

## CR-003 — What "not dependent on the MacBook" means for the 8 March demonstrator

| Field | Content |
|---|---|
| Existing | Plan §4.1 CP-3 (portable host chosen by 17 Dec); R-06; plan §1 V1 objective ("runs untethered from mains power") |
| Proposed | Two options for the owner: **(A)** the 8 March demonstrator runs entirely on the portable host (phone or compute module) + wearable; MacBook used only for development. **(B)** the demonstrator runs on a portable host for the core path (captions, diarisation, sound alerts, haptics) and may offload context/summary to a nearby host, with the full portable path shown as measured feasibility evidence |
| Reason | Directive §3: "The final architecture must not depend on the MacBook remaining physically connected to the user" |
| Consequences | (A) is the strongest evidence but the highest schedule risk: a phone app or embedded Linux port must exist by Stage 4 (4 Feb). (B) keeps the core honest and limits risk. **Neither option permits a MacBook-tethered demo as the final result** |
| Evidence required | Stage AP-C compute comparison; Stage 2 benchmarks on the candidate portable host |
| Status | **Approved 2026-12-08: Option B.** Core features operate on portable hardware; conversational context may temporarily use a nearby computer for the 8 March demonstration. Implemented in plan §1 and D-09 |
| Owner conditions | The nearby computer **must not become a permanent product dependency**: the context interface is location-transparent and the remote path is temporary (`TECHNICAL_ARCHITECTURE.md` §6) |

## CR-004 — Glasses: investigate in V1, do not buy without approval

| Field | Content |
|---|---|
| Existing | Plan §2.2 and backlog BL-02: display glasses out of V1 (≈ £300–£800 exceeds the monthly cap) |
| Proposed | Keep glasses **purchase** out of V1 unless approved. Add glasses **evaluation** (SDK openness, audio access, display, cost, power) to Stage AP-C so the wearable path is credible (SR-ARCH-02). V1 hardware is designed so its haptic/mic module and the host protocol carry over to a glasses form factor |
| Reason | Directive §3 "Wearable: glasses hardware …"; budget rule (master directive §3) |
| Consequences | Paper evaluation only; £0 |
| Evidence required | Vendor SDK documentation, cited |
| Status | **Approved** 2026-12-08 by the owner. Implemented 2026-12-08 (AP-B commit) |

## CR-005 — Stage 1 "technology selection" becomes a benchmarked shortlist

| Field | Content |
|---|---|
| Existing | Master directive Stage 1 deliverable "Technology selection"; exit "every major component has a justification" (by 17 Dec) |
| Proposed | Stage 1 selects **hardware, runtimes and the architecture**, and a **shortlist of 2–3 candidate models per subsystem** with a benchmark protocol. **Final model choice moves to Stage 2**, after benchmarks on the development host and the candidate portable host (directive §4: "Do not choose final models before benchmarking them") |
| Reason | The two directives conflict on timing; benchmarking cannot be done before Stage 2 tooling exists |
| Consequences | M1 exit criterion is interpreted as "justified shortlist + selection rule". Stage 2 exit gains "models selected by benchmark" |
| Evidence required | Benchmark results (Stage 2) |
| Status | **Approved** 2026-12-08 by the owner. Implemented 2026-12-08 (AP-B commit) |

## CR-006 — Replace the single 30 GB storage target with staged requirements

| Field | Content |
|---|---|
| Existing | Task S0-11 "free ≥ 30 GB"; A0.2 includes "≥ 30 GB free"; S0-06 depends on S0-11; R-14 |
| Proposed | Staged storage targets (estimates below, to be replaced by measurements). **Stage 0 needs < 1 GB**, so S0-06 no longer waits for S0-11, and "≥ 30 GB" leaves A0.2. Free space is gated at Stage 2 start instead |
| Reason | Directive §5. The 30 GB figure was a round safety margin set by Claude, not derived |
| Consequences | Unblocks Stage 0 now. Moves the storage risk to 18 Dec, where it actually bites |
| Evidence required | `du -sh` of `.venv`, model store and data store after each install (logged) |
| Status | **Approved** 2026-12-08 by the owner. Implemented 2026-12-08 (AP-B commit) |

### Storage estimate [EST — every figure to be replaced by a measurement]

| Item | Estimate | Notes |
|---|---|---|
| Stage 0 venv (numpy, sounddevice) | 0.1–0.2 GB | Enough for S0-06 |
| MONIQ runtime venv without PyTorch (ONNX Runtime-based stack) | 0.3–0.8 GB | Preferred: same runtime family is available on phones and ARM Linux |
| Extra if a PyTorch-based candidate is benchmarked | +0.5–1.5 GB | Only in a separate, deletable benchmark venv |
| Homebrew build tools (ffmpeg, cmake) + native ASR build | 0.5–1.5 GB | ffmpeg pulls many libraries |
| Model store during benchmarking (several sizes per subsystem) | 2–6 GB | Kept outside the repo; removed after benchmarking; re-downloadable by recorded URL + SHA-256 |
| Public benchmark data subsets (speech, diarisation, sound events) | 2–8 GB | Can live on an external drive; only the subset in use needs to be local |
| Own test recordings (16 kHz mono 16-bit ≈ 115 MB/h) | 0.1–0.5 GB | Consent rules apply (SR-PRIV-03) |
| Headroom for macOS swap with 8 GB RAM, logs, temporary files | 5–10 GB | Heuristic, not a macOS-published figure |

| Target | Free space | When |
|---|---|---|
| **Minimum** to complete Stage 0 | ≈ 1 GB free after install | Now (10.1 GB is enough) |
| **Minimum** to start Stage 2 benchmarking (data on external drive) | ≈ 15 GB free | By 18 Dec |
| **Recommended** working storage (data local) | ≈ 25 GB free | By 18 Dec |

### Safe storage management (no unknown user files deleted)

1. Measure first: `du -sh ~/* ~/Library/* | sort -h` and System Settings → General → Storage. Nothing is deleted from that list without the owner identifying it.
2. Delete only regenerable caches with their own tools: `pip cache purge`, `brew cleanup`, emptying the Bin.
3. **Move, don't delete**, personal files to an external drive the owner already has.
4. All MONIQ data under one folder outside the repository (`~/moniq-data/` or an external drive), with `models/`, `datasets/`, `runs/` and a size report in every benchmark log.
5. Models are downloaded on demand, verified by SHA-256, and deleted after their benchmark. The manifest makes them re-downloadable.
6. No Second Sight dependencies in the MONIQ environment (directive §5; `SOFTWARE_SPECIFICATION.md` §3 rule).

## CR-007 — Cloud processing stays optional, and gated

| Field | Content |
|---|---|
| Existing | SR-PRIV-01 (on-device by default); decision D-05 open |
| Proposed | No change in direction. Add: any cloud path needs a written privacy, security, latency and cost assessment before use, and is never on the critical path of a core capability |
| Reason | Directive §3 |
| Consequences | None now |
| Evidence required | The assessment, if cloud is ever proposed |
| Status | **Approved** 2026-12-08 by the owner. Requirement text to be applied in AP-E (`SYSTEM_REQUIREMENTS.md` v0.2) |

## CR-008 — Performance gates per subsystem, with proposed vs verified columns

| Field | Content |
|---|---|
| Existing | `SYSTEM_REQUIREMENTS.md` v0.1 thresholds (all ⟨proposed⟩, mostly accuracy and latency) |
| Proposed | v0.2 adds, for each of the six subsystems: accuracy, latency, peak memory, reliability (session length, crash/restart), offline operation and resource use (CPU, energy where measurable), each with **separate "Proposed target" and "Verified result" columns**. Verified stays empty until a logged run fills it |
| Reason | Directive §6 |
| Consequences | More measurements in Stages 2 and 5; the benchmark harness must log memory and CPU |
| Evidence required | — |
| Status | **Approved** 2026-12-08 by the owner. Requirement text to be applied in AP-E (`SYSTEM_REQUIREMENTS.md` v0.2) |

---

## Index

| CR | Target documents | Status | Decision needed |
|---|---|---|---|
| CR-001 | HARDWARE_SPECIFICATION §1.1, RISK_REGISTER R-02 | Implemented | — |
| CR-002 | SYSTEM_REQUIREMENTS, MASTER_PROJECT_PLAN §2 | Approved with qualification | Apply in AP-E |
| CR-003 | MASTER_PROJECT_PLAN §1, §4.1 | Approved (Option B) | — |
| CR-004 | MASTER_PROJECT_PLAN §2.2, backlog BL-02 | Implemented | — |
| CR-005 | MASTER_PROJECT_PLAN §4, MILESTONE_REGISTER | Implemented | — |
| CR-006 | MILESTONE_REGISTER S0-06/S0-11/A0.2, RISK_REGISTER R-14 | Implemented | — |
| CR-007 | SYSTEM_REQUIREMENTS SR-PRIV-01 | Approved | Apply in AP-E |
| CR-008 | SYSTEM_REQUIREMENTS v0.2 | Approved | Apply in AP-E |
