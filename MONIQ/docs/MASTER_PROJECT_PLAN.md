# MONIQ V1 — Master project plan

| Item | Value |
|---|---|
| Baseline version | 1.0 (2026-12-08) |
| Authority | Owner directive `MONIQ/governance/MONIQ-V1-MASTER-DIRECTIVE-2026-12-08.md` |
| Project window | **9 December 2026 → 8 March 2027** (90 days inclusive) |
| Baseline change rule | The stage dates in §4 change only with written owner approval, recorded in §8 |

This file is the single source of truth for **scope, schedule, budget rules and open owner decisions**. Status lives in `MILESTONE_REGISTER.md`; daily work in `DEVELOPMENT_LOG.md`; money in `BILL_OF_MATERIALS.md` §3.

---

## 1. Mission and V1 objective

**Mission (directive §2):** a wearable assistive intelligence system that helps users interpret conversations and environmental information.

**V1 objective, stated so it can be tested:** by 8 March 2027, produce a **working, tested wearable demonstrator** that

1. captures speech from a body-worn microphone and shows live captions with anonymous speaker labels on a screen the user can read;
2. detects a defined, small set of important environmental sounds and signals them through haptics and on screen, marked as supplementary;
3. runs its **core path** (captions, anonymous diarisation, environmental alerts, haptics) on **portable hardware**, untethered from mains power for a measured period; conversational context may temporarily use a nearby computer for the demonstration only (D-09 Option B), never as a permanent product dependency;
4. has its accuracy, latency, battery life and failure modes measured and written down honestly;

and a documented judgement on whether MONIQ deserves to become a company.

V1 is a **demonstrator**, not a product. It is not a medical device, not clinically validated, and not a safety device (§6).

## 2. Scope

### 2.1 In scope (V1)

| Area | V1 scope |
|---|---|
| Communication | Live speech recognition (English); anonymous within-session speaker diarisation ("Speaker A/B"); simple context features (keyword/name-called detection, summary on request); captions on a screen |
| Environment | A short list of sound classes chosen in Stage 1 (candidates: smoke/fire alarm, doorbell/knock, siren, name called, phone ring, baby cry); priority rules; haptic + visual notification |
| Hardware | Body-worn microphone; wireless link; microcontroller with haptic motor and at least one button; battery and charging; wearable enclosure |
| Evidence | Test framework, recorded test sets, measured metrics, failure log |

### 2.2 Out of scope for V1 (backlog unless the owner decides otherwise)

| Item | Reason |
|---|---|
| Vision / camera features | Not in the directive's mission list; Second Sight evidence (P5: 20 of 23 announcements wrong) says it would not be ready in 90 days |
| **Speaker identification by enrolled voiceprint** | Special-category biometric data under UK GDPR; needs explicit consent from every enrolled person (2.0 §8.2). V1 does anonymous diarisation only. See decision D-04 |
| Hearing-aid or audio-routing integration | Medical-device risk (2.0 §8.3) |
| Display glasses (**purchase**) | Cost (≈ £300–£800) exceeds a month's budget; screen = phone, tablet or laptop in V1. Glasses **evaluation** (SDK, audio access, display, power, cost) is in scope as paper work (CR-004, AP-C) |
| Custom PCB, injection-moulded enclosure | Not needed for a demonstrator; 3D print or off-the-shelf enclosure |
| Languages other than English; BSL | Capacity |
| Cloud processing of audio | Privacy default is on-device (SR-PRIV-01). Allowed only by recorded owner decision |

New ideas go to `MILESTONE_REGISTER.md` §4 (backlog) with time, cost, dependency and deadline impact (directive §11).

## 3. Relationship to earlier MONIQ documents

The repository already holds MONIQ Phase 0 research (`MONIQ/research/`) and a governance record (`MONIQ/governance/MONIQ-REPOSITORY-TAKEOVER-RECORD.md`, 2026-12-07). Those documents set a **validation-first** roadmap: participant research (Phases 1–2, ≈ £26–44k) before any prototype (Phase 3). The 2026-12-08 directive sets a **build-first** 90-day schedule at ≈ £300/month. These conflict.

| Earlier statement | Source | Treatment under this plan |
|---|---|---|
| "No engineering phase is active"; Phase 3 prototype needs Phases 1–2 passed | 2.0 §10; takeover record §3 | **Superseded by the directive** ("The project is now officially in execution"). Engineering starts 9 Dec 2026 |
| "No phase automatically authorises the next. Each transition requires a written owner decision" | 2.0 §10 | **Kept**, adapted: each stage exit is recorded in `MILESTONE_REGISTER.md` with evidence; the next stage starts on its baseline date unless the owner stops it |
| Restriction: no participant recruitment, interviews, participant testing, deployment or external research | Owner, 2026-12-07 (takeover record §1) | **Still in force** until the owner lifts it in writing. It conflicts with Stage 5 "user testing" and Stage 6 "customer feedback". **Open decision D-02** |
| Phase 0.9 verdict REVISE: 15 findings block any participant contact (lawful basis, Art. 9 condition, DPIA …) | `MONIQ/research/scratchpad/MONIQ-PHASE-0.9-RECONCILED-FOUNDER-DECISION-REGISTER.md` §1 | **Still valid** legal input. Any Stage 5 testing with people other than the owner must clear the relevant findings first (risk R-04) |
| Product definition targets deaf and hard-of-hearing people | 2.0 §1 (not accepted by the owner) | The directive does not name a user group. **Open decision D-01** |
| Conversation first; environmental sounds "later" after a safety review | 2.0 §2.3, §10 | Directive puts both in V1 and says communication is the priority. Sounds are in V1 but **supplementary**, with a failure-mode analysis (SR-SAFE-02) |
| No speculative interfaces; MONIQ code in `moniq_*` packages | 2.0 §3.1–3.2 | **Kept.** Code packages are created when Stage 2 code needs them, not before |
| Competitor landscape, privacy and regulatory analysis | 2.0 §5, §8 | **Reused as input** to Stage 1 (not duplicated) |

## 4. Baseline schedule

| Stage | Name | Start | End (deadline) | Days | Exit criteria (directive §4) |
|---|---|---|---|---|---|
| 0 | Project initialisation | 2026-12-09 | **2026-12-10** | 2 | Repository exists; dev environment works; equipment inventory documented; initial technical requirements written |
| 1 | Research and system architecture | 2026-12-11 | **2026-12-17** | 7 | Every major component justified (models: justified shortlist + selection rule, CR-005); architecture documented; technical risks identified; initial scope frozen |
| 2 | Software intelligence engine | 2026-12-18 | **2027-01-07** | 21 | Demonstrable ASR, speaker diarisation, sound classification; reproducible test results; known limitations documented; models selected by benchmark (CR-005) |
| 3 | Hardware integration | 2027-01-08 | **2027-01-21** | 14 | Hardware ↔ software communication; I/O works; power measured; connectivity reliability tested; failures documented |
| 4 | Wearable prototype | 2027-01-22 | **2027-02-04** | 14 | Functional wearable demonstrator; stable integration; wearability assessed; basic operational testing |
| 5 | Testing and validation | 2027-02-05 | **2027-02-18** | 14 | Methodology documented; results recorded; failures classified; limitations identified; improvements prioritised |
| 6 | Commercial and technical assessment | 2027-02-19 | **2027-03-08** | 18 | Working demo exists; evidence documented; limitations explicit; commercial assumptions identified; V2 justified |

**Weeks** (weekly report due on the last day): W1 9–15 Dec · W2 16–22 Dec · W3 23–29 Dec · W4 30 Dec–5 Jan · W5 6–12 Jan · W6 13–19 Jan · W7 20–26 Jan · W8 27 Jan–2 Feb · W9 3–9 Feb · W10 10–16 Feb · W11 17–23 Feb · W12 24 Feb–2 Mar · W13 3–8 Mar (6 days, final).

### 4.1 Critical-path dependencies known on day 0

| # | Dependency | Needed by | Why it is critical |
|---|---|---|---|
| CP-1 | MacBook chip, RAM and OS known (Stage 0 inventory) | 2026-12-10 | Decides whether on-device ASR/diarisation is real-time. An Intel MacBook changes the architecture |
| CP-2 | Hardware BOM approved and **first order placed** | **≈ 2026-12-18** | Stage 3 starts 8 Jan. UK Christmas post (≈ 19 Dec–2 Jan) delays deliveries. Ordering after ~21 Dec risks starting Stage 3 with no parts |
| CP-3 | Portable compute host chosen (phone, Raspberry Pi, or laptop-in-bag) | 2026-12-17 (Stage 1) | **D-11 option A selected phone-first hybrid as the working direction. Actual phone, transport and G-1…G-6 feasibility evidence remain open; implementation readiness is not met.** |
| CP-4 | Decision on who may take part in Stage 5 testing (D-02) and, if anyone other than the owner, legal prerequisites cleared | Decision by **2026-12-17**; prerequisites by **2027-02-04** | Lawful basis, DPIA and consent material take weeks, not days. Leaving it to February guarantees Stage 5 user testing fails |
| CP-5 | Recorded speech/sound test sets exist before models are compared | 2026-12-24 (inside Stage 2) | Without fixed test data, Stage 2 results are not reproducible |
| CP-6 | Owner availability 24 Dec–1 Jan | Stage 2 | Stage 2 spans Christmas. 30 h/week assumed; confirm (D-07) |

## 5. Budget rules

| Rule | Value |
|---|---|
| Hard cap | **£500 per calendar month** (directive §3) |
| Target | ≈ £300 per calendar month |
| Budget months in window | Dec 2026 (from 9th), Jan 2027, Feb 2027, Mar 2027 (to 8th). Calendar months are an **assumption** (D-06) |
| Approval | Every purchase needs the owner's approval **before** ordering, with a written justification in `BILL_OF_MATERIALS.md` §2 |
| Register | `BILL_OF_MATERIALS.md` §3 (running expenditure register). Nothing is "spent" until it is recorded there |
| Preference | Reuse owned equipment → open-source software → cheap commodity modules from UK suppliers with short lead times |

**Indicative plan (not approved):** Dec ≈ £150–300 (core electronics, first order before Christmas post) · Jan ≈ £100–300 (second iteration parts, enclosure, batteries) · Feb ≈ £0–150 (test consumables; participant costs only if D-02 allows) · Mar ≈ £0.

## 6. Non-negotiable product rules

1. **Not a medical device, not clinically validated, not a safety device.** Never claimed in any document, demo or pitch (directive §9; 2.0 §8.1).
2. **Environmental alerts are supplementary.** No hazard wording ("danger", "safe") without a hazard analysis. The demo must state that MONIQ does not replace smoke alarms or emergency alerts.
3. **Silence ≠ nothing happening.** Degraded states (mic disconnected, link lost, battery low, model not running) are always shown.
4. **On-device by default; no audio retained by default.** Test recordings are made only with the consent of everyone recorded and are kept out of Git (`.gitignore` already excludes recordings).
5. **No invented results or feedback.** Every number in a report links to a run, a log or a file.

## 7. Open owner decisions

| ID | Decision | Options / recommendation | Needed by | Status |
|---|---|---|---|---|
| D-01 | Who is V1 for? | Recommend **deaf and hard-of-hearing adults** (2.0 definition), which makes captions and haptics the core. Confirm or replace | 2026-12-11 | Open |
| D-02 | Who may take part in Stage 5 user testing and Stage 6 feedback? | (a) Owner only + scripted recordings of consenting adults, no hearing-status data (low legal load; weaker evidence) · (b) deaf/HoH participants (strong evidence; requires lawful basis, Art. 9 condition, DPIA, consent material, accessible communication; Phase 0.9 blockers). **Recommend (a) for V1 and start (b)'s legal groundwork only if the owner funds advice.** The 2026-12-07 participant restriction stays until this is decided | 2026-12-17 | Open |
| D-03 | Display for captions | Recommend the owner's phone or the MacBook screen in V1; glasses to V2 | 2026-12-17 | Open |
| D-04 | "Speaker identification" (Stage 2 exit criterion) | Recommend interpreting it as **anonymous diarisation** (who-spoke-when, labels reset each session). Enrolled identification is biometric special-category processing | 2026-12-11 | Open |
| D-05 | Cloud services (ASR or LLM for summaries) | Recommend on-device only; cloud allowed only for the owner's own test audio, if at all | 2026-12-17 | Open |
| D-06 | Budget month definition; anything already spent | Assume calendar months, £0 spent to date | 2026-12-10 | Open |
| D-07 | Owner availability 24 Dec–1 Jan | Needed to plan Stage 2 | 2026-12-11 | Open |
| D-09 | Final-demo dependency on the MacBook (CR-003): (A) demo fully on portable host + wearable, or (B) core path on portable host, context may use a nearby host | Recommend **B**, with A attempted if Stage 3 runs ahead | 2026-12-11 | **Decided 2026-12-08: Option B** (with owner conditions, §9) |
| D-10 | Approve or reject change records CR-001 … CR-008 (`MONIQ/governance/MONIQ-V1-CHANGE-RECORD.md`) | — | 2026-12-10 | **Decided 2026-12-08: all approved**; CR-002 with tiering qualification |
| D-11 | AP-C portable deployment direction (CP-3) | (A) approve phone-first hybrid conditional on measured G-1…G-6, no procurement; (B) retain research-only, no host choice; (C) request a separately costed dedicated-host trial, no order. **Recommendation A accepted.** See COMPUTE_ARCHITECTURE.md §8 | 2026-12-17 | **Decided 2026-12-08: Option A.** Phone-first hybrid is the working direction; exact host/product and G-1…G-6 evidence remain open. No procurement authorised. |
| D-08 | Confirm the supersessions in §3 (build-first replaces validation-first) | Recommend confirming; recorded here as the working position | 2026-12-11 | Open (working position applied) |

## 8. Baseline change log

| Date | Change | Approved by | Reason |
|---|---|---|---|
| 2026-12-08 | Baseline 1.0 created from the directive | Owner directive | — |
| 2026-12-08 | Architecture-preservation directive received; CR-001 … CR-008 recorded | Owner, 2026-12-08 (D-10) | Directive of 2026-12-08 (`MONIQ/governance/`) |
| 2026-12-08 | AP-C evidence, proposed phone-first hybrid and cloud assessment framework recorded; D-11 opened | No approval yet | Research only; no requirements, models, procurement or milestone status changed |
| 2026-12-08 | D-11 option A recorded | Owner | Phone-first hybrid is the working direction, conditional on G-1…G-6; no exact device, purchase, model, cloud path or requirement is approved |
| 2026-12-08 | AP-E acceptance criteria v0.2 approved | Owner | Benchmarks use the approved thresholds. Device measurements, open owner decisions and M1 scope freeze are outstanding. |

## 9. Standing owner conditions (2026-12-08)

These apply to every architecture and implementation decision until the owner withdraws them.

1. Requirements are tiered: **vision** (eventual product), **V1 acceptance** (implemented and demonstrated by 8 Mar 2027), **future engineering** (needs more research, optimisation or hardware). All eight vision capabilities stay in the vision tier (CR-002).
2. Conversational context is a core vision requirement. No local language model or implementation is forced into V1 before benchmarking.
3. The nearby computer allowed by D-09 is never a permanent product dependency.
4. Accuracy and functionality targets are not lowered to meet the schedule. A schedule conflict is reported, not absorbed.
5. No hardware purchase without owner approval.
6. No milestone is marked complete without supporting evidence.
7. Existing restrictions on human testing stay in force (D-02).
8. The original vision is maintained; development-machine limits are not product limits.
