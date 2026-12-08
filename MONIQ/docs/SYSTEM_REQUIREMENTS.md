# MONIQ V1 — System requirements

| Item | Value |
|---|---|
| Version | **0.2 — AP-E acceptance criteria** (2026-12-08) |
| Status | Owner approved AP-E v0.2 on 2026-12-08. The stated numerical values in ⟨angle brackets⟩ are approved targets for benchmarking in their listed scope. Deferred values and optional feature decisions remain open. Full M1 scope freeze requires the remaining milestone evidence. |
| Sources | Directive (DIR §n), Strategic Reassessment 2.0 (2.0 §n, `MONIQ/research/scratchpad/roadmap-archive/`), engineering judgement (ENG) |
| Not validated | No requirement here has been validated with users. Thresholds are engineering starting points, not evidence of what users need |

**Priority:** **M** = must for V1 demonstrator · **S** = should · **C** = could (first to drop).
**Verification:** **T** = test with recorded data · **D** = demonstration · **I** = inspection · **A** = analysis.

Verification is specified in [TESTING_PROTOCOL.md](TESTING_PROTOCOL.md). Pilot subsystem gates and results are tracked in §10.

## 1. Test conditions (used by the thresholds below)

| ID | Condition | Definition |
|---|---|---|
| TC-Q | Quiet room | Indoor, background ≤ ⟨40 dBA⟩, 1 talker at 0.5–1.5 m from the wearer |
| TC-G | Small group | 2–3 talkers seated, 0.5–2 m, background ≤ ⟨50 dBA⟩, little overlap |
| TC-N | Noisy | TC-G plus babble or café noise at SNR ⟨5–10 dB⟩ at the microphone |
| TC-E | Environmental | Target sound at ⟨1–5 m⟩, one room away for alarms, with and without speech present |

Realistic conditions are mandatory (DIR §9): V1 results must include TC-N, not only TC-Q.

## 2. Communication intelligence (DIR §2A)

| ID | Requirement | Pri | Approved target | Source | Verif. |
|---|---|---|---|---|---|
| SR-COM-01 | Transcribe English speech captured by the wearable microphone in real time | M | WER ≤ ⟨15%⟩ TC-Q; ≤ ⟨30%⟩ TC-N; report both | DIR §2A | T |
| SR-COM-02 | Show captions within a bounded delay | M | Partial text p95 ≤ ⟨1.5 s⟩ after the word ends (2.0 R-CAP-1); finalised text p95 ≤ ⟨3 s⟩ | 2.0 §6.5 | T |
| SR-COM-03 | Label who spoke when, anonymously, within one session ("Speaker A", "Speaker B") | M | DER reported for TC-G and TC-N; target ≤ ⟨35%⟩ TC-G. Speaker-count error ≤ 1 in ≥ ⟨80%⟩ of sessions | DIR §2A; 2.0 R-DIA-1/2 | T |
| SR-COM-04 | Speaker labels are **not** linked to identity and are discarded at session end | M | No voiceprint persisted to disk | 2.0 §8.2; D-04 | I, T |
| SR-COM-05 | Alert the user when a configured keyword (e.g. their name) is spoken | S | Recall ≥ ⟨80%⟩, ≤ ⟨2⟩ false alerts per hour TC-G | DIR §2A "important information" | T |
| SR-COM-06 | Produce a short summary of the last ⟨5⟩ minutes on request | C | Owner-rated usefulness on a fixed set; no hallucinated speakers or facts in ⟨N⟩ test transcripts | DIR §2A | T, A |
| SR-COM-07 | Mark low-confidence text visibly (not silently drop or guess) | S | Words below a confidence threshold are styled differently | 2.0 P3 | D |

## 3. Environmental intelligence (DIR §2B)

| ID | Requirement | Pri | Approved target | Source | Verif. |
|---|---|---|---|---|---|
| SR-ENV-01 | Classify a fixed V1 sound set (≤ ⟨6⟩ classes, chosen in Stage 1) | M | Per-class recall and precision reported on a held-out set | DIR §2B | T |
| SR-ENV-02 | Detect smoke/fire alarm sound | M (supplementary) | Recall ≥ ⟨90%⟩ TC-E; false alarms ≤ ⟨1⟩ per hour of ordinary home audio | DIR §2B | T |
| SR-ENV-03 | Notify a detected event within a bounded delay | M | p95 ≤ ⟨2 s⟩ from sound onset to haptic | ENG | T |
| SR-ENV-04 | Prioritise notifications: alarm > name called > doorbell > others; suppress repeats of the same event for ⟨30 s⟩ | M | Rules tested by unit tests | DIR §2B | T |
| SR-ENV-05 | Every environmental alert is labelled supplementary; the device never states that an area is safe | M | Inspection of every UI string | 2.0 §8.1 | I |

## 4. Wearable hardware (DIR §2C)

| ID | Requirement | Pri | Approved target | Source | Verif. |
|---|---|---|---|---|---|
| SR-HW-01 | Body-worn microphone captures speech at ≥ 16 kHz | M | — | DIR §2C | I, T |
| SR-HW-02 | Wireless link from wearable to processing host | M | Audio or control link; packet loss and dropouts measured over ⟨60 min⟩; reconnects automatically within ⟨10 s⟩ | DIR §2C | T |
| SR-HW-03 | Haptic output with at least ⟨3⟩ distinguishable patterns | M | Owner distinguishes patterns ≥ ⟨90%⟩ in a blind test | DIR §2C | T |
| SR-HW-04 | At least one physical control (e.g. pause captions / acknowledge alert) | M | — | DIR §4 Stage 3 | D |
| SR-HW-05 | Battery-powered wearable | M | Runtime ≥ ⟨4 h⟩ measured; charging via USB-C | DIR §2C | T |
| SR-HW-06 | Wearable enclosure | M | Mass ≤ ⟨80 g⟩ for the body-worn unit; no exposed conductors; worn ⟨1 h⟩ without discomfort (owner) | DIR §2C | T, I |
| SR-HW-07 | LiPo safety: protected cell, charge IC with thermal limits, no charging unattended during development | M | — | ENG | I |

## 5. User interface

| ID | Requirement | Pri | Approved target | Source | Verif. |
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

| ID | Requirement | Pri | Approved target | Source | Verif. |
|---|---|---|---|---|---|
| SR-PERF-01 | Whole pipeline runs in real time on the chosen host | M | Real-time factor ≤ ⟨0.5⟩ sustained over ⟨30 min⟩ | ENG | T |
| SR-PERF-02 | Record CPU, memory and energy use of the host pipeline | M | Measured, not thresholded, in V1 | DIR §9 | T |
| SR-PERF-03 | 30-minute session without crash or unbounded memory growth | M | 0 crashes in ⟨5⟩ sessions | 2.0 §10 Phase 3 exit | T |

## 8. Vision, V1 acceptance and future engineering

CR-002 preserves eight long-term capabilities: captions, anonymous speaker labels, environmental sound awareness, context, coordinated prioritisation, multimodal output, private processing and wearable progression. For V1, the M rows below and in §§2–7 define the approved AP-E acceptance criteria where applicable. S rows are candidate enhancements. Conversational context remains a core vision capability. The light context trial and on-demand summary are benchmark-gated candidates for V1 review. Evaluate the extractive baseline and at least two local summary models before proposing a V1 change. A temporary nearby host for context alone follows D-09 Option B.

| ID | Requirement | Pri | Approved acceptance check | Source | Verif. |
|---|---|---|---|---|---|
| SR-CTX-01 | Retain short-lived context during a session and use it to surface relevant cues. | S (V1 candidate, core vision) | Run the light-context cue and rolling-memory checks in §10. The owner reviews evidence before elevating it to V1 acceptance. Summary remains covered by SR-COM-06. | CR-002 qualification | T |
| SR-COORD-01 | One coordinator ranks speech, speaker, context and environmental candidates, with a bounded low-priority attention budget. | M | Pass scripted ranking, deduplication, stale events, queue limits and alarm bypass tests in §10 with all four candidate sources present. Captions continue independently of lower-priority notifications. | CR-002 | T |
| SR-ARCH-01 | Portable core works on battery power without an attached or nearby MacBook, cloud access or optional context. | M | Replay the mixed core workload with network data disabled and the nearby computer off. Show captions, anonymous speaker labels and supplementary sound alerts including haptics. Keep the required local wearable link enabled. | D-09 Option B, CR-002/003 | T, D |
| SR-ARCH-02 | Document a costed route from V1 hardware to head-worn output. | M (documentary) | Show what remains compatible, what a head-worn adapter adds, indicative component and integration costs with source dates, and which feasibility checks remain. Review route and evidence before a procurement decision. | CR-002/004 | I |
| SR-PRIV-04 | Keep any proposed cloud function optional and outside the core path. | M | Offline core trial and fail-closed check. Before any cloud use, require a written privacy, security, latency and cost assessment plus the owner’s D-05 decision. Default remains disabled. | CR-007, D-05 | I, T |

Future engineering includes head-worn display integration, richer context on the portable host, and refinements that depend on benchmark evidence or new hardware. Use the V1-to-head-worn route in SR-ARCH-02 to carry forward the research. The existing human testing restrictions apply to all tiers.

## 9. Open questions that change requirements

| Question | Requirements affected |
|---|---|
| Target user (D-01) | SR-COM-02 thresholds, SR-UI-*, SR-ENV-01 class set |
| Display device (D-03) | SR-UI-01, SR-COM-02 |
| Portable host (CP-3) | SR-PERF-01, SR-HW-02, SR-HW-05 |
| Who may test (D-02) | SR-HW-03 and SR-HW-06 require permitted methods. Participant testing stays blocked under the existing restriction. |

## 10. Approved subsystem performance gates

Apply the component checks to frozen fixtures, then repeat integrated checks on the iPhone with the wireless USB-C receiver and wearable link. Use the MacBook for repeatable development comparisons. Shared gates apply to each core layer while the workload is active. Apply the context gates to optional context candidates in their proposed placement. A failure in an optional candidate goes into the record and triggers the approved fallback or an open decision. All result cells are blank pending logged tests.

| Shared check | Approved target | Verified result |
|---|---|---|
| Reliability and workload | Use the existing SR-PERF-01 throughput proposal (RTF ≤ ⟨0.5⟩ over ⟨30 min⟩ on paced-input-equivalent workload, measured via accelerated replay). During real-time integrated runs, queues stay bounded and the existing SR-PERF-03 proposal applies (⟨5⟩ sessions of ⟨30 min⟩, zero crashes, no sustained memory growth). Log drops and induced recovery separately. | |
| Peak memory | Log per-layer attribution where available and whole-process peaks for isolated and integrated runs. Development screening target for the core pipeline is the architecture's ≤ ⟨2.5 GB⟩. On the actual iPhone, the full workload must complete without memory-related process termination, critical memory pressure or unbounded growth. Record the observed footprint peak and headroom before proposing a device-specific byte budget. | |
| Offline and data handling | Every core layer runs with internet disabled and nearby computer off. Test only the local RF path needed for the wearable. Default capture and speaker embeddings leave no persisted artifacts. Context handling follows SR-CTX-01 and D-09. | |
| CPU, energy and thermal | Record CPU time and peak memory per layer where observable, plus integrated battery drain and thermal state on the phone. Resource reporting follows SR-PERF-02. Use sustained workload results to check for throttling that causes any timing or accuracy gate to fail. Verify wearable runtime separately against SR-HW-05. | |

| Layer | Approved target | Verified result |
|---|---|---|
| 1. Speech | Retain SR-COM-01 quiet/noisy WER proposals and SR-COM-02 partial/final p95 proposals. On paced replay report word coverage, missed starts and low-confidence rendering per SR-COM-07. | |
| 2. Speaker | Retain SR-COM-03 proposed DER and count thresholds, report noisy DER separately and score streamed and final labels separately. New proposal: first usable anonymous label p95 ≤ ⟨3 s⟩ after labelled turn starts, with missed turns counted in DER. Reset labels and delete embeddings at session end (SR-COM-04). | |
| 3. Environment | Retain SR-ENV-02 recall and false-alarm proposals and SR-ENV-03 onset-to-haptic p95. Report all approved classes under SR-ENV-01. Hold any additional class-specific numerical gates for review after the V1 class set is agreed. Verify the deterministic alarm path during optional-model loss. | |
| 4. Context | For light context, reuse SR-COM-05 recall and false-alert proposals. Suggested bounded RAM-only memory test: latest ⟨5 min⟩ retained for the session and cleared at end. For the summary candidate, propose ⟨20⟩ frozen synthetic transcripts, zero invented facts or speakers, p95 ≤ ⟨10 s⟩ from request to complete output, and core still within its existing timing gates. Apply the same prompts to the extractive baseline and both local language models. | |
| 5. Coordination | Require expected outcomes in all scripted ordering, uncertainty, duplicate and stale-event cases. Keep SR-ENV-04 repeat suppression. Propose at most ⟨3⟩ P2/P3 notifications per rolling minute, with P0 alarms and continuous captions outside that cap. Propose p95 ≤ ⟨100 ms⟩ from eligible candidate receipt to coordination decision under core load. | |
| 6. Presentation and haptics | Verify SR-UI-01/02/03, SR-HW-03/04 and the visual and haptic ends of SR-COM-02 and SR-ENV-03. An induced mic, link, battery or worker failure must show the corresponding unavailable state within the existing SR-UI-02 proposal. Owner discrimination and fit checks remain conditional on D-02 and the standing restrictions. | |

Suggested latency limits for speaker labels and optional summaries provide reviewable bounds for interactive feedback. The proposed coordination budget uses the architecture's estimated 0.1 s coordination-plus-output allowance as a ceiling for coordination screening. The end-to-end caption and haptic gates still apply. The proposed low-priority cap is a review starting point. Report sample counts and misses for every percentile or rate, and flag sparse samples or unmet conditions as inconclusive. Any change to an approved target follows change control.

## Change log

| Version | Date | Change |
|---|---|---|
| 0.1 | 2026-12-08 | Initial draft (Stage 0, task S0-07) |
| 0.2 | 2026-12-08 | Owner approved CR-002/003/007 scope clauses and CR-008 benchmark gates as recorded at AP-E. Verified results are pending. |
