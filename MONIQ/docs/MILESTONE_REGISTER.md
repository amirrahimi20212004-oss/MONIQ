# MONIQ V1 — Milestone and task register

Baseline dates: `MASTER_PROJECT_PLAN.md` §4. A milestone is **Complete** only when every acceptance criterion has evidence listed here. Code written ≠ complete.

Status values: Not started · In progress · Partially complete · Complete (verified) · Failed / Blocked.

## 1. Master milestone register

| ID | Stage | Milestone | Planned finish | Forecast finish | Actual finish | Status | Evidence |
|---|---|---|---|---|---|---|---|
| M0 | 0 | Project initialisation | 2026-12-10 | 2026-12-10 | — | In progress | §3 below |
| M1 | 1 | Research and system architecture; scope frozen; justified model **shortlist** (CR-005) | 2026-12-17 | 2026-12-17 | — | Not started | — |
| M2 | 2 | Software intelligence engine demonstrable; **models selected by benchmark** (CR-005) | 2027-01-07 | 2027-01-07 | — | Not started | — |
| M3 | 3 | Hardware integrated with software | 2027-01-21 | 2027-01-21 | — | Not started | — |
| M4 | 4 | Wearable demonstrator | 2027-02-04 | 2027-02-04 | — | Not started | — |
| M5 | 5 | Testing and validation results | 2027-02-18 | 2027-02-18 | — | Not started | — |
| M6 | 6 | Commercial and technical assessment; final demo | 2027-03-08 | 2027-03-08 | — | Not started | — |

### Intermediate checkpoints (dependencies from `MASTER_PROJECT_PLAN.md` §4.1)

| ID | Checkpoint | Planned | Status |
|---|---|---|---|
| CP-1 | MacBook spec known | 2026-12-10 | **Met** 2026-12-08: M2, 8 GB, 10.1 GB free (`HARDWARE_SPECIFICATION.md` §1.1) |
| CP-2 | First hardware order placed (approved) | 2026-12-18 | Not started |
| CP-3 | Portable compute host chosen | 2026-12-17 | **D-11 option A: phone-first hybrid conditionally selected as the working direction. Actual phone / transport and G-1…G-6 implementation evidence remain open — not accepted as met.** |
| CP-4 | Stage 5 participant decision (D-02) | 2026-12-17 | Not started |
| CP-5 | Fixed speech/sound test sets recorded | 2026-12-24 | Not started |
| CP-6 | Christmas availability confirmed (D-07) | 2026-12-11 | Not started |

## 2. Stage 0 acceptance criteria

| # | Criterion (directive §4) | How it is verified | Status | Evidence |
|---|---|---|---|---|
| A0.1 | Repository exists | Remote reachable; tracking docs committed and pushed | **Met** (2026-12-08) | `amirrahimi20212004-oss/MONIQ`, branch `claude/brave-galileo-6dguw0`; `MONIQ/docs/` |
| A0.2 | Development environment works | On the **owner's MacBook**: `tools/moniq_env_check.py` report recorded; venv created; `tools/moniq_mic_check.py` verdict OK and playback heard; `python -m unittest tests.test_moniq_env_check tests.test_moniq_mic_check` passes | **Partially met**: report and owner playback check recorded 12-08 | Owner reports crisp built-in mic playback. MONIQ virtual environment, scripted verdict and local test output remain outstanding. |
| A0.3 | Equipment inventory documented | `HARDWARE_SPECIFICATION.md` §1 filled by the owner from the physical workshop | **Partially met** | Two iPhones, MacBook and a USB-C mic reported. The 15 Pro Max iOS version, storage and battery condition are recorded. Remaining workshop equipment details are pending. |
| A0.4 | Initial technical requirements written | `SYSTEM_REQUIREMENTS.md` v0.1 exists, every requirement has an ID, source and verification method; owner has reviewed it | Partially met | Draft v0.1 written 2026-12-08; owner review pending |

## 3. Task register — current stage (Stage 0)

Owner = who must do it. "Claude" tasks are done in the repository; "Owner" tasks need the physical world or a decision.

| ID | Task | Owner | Depends on | Due | Est. | Status | Notes / evidence |
|---|---|---|---|---|---|---|---|
| S0-01 | Record the directive verbatim; create `MONIQ/docs/` tracking set | Claude | — | 12-09 | 2 h | **Done** 12-08 | `MONIQ/governance/MONIQ-V1-MASTER-DIRECTIVE-2026-12-08.md`; `MONIQ/docs/*.md` |
| S0-02 | Review existing repository and reconcile with directive | Claude | — | 12-09 | 1 h | **Done** 12-08 | `MASTER_PROJECT_PLAN.md` §3 |
| S0-03 | Run `tools/moniq_env_check.py` on the MacBook and commit the report into `HARDWARE_SPECIFICATION.md` §1.1 | Owner | S0-04 | 12-09 | 0.5 h | **Done** 12-08 | Report in `HARDWARE_SPECIFICATION.md` §1.1 |
| S0-04 | Write the MacBook environment check tool (stdlib only, no serials/usernames in output) with tests | Claude | — | 12-09 | 1.5 h | **Done** 12-08 | `tools/moniq_env_check.py`; `tests/test_moniq_env_check.py` |
| S0-05 | Physical equipment inventory (microcontrollers, mics, haptics, batteries, test equipment, 3D printer?) | Owner | — | 12-10 | 2–3 h | In progress | Two iPhone models and the wireless mic with USB-C receiver are recorded in `HARDWARE_SPECIFICATION.md` §1.2–1.4. The 15 Pro Max inventory (G-1) is complete. Record remaining workshop equipment. |
| S0-06 | MacBook dev setup: `.venv` with **MONIQ packages only** (numpy, sounddevice; not the Second Sight `requirements.txt`), VS Code interpreter, microphone permission, `tools/moniq_mic_check.py` verdict OK + playback heard | Owner (Claude guides) | S0-12 | 12-10 | 1 h | In progress | Owner reports crisp playback from the built-in mic. Pending scripted verdict and environment evidence in `DEVELOPMENT_LOG.md`. |
| S0-07 | Write baseline system requirements v0.1 | Claude | — | 12-10 | 2 h | **Done (draft)** 12-08 | `SYSTEM_REQUIREMENTS.md` |
| S0-08 | Owner review of `SYSTEM_REQUIREMENTS.md` v0.1 and decisions D-01, D-04, D-06, D-07, D-08 | Owner | S0-07 | 12-10 | 1 h | Not started | Record answers in `MASTER_PROJECT_PLAN.md` §7 |
| S0-09 | Initial risk register | Claude | — | 12-10 | 1 h | **Done** 12-08 | `RISK_REGISTER.md` |
| S0-11 | Free disk space on the MacBook for Stage 2: **≈ 15 GB minimum / ≈ 25 GB recommended** (CR-006; measure first, remove only regenerable caches, move rather than delete; no purchase without approval). **No longer blocks Stage 0** | Owner | — | **12-17** | 0.5–1 h | **Minimum met** 12-08 | `df -H .` showed about 23 GB available at entry and 22 GB after the Zipformer pilot. Recheck before larger downloads. |
| S0-12 | Write `tools/moniq_mic_check.py` (record, level in dBFS, silence/clipping verdict, playback) with tests | Claude | — | 12-09 | 1 h | **Done** 12-08 | `tests/test_moniq_mic_check.py` 5/5 pass (container, synthetic signals only) |
| S0-10 | Stage 0 exit review: verify A0.1–A0.4, issue notification | Claude | S0-05, S0-06, S0-08 | 12-10 | 0.5 h | Not started | — |

**Stage 0 progress:** 7 of 12 tasks done; acceptance criteria 1 of 4 met, 3 partial (A0.2: environment check pending, A0.3: inventory started, A0.4: draft awaiting review). Remaining tasks are owner-side.

## 3a. Architecture-preservation work packages (directive of 2026-12-08)

Source: `MONIQ/governance/MONIQ-V1-ARCHITECTURE-PRESERVATION-DIRECTIVE-2026-12-08.md`. Changes it causes: `MONIQ/governance/MONIQ-V1-CHANGE-RECORD.md`. Each package stops for owner review before the next starts. AP-B to AP-E are Stage 1 content (11–17 Dec); AP-F is Stage 2.

| ID | Work package | Output | Planned | Status | Evidence |
|---|---|---|---|---|---|
| AP-A | Record directive; change record CR-001..008; storage reassessment | Governance files | 12-08 | **Complete** 12-08 | Governance files; owner approved CR-001..008 and D-09 (Option B) 12-08 |
| AP-B | Six-layer modular architecture; coordination layer; scheduling, streaming, quantisation, shared front end, model unloading | `TECHNICAL_ARCHITECTURE.md` | 12-11 → 12-12 | **Complete** 12-08 (logical architecture v0.1; freezes at M1 with AP-C..E) | `TECHNICAL_ARCHITECTURE.md` v0.1; `tools/moniq_trace_check.py` exit 0 (30/30 requirements traced); 20 unit tests pass (container) |
| AP-C | Compute environments: development / portable / wearable; phone-assisted vs dedicated vs hybrid; glasses evaluation; cloud assessment frame | `COMPUTE_ARCHITECTURE.md`, `TECHNICAL_ARCHITECTURE.md`, `HARDWARE_SPECIFICATION.md` | 12-12 → 12-14 | **Partially complete — owner review closed 2026-12-08. D-11 option A approved the phone-first hybrid direction. Portable-host evidence is outstanding.** | Cited assessment (source date 2026-12-08); D-11 decision recorded; no purchase / no requirement change; trace check and 20-unit targeted suite re-run after documentation updates |
| AP-D | Evidence-based model candidate matrix (cited sizes, licences, runtimes); benchmark protocol; **no final choice** | `SOFTWARE_SPECIFICATION.md`, `TESTING_PROTOCOL.md` | 12-14 → 12-16 | **Complete (reviewed) 12-08.** Owner approved the shortlist and benchmark plan. | Cited candidates and selection rule in software specification. Two-host protocol in testing protocol. Repository checks passed. Host measurements scheduled for Stage 2. |
| AP-E | Performance gates per subsystem (proposed vs verified columns) | `SYSTEM_REQUIREMENTS.md` v0.2 | 12-16 → 12-17 | **Complete (reviewed) 12-08.** Owner approved v0.2. | Approved targets in system requirements §10 and verification mapping in testing protocol. Result cells await device measurements. |
| AP-F | Benchmark harness and measurements on the MacBook (memory, latency, accuracy) | code + results | Stage 2 | **In progress — initial harness started early 12-08 with owner approval.** | Zipformer INT8 and Whisper tiny.en compared on identical generated audio on the M2 MacBook Air. Held-out trials and iPhone caption-delay measurement remain open. |

### AP-C review outcome

The owner resolved D-11 on 2026-12-08 with **option A**. The cited comparison and review are recorded. AP-C remains partially complete until CP-3 has an evidence-backed portable route. Identify the phone and validate the compatibility and feasibility checks (G-1…G-6).

## 3b. Schedule check and remaining Stage 1 work (written 2026-12-08 20:45 UTC)

**Position:** day −1. Stage 1 content is ahead of baseline (AP-B, AP-D, AP-E done; AP-C partial; AP-F started). Stage 0 closes on owner tasks. Two items threaten later deadlines and are scheduled first.

| ID | Task | Owner | Depends on | Due | Status | Why it is on the critical path |
|---|---|---|---|---|---|---|
| S1-01 | **iOS toolchain feasibility**: install Xcode + iOS platform, build and run a trivial app on the iPhone 15 Pro Max with a free signing team; log disk before/after | Owner (Claude guides) | Disk check | **12-11** | Not started | D-11 option A (phone-first) depends on it. Xcode with the iOS platform needs on the order of 10–20 GB [EST, measure]; ≈ 22 GB is free, so it may consume the Stage 2 benchmark space (S0-11). If it cannot fit or deploy, D-11 must be revisited **before** the BOM |
| S1-02 | Workshop electronics inventory (MCUs, haptic actuators/drivers, batteries, chargers, buttons, test equipment) | Owner | — | **12-10** | Not started | The BOM needs it; unrecorded parts get bought twice |
| S1-03 | Initial BOM for the wearable unit + purchase approval request | Claude | S1-01, S1-02 | **12-15** | Not started | Order must be placed by 12-18 (CP-2) before Christmas post |
| S1-04 | Approve or amend BOM; place order | Owner | S1-03 | **12-16 / 12-18** | Not started | CP-2 |
| S1-05 | Close AP-C: G-1…G-6 evidence for CP-3 | Claude + Owner | S1-01 | 12-16 | In progress | M1 needs a justified portable host |
| S1-06 | Competitor and assistive-technology research (gaps in `COMPETITOR_RESEARCH.md`) | Claude | — | 12-14 | Not started | M1 deliverable |
| S1-07 | User problem definition + initial user requirements, desk-based only | Claude | D-01 | 12-14 | Not started | M1 deliverable; no participant contact |
| S1-08 | Decisions D-01, D-04, D-06, D-07, D-08 (Stage 0) and D-02, D-03 (Stage 1) | Owner | — | 12-10 / 12-17 | Open | D-02 decides whether Stage 5 user testing is possible at all |
| S1-09 | Risk refresh, scope freeze, M1 exit review | Claude | all above | 12-17 | Not started | M1 |

**Rule while ahead:** AP-F benchmarking may continue, but not at the expense of S1-01 to S1-04. Early Stage 2 work does not count towards M1.

## 4. Future development backlog

Items here are **not scheduled**. Format: idea · relevance · est. time · est. cost · dependencies · deadline impact if pulled into V1.

| ID | Idea | Relevance | Time | Cost | Dependencies | Impact on 8 Mar deadline |
|---|---|---|---|---|---|---|
| BL-01 | Enrolled speaker identification ("this is Sarah") | Medium | 1–2 wk | £0 software; legal advice £££ | Consent of every enrolled person; DPIA | High — biometric data; do not pull in |
| BL-02 | Display glasses output | High for product, low for V1 evidence | 2–3 wk | £300–£800 | Glasses with open SDK | High — exceeds monthly cap |
| BL-03 | Direction of arrival with a multi-mic array | High (2.0 §5.2 differentiator) | 3–4 wk | £30–£80 | Mic array, synchronised capture | High — would displace Stage 3 work |
| BL-04 | Vision / active-speaker detection | Low for V1 | 4+ wk | £0–£50 | Camera, privacy review | Very high |
| BL-05 | BSL or non-English captions | Medium | Unknown | Unknown | Models, access specialist | Very high |
