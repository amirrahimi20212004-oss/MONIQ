# MONIQ V1 — System requirements

| Item | Value |
|---|---|
| Version | **0.1 — Stage 0 baseline draft** (2026-12-08) |
| Status | Draft. Owner review pending (task S0-08). Thresholds in ⟨angle brackets⟩ are **proposed**; Stage 1 sets or replaces them and freezes the set (M1) |
| Sources | Directive (DIR §n), Strategic Reassessment 2.0 (2.0 §n, `MONIQ/research/scratchpad/roadmap-archive/`), engineering judgement (ENG) |
| Not validated | No requirement here has been validated with users. Thresholds are engineering starting points, not evidence of what users need |

**Priority:** **M** = must for V1 demonstrator · **S** = should · **C** = could (first to drop).
**Verification:** **T** = test with recorded data · **D** = demonstration · **I** = inspection · **A** = analysis.

Every requirement must be traceable to a test in `TESTING_PROTOCOL.md` before Stage 5.

## 1. Test conditions (used by the thresholds below)

| ID | Condition | Definition |
|---|---|---|
| TC-Q | Quiet room | Indoor, background ≤ ⟨40 dBA⟩, 1 talker at 0.5–1.5 m from the wearer |
| TC-G | Small group | 2–3 talkers seated, 0.5–2 m, background ≤ ⟨50 dBA⟩, little overlap |
| TC-N | Noisy | TC-G plus babble or café noise at SNR ⟨5–10 dB⟩ at the microphone |
| TC-E | Environmental | Target sound at ⟨1–5 m⟩, one room away for alarms, with and without speech present |

Realistic conditions are mandatory (DIR §9): V1 results must include TC-N, not only TC-Q.

## 2. Communication intelligence (DIR §2A)

| ID | Requirement | Pri | Threshold (proposed) | Source | Verif. |
|---|---|---|---|---|---|
| SR-COM-01 | Transcribe English speech captured by the wearable microphone in real time | M | WER ≤ ⟨15%⟩ TC-Q; ≤ ⟨30%⟩ TC-N; report both | DIR §2A | T |
| SR-COM-02 | Show captions within a bounded delay | M | Partial text p95 ≤ ⟨1.5 s⟩ after the word ends (2.0 R-CAP-1); finalised text p95 ≤ ⟨3 s⟩ | 2.0 §6.5 | T |
| SR-COM-03 | Label who spoke when, anonymously, within one session ("Speaker A", "Speaker B") | M | DER reported for TC-G and TC-N; target ≤ ⟨35%⟩ TC-G. Speaker-count error ≤ 1 in ≥ ⟨80%⟩ of sessions | DIR §2A; 2.0 R-DIA-1/2 | T |
| SR-COM-04 | Speaker labels are **not** linked to identity and are discarded at session end | M | No voiceprint persisted to disk | 2.0 §8.2; D-04 | I, T |
| SR-COM-05 | Alert the user when a configured keyword (e.g. their name) is spoken | S | Recall ≥ ⟨80%⟩, ≤ ⟨2⟩ false alerts per hour TC-G | DIR §2A "important information" | T |
| SR-COM-06 | Produce a short summary of the last ⟨5⟩ minutes on request | C | Owner-rated usefulness on a fixed set; no hallucinated speakers or facts in ⟨N⟩ test transcripts | DIR §2A | T, A |
| SR-COM-07 | Mark low-confidence text visibly (not silently drop or guess) | S | Words below a confidence threshold are styled differently | 2.0 P3 | D |

## 3. Environmental intelligence (DIR §2B)

| ID | Requirement | Pri | Threshold (proposed) | Source | Verif. |
|---|---|---|---|---|---|
| SR-ENV-01 | Classify a fixed V1 sound set (≤ ⟨6⟩ classes, chosen in Stage 1) | M | Per-class recall and precision reported on a held-out set | DIR §2B | T |
| SR-ENV-02 | Detect smoke/fire alarm sound | M (supplementary) | Recall ≥ ⟨90%⟩ TC-E; false alarms ≤ ⟨1⟩ per hour of ordinary home audio | DIR §2B | T |
| SR-ENV-03 | Notify a detected event within a bounded delay | M | p95 ≤ ⟨2 s⟩ from sound onset to haptic | ENG | T |
| SR-ENV-04 | Prioritise notifications: alarm > name called > doorbell > others; suppress repeats of the same event for ⟨30 s⟩ | M | Rules tested by unit tests | DIR §2B | T |
| SR-ENV-05 | Every environmental alert is labelled supplementary; the device never states that an area is safe | M | Inspection of every UI string | 2.0 §8.1 | I |

## 4. Wearable hardware (DIR §2C)

| ID | Requirement | Pri | Threshold (proposed) | Source | Verif. |
|---|---|---|---|---|---|
| SR-HW-01 | Body-worn microphone captures speech at ≥ 16 kHz | M | — | DIR §2C | I, T |
| SR-HW-02 | Wireless link from wearable to processing host | M | Audio or control link; packet loss and dropouts measured over ⟨60 min⟩; reconnects automatically within ⟨10 s⟩ | DIR §2C | T |
| SR-HW-03 | Haptic output with at least ⟨3⟩ distinguishable patterns | M | Owner distinguishes patterns ≥ ⟨90%⟩ in a blind test | DIR §2C | T |
| SR-HW-04 | At least one physical control (e.g. pause captions / acknowledge alert) | M | — | DIR §4 Stage 3 | D |
| SR-HW-05 | Battery-powered wearable | M | Runtime ≥ ⟨4 h⟩ measured; charging via USB-C | DIR §2C | T |
| SR-HW-06 | Wearable enclosure | M | Mass ≤ ⟨80 g⟩ for the body-worn unit; no exposed conductors; worn ⟨1 h⟩ without discomfort (owner) | DIR §2C | T, I |
| SR-HW-07 | LiPo safety: protected cell, charge IC with thermal limits, no charging unattended during development | M | — | ENG | I |

## 5. User interface

| ID | Requirement | Pri | Threshold (proposed) | Source | Verif. |
|---|---|---|---|---|---|
| SR-UI-01 | Captions readable at arm's length | M | Font size adjustable; high-contrast mode | ENG | D |
| SR-UI-02 | Degraded states always visible: mic disconnected, link lost, battery low, model stopped | M | Each state triggered in a test and shown within ⟨2 s⟩ | 2.0 §8.1, P3 | T |
| SR-UI-03 | Visible "captioning in use" indicator | S | — | 2.0 §8.2 | I |

## 6. Privacy, safety, claims

| ID | Requirement | Pri | Source | Verif. |
|---|---|---|---|---|
| SR-PRIV-01 | All audio processing on-device by default; any network transfer of audio needs an explicit setting that is off by default | M | 2.0 P4; D-05 | I, T |
| SR-PRIV-02 | No audio stored by default; transcripts stored only if the user saves them | M | 2.0 §8.2 | I, T |
| SR-PRIV-03 | Test recordings: consent from everyone recorded; stored outside Git; deletion date recorded | M | UK GDPR; `.gitignore` | I |
| SR-SAFE-01 | No document, UI or demo claims MONIQ is a medical, safety or clinically validated device | M | DIR §9 | I |
| SR-SAFE-02 | Failure-mode analysis for every alert class (missed alert vs false alert) before Stage 5 | M | 2.0 §8.1 | A |

## 7. Performance and resources

| ID | Requirement | Pri | Threshold (proposed) | Source | Verif. |
|---|---|---|---|---|---|
| SR-PERF-01 | Whole pipeline runs in real time on the chosen host | M | Real-time factor ≤ ⟨0.5⟩ sustained over ⟨30 min⟩ | ENG | T |
| SR-PERF-02 | Record CPU, memory and energy use of the host pipeline | M | Measured, not thresholded, in V1 | DIR §9 | T |
| SR-PERF-03 | 30-minute session without crash or unbounded memory growth | M | 0 crashes in ⟨5⟩ sessions | 2.0 §10 Phase 3 exit | T |

## 8. Open questions that change requirements

| Question | Requirements affected |
|---|---|
| Target user (D-01) | SR-COM-02 thresholds, SR-UI-*, SR-ENV-01 class set |
| Display device (D-03) | SR-UI-01, SR-COM-02 |
| Portable host (CP-3) | SR-PERF-01, SR-HW-02, SR-HW-05 |
| Who may test (D-02) | SR-HW-03, SR-HW-06 (only the owner can be tested otherwise) |

## Change log

| Version | Date | Change |
|---|---|---|
| 0.1 | 2026-12-08 | Initial draft (Stage 0, task S0-07) |
