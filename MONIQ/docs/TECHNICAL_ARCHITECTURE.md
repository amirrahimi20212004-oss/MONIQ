# MONIQ V1 — Technical architecture

| Item | Value |
|---|---|
| Version | **0.3 — AP-B logical architecture + AP-C / D-11 direction** (2026-12-08) |
| Status | Proposed. Owner selected D-11 option A: phone-first hybrid is the working portable-core direction, conditional on G-1…G-6. No exact phone, transport product, glasses platform or cloud path is selected. M1 target remains 2026-12-17. The owner has approved the AP-D shortlist and AP-E performance gates. Portable-route evidence remains outstanding. |
| Governs | Module boundaries, event contracts, execution model, resource strategy, failure model |
| Does not decide | Exact phone / audio product / glasses platform (D-11 option A establishes direction only; measured gates and later purchase approval required); models (AP-D, final choice by benchmark in Stage 2, CR-005); acceptance thresholds (approved in SYSTEM_REQUIREMENTS.md §10) |
| Owner conditions | `MASTER_PROJECT_PLAN.md` §9. In particular: development-host limits are not product limits; the nearby computer is never a permanent dependency |

**Tags:** **[EST]** engineering estimate, not measured · **[SRC]** cited · **[MEAS]** measured (none yet). Every [EST] number becomes a Stage 2 measurement.

---

## 1. Design principles

| # | Principle | Consequence |
|---|---|---|
| AP1 | **Capability is fixed; cost is engineered.** The vision tier is not reduced to fit a host. A host that cannot run a capability gets a different model tier, schedule or placement, and the gap is recorded | Per-host model tiers (§5.3) |
| AP2 | **Event-driven, not always-max.** Expensive models run only when cheap evidence says they are needed | Activation cascade (§4) |
| AP3 | **Capture once, consume many.** One audio front end serves every subsystem | Shared front end (§2.1) |
| AP4 | **One voice to the user.** Only the coordination layer may notify the user | Subsystems emit candidates, never alerts |
| AP5 | **Fail visibly.** Every degradation produces a user-visible state (SR-UI-02; 2.0 P3) | Degradation ladder (§5.5) |
| AP6 | **Location-transparent interfaces.** Every inter-layer message is serialisable, so a layer can move between hosts without code changes | Context layer may run on a nearby computer in V1 and on the portable host later (D-09, §6) |
| AP7 | **Private by construction.** Audio and speaker embeddings live in RAM only; nothing persists by default | §7 |
| AP8 | **Safety-relevant paths are independent and simplest.** Alarm detection does not depend on the heaviest models or on the context layer | Dual alarm path (§3.3) |

## 2. Logical architecture: six layers plus a shared front end

```
                         wearable unit (mic, MCU, haptic, button, battery)
                                   │ audio frames            ▲ haptic commands / button events
                                   ▼                         │
 ┌──────────────────────── 0. Shared audio front end ─────────────────────────────┐
 │ resample 16 kHz mono · session clock timestamps · ring buffer (RAM) · VAD ·     │
 │ level / SNR / clipping estimate · input-health monitor                          │
 └───────┬───────────────────┬──────────────────────┬──────────────────────────────┘
         │ speech regions    │ speech regions       │ all audio (continuous)
         ▼                   ▼                      ▼
 ┌──────────────┐   ┌────────────────┐   ┌─────────────────────────┐
 │ 1. Speech    │   │ 2. Speaker     │   │ 3. Environmental        │
 │ intelligence │──▶│ intelligence   │   │ intelligence            │
 │ streaming ASR│   │ anon. diarise  │   │ tier 1 watcher → tier 2 │
 └──────┬───────┘   └───────┬────────┘   │ confirm; DSP alarm path │
        │ transcript        │ speaker    └───────────┬─────────────┘
        │ segments          │ turns                  │ sound events
        ▼                   ▼                        │
 ┌───────────────────────────────────┐               │
 │ 4. Context intelligence           │               │
 │ light tier: memory, name/keyword, │               │
 │ question cues · heavy tier: on    │               │
 │ demand summary (location-transp.) │               │
 └─────────────────┬─────────────────┘               │
                   │ context events                  │
                   ▼                                 ▼
 ┌─────────────────────────── 5. Intelligence coordination ─────────────────────────┐
 │ event bus · attention arbiter (priority, dedup, suppression, attention budget) · │
 │ resource governor (load/unload, scheduling, degradation) · health watchdog       │
 └───────────────────────────────────────┬──────────────────────────────────────────┘
                                         │ presentation decisions + system state
                                         ▼
 ┌─────────────────────── 6. Presentation and notification ─────────────────────────┐
 │ caption view · alert view · status indicators · haptic pattern driver · controls │
 └──────────────────────────────────────────────────────────────────────────────────┘
```

### 2.1 Layer 0 — Shared audio front end

| Item | Specification |
|---|---|
| Input | Mono PCM from the wearable link (or a local mic in development). Native rate preserved for the environmental path if a model needs > 16 kHz (decided in AP-D) |
| Session clock | One monotonic clock per session; every frame and event carries `t_start`/`t_end` on it. Pattern carried over from Second Sight's per-frame capture timestamps (`second_sight_diag/recorder.py`, component map: RETAIN/reuse) |
| Ring buffer | RAM only, ⟨30 s⟩ [EST] of 16 kHz audio ≈ 1 MB. Lets tier-2 models look **back** at a sound that tier 1 flagged, so the expensive model need not run continuously |
| VAD | Voice activity detection gates layers 1 and 2. Emits `speech_start` / `speech_end` with hang-over so word endings are not clipped |
| Health | Detects digital silence (disconnected or permission-blocked mic), clipping and link gaps; emits `input_state` events (SR-UI-02) |
| Shared features | Only the buffer, timestamps, VAD and level are shared by default. Spectral features are shared **only** where the chosen models use identical front-end parameters (sample rate, mel bins, window). Assuming one spectrogram fits all models would silently degrade some of them |

### 2.2 Layer 1 — Speech intelligence

| Item | Specification |
|---|---|
| Responsibility | Live speech → text with word timings and confidences (SR-COM-01, 02, 07) |
| Execution | Streaming. Runs while VAD reports speech plus hang-over; idle otherwise |
| Output | `transcript.partial` (may be revised) and `transcript.final` (stable), each with words, per-word `t_start`/`t_end`, confidence |
| Streaming strategy (to benchmark, AP-D) | (a) native streaming models (transducer/CTC): low latency, stable partials; (b) chunked encoder-decoder models with a stabilisation policy (e.g. emit a word only once two successive chunks agree): often higher accuracy, higher and more variable latency. Both stay in the benchmark |
| Must not | Decide what the user sees; that is layer 5 |

### 2.3 Layer 2 — Speaker intelligence

| Item | Specification |
|---|---|
| Responsibility | Anonymous, within-session "who spoke when" (SR-COM-03, 04) |
| Pipeline | Speech regions → speaker-change / overlap segmentation → speaker embedding per window → **online clustering** into session-local labels A, B, C … |
| Output | `speaker.turn` (label, interval, confidence, `overlap` flag); `speaker.relabel` when later evidence merges or splits clusters |
| Alignment with speech | Words are attributed by time overlap with turns (layer 5 joins them). Words in overlap regions are marked as uncertain rather than guessed |
| Revision | Online clustering is revised as evidence accumulates; the last ⟨N⟩ s of labels may change. The presentation layer must support relabelling without visual chaos |
| Privacy | Embeddings in RAM only; discarded at session end; no enrolment; no mapping to names (SR-COM-04; D-04; 2.0 §8.2) |
| Limitation stated now | With one body-worn microphone, attribution relies on voice characteristics only. Direction cues need a mic array (backlog BL-03, future-engineering tier) |

### 2.4 Layer 3 — Environmental intelligence

| Item | Specification |
|---|---|
| Responsibility | Detect and classify important non-speech sounds (SR-ENV-01..03) |
| Tier 1 — watcher | Always on, including during speech. Small, cheap classifier and/or acoustic novelty detector over short windows. Tuned for **recall**: it may raise many candidates |
| Tier 2 — confirmer | Activated by a tier-1 candidate. Larger classifier re-examines the candidate window from the ring buffer (plus following audio). Tuned for **precision**. Not resident when idle if memory is short |
| Dual alarm path | Smoke/fire alarm detection additionally uses a **deterministic signal-processing detector** (narrowband tone in the alarm frequency band with the standard temporal pattern) that does not depend on any ML model. Either path can raise the candidate; layer 5 receives both. Diversity protects the class whose miss matters most (SR-ENV-02, SR-SAFE-02) |
| Output | `sound.candidate` (tier 1) and `sound.event` (confirmed: class, interval, confidence, which paths fired) |
| Language | Events are labelled **supplementary**; layer 3 never asserts absence ("no alarm") (SR-ENV-05) |

### 2.5 Layer 4 — Context intelligence

| Item | Specification |
|---|---|
| Responsibility | Turn the conversation stream into what matters now (vision requirement; CR-002 qualification) |
| Light tier (always on, cheap) | Rolling conversation memory (time-bounded, RAM); user's name and configured keywords in final transcripts; simple cues (a question following the user's name; repeated mentions) → `context.cue` events |
| Heavy tier (on demand / idle time) | Summarisation and richer understanding by a language model, **only after benchmarking** (owner condition 2). Invoked by user request or by layer 5 when resources allow. Output `context.summary` with provenance and the transcript span it covers, so claims can be checked against source text |
| Placement | **Location-transparent** (AP6). V1 demonstration may run the heavy tier on a nearby computer (D-09 Option B); the same interface runs it on the portable host when feasible. The light tier runs on the portable host from the start |
| Off the critical path | Captions, diarisation and environmental alerts never wait for layer 4. If layer 4 is slow or absent, they are unaffected and its absence is shown |

### 2.6 Layer 5 — Intelligence coordination

Two separate components in one layer, because both need a whole-system view.

**5a. Attention arbiter** — decides what reaches the user.

| Function | Rule (thresholds in AP-E) |
|---|---|
| Unified ranking | Speech-, speaker-, context- and environment-derived candidates are ranked together (CR-002(b)), not per subsystem |
| Priority classes | **P0** confirmed alarm-class sound · **P1** user addressed (name/question cue) · **P2** other configured sound events · **P3** context items (summary ready, topic cues) · captions are a continuous stream, not notifications |
| Freshness | Every candidate carries `valid_until`; stale candidates are dropped, not delivered late. Concept from Second Sight's observation record (component map: ADAPT into Core) |
| Dedup and suppression | Same class within ⟨30 s⟩ is merged; repeat haptics suppressed (SR-ENV-04) |
| Attention budget | Rate limit on P2/P3 notifications per minute (2.0 P2). P0 is never rate-limited |
| Confidence | Low-confidence candidates may be shown visually without haptics; P0 with either alarm path firing always produces haptics |
| Join | Attributes transcript words to speaker turns for the caption stream |

**5b. Resource governor** — decides what runs, where and when (§5).

**5c. Health watchdog** — heartbeat from every layer; restarts failed workers; publishes `system.state`.

### 2.7 Layer 6 — Presentation and notification

| Item | Specification |
|---|---|
| Input | Only layer-5 decisions and `system.state` (AP4) |
| Caption view | Speaker-labelled captions, low-confidence styling, relabel-safe updates (SR-UI-01, SR-COM-07) |
| Alert view | Event, time, confidence, "supplementary" label |
| Status | Always-visible degraded states: mic, link, battery, model state, context availability (SR-UI-02, SR-UI-03) |
| Haptics | Pattern library on the wearable MCU; host sends pattern IDs, not waveforms, so the link carries bytes, not audio (SR-HW-03) |
| Controls | Button events (pause captions, acknowledge alert, request summary) go back to layer 5 (SR-HW-04) |
| Device adapters | Renderer per output device (phone screen in V1; glasses display later). Adding glasses = new adapter, no change to layers 0–5 (CR-004; SR-ARCH-02) |

## 3. Interfaces

### 3.1 Common event envelope

Every inter-layer message uses one envelope (AP6), serialisable (JSON for development; a compact binary encoding may replace it after measurement).

| Field | Type | Meaning |
|---|---|---|
| `type` | string | e.g. `transcript.final`, `speaker.turn`, `sound.event`, `context.cue`, `notify.decision`, `system.state` |
| `source` | string | Emitting component and instance |
| `session_id` | string | Random per session; not linked to identity |
| `seq` | int | Per-source sequence number (gap = lost message) |
| `t_start`, `t_end` | float s | Interval on the session clock the event describes |
| `t_emit` | float s | When it was emitted (latency = `t_emit − t_end`) |
| `confidence` | float 0–1 or null | Calibrated where possible; null if not meaningful |
| `valid_until` | float s or null | After this, the event must not be presented |
| `provenance` | object | Model ID, version, runtime, host |
| `payload` | object | Type-specific |

Latency, staleness and loss are therefore measurable from logs without extra instrumentation (TESTING_PROTOCOL §3).

### 3.2 Wearable ↔ host protocol (logical)

| Direction | Messages |
|---|---|
| Wearable → host | Audio frames via a separately evaluated transport; button events, battery level and firmware heartbeat over the low-rate control link. AP-C proposes validation of a pre-certified USB-receiver wireless-mic category; it selects no product and does not approve a purchase (COMPUTE_ARCHITECTURE.md §4) |
| Host → wearable | Haptic pattern ID + intensity, status LED state, time sync ping over paired BLE control; this channel does not carry the audio stream |

Physical transport and framing are AP-C decisions.

### 3.3 AP-C deployment boundary (working direction, D-11 option A)

The compute assessment is recorded in COMPUTE_ARCHITECTURE.md. D-11 option A establishes a phone-first hybrid as the **working direction**, conditional on G-1…G-6. The portable core is intended to live on the identified, measured phone; wearable I/O is microphone, haptic, button and health; a nearby computer may implement only the temporary, location-transparent heavy context interface authorised by D-09 Option B. The core is explicitly testable with that computer absent. A Pi-class or Jetson-class host is a research/fallback candidate only, not a V1 selection. Cloud is not approved. No gate has yet been measured.

## 4. Execution model

| Aspect | Design |
|---|---|
| Style | Event-driven. Producers publish to the bus; consumers subscribe by `type` |
| Activation cascade | VAD gates layers 1–2; tier 1 gates tier 2 (layer 3); light context gates heavy context; user requests gate summaries. The always-on set is front end + VAD + tier-1 watcher + DSP alarm path + light context [EST: the cheapest components] |
| Concurrency | Real-time-critical work (front end, VAD, tier 1, alarm DSP) is never queued behind model inference. Heavy inference runs in separate workers so it can be paused, unloaded or restarted without stopping capture |
| Back-pressure | If a consumer falls behind, it drops to the newest data and reports the gap; it never makes captions arrive later and later |

### 4.1 Timing budgets (see AP-E targets in SYSTEM_REQUIREMENTS.md §10)

| Path | Budget component | [EST] |
|---|---|---|
| Caption (SR-COM-02, p95 ≤ ⟨1.5 s⟩ after word end) | wearable capture + link | 0.05–0.25 s |
| | front end + VAD | ≤ 0.05 s |
| | ASR (chunk + compute) | 0.5–1.0 s |
| | coordination + render | ≤ 0.1 s |
| Sound alert (SR-ENV-03, p95 ≤ ⟨2 s⟩ onset → haptic) | analysis window | ≈ 1 s |
| | tier-2 confirmation | ≤ 0.3 s |
| | coordination + BLE haptic command | ≤ 0.1 s |

If measured components exceed their share, the gap is reported against the requirement; the requirement is not loosened (owner condition 4).

## 5. Resource strategy

### 5.1 Techniques and where each applies

| Technique | Applied to | Expected benefit | Risk | How verified (Stage 2) |
|---|---|---|---|---|
| Event-driven execution | Layers 1, 2, 3-tier-2, 4-heavy | Expensive models idle in silence and quiet rooms | Missed onsets if gating is late → ring-buffer look-back and VAD hang-over | Duty-cycle and missed-onset counts on recorded sessions |
| Streaming inference | Layer 1, layer 2 | Bounded latency, bounded memory | Lower accuracy than offline decoding | WER/DER streaming vs offline on the same data, both reported |
| Quantisation (int8 / 4–5-bit) | Large models in every layer | 2–4× smaller memory and files [EST] | Accuracy loss varies by model and language | Every model benchmarked at full and quantised precision; never assume |
| Shared processing | Layer 0; features only when identical | One capture, one buffer, one VAD | Mismatched features silently hurt a model | Per-model accuracy with shared vs own features |
| Model unloading | Tier 2, heavy context, sometimes diarisation embedder | Frees memory while idle | Reload latency on first use | Cold-start latency measured; resident set chosen from data |
| Workload scheduling | Layer 5b | Priority to P0 path and captions under load | Starvation of low-priority work | Load tests with all subsystems active |

### 5.2 Resource governor (5b) policy

1. **Never evicted:** front end, VAD, tier-1 watcher, DSP alarm path, coordination, presentation.
2. **Preferred resident:** streaming ASR, diarisation (core path).
3. **Loaded on demand:** tier-2 confirmer, heavy context.
4. Decisions use measured memory, CPU, temperature and battery, not fixed timers.
5. Every load, unload, delay or degradation is logged and, where it changes what the user can rely on, shown (§5.5).

### 5.3 Model tiers per host

Each subsystem may have a different model on each host. The **vision requirement is the same on every host**; the tier records what that host currently achieves, measured.

| Host | Role | Constraint |
|---|---|---|
| Development (M2, 8 GB) | Build, benchmark, debug; may run everything with scheduling | Shares RAM with IDE and browser. Limits here are not product limits (CR-001) |
| Portable (AP-C) | V1 core path on 8 March (D-09) | Phone-first hybrid approved under D-11 option A, subject to compatibility checks; battery, thermal, OS memory and audio-input limits must be measured (COMPUTE_ARCHITECTURE.md §3) |
| Nearby computer (temporary, D-09) | V1 heavy context only | Must be removable (§6) |
| Future wearable | Sensing, haptics, display; compute later | Future-engineering tier |

### 5.4 Memory budget on the development host [EST, to be replaced by measurement]

| Item | Budget |
|---|---|
| macOS + IDE + browser | 4–5 GB [EST] |
| Pipeline (all layers resident except heavy context) | ≤ 2.5 GB proposed |
| Heavy context on the same host | Loaded only with others unloaded, or run on the nearby computer |

If measurement shows the core path needs more, the response is a model-tier or scheduling change on the development host, recorded, not a lower requirement.

### 5.5 Degradation ladder (runtime behaviour under resource pressure)

Targets are measured at level 0. Degraded levels exist so the device fails visibly instead of crashing; they do not redefine success.

| Level | What changes | User sees |
|---|---|---|
| 0 | Full operation | — |
| 1 | Heavy context paused/unloaded | "Summary unavailable" |
| 2 | Tier-2 confirmer unloaded; tier-1 + DSP alarm alerts flagged lower confidence | "Sound alerts: reduced confidence" |
| 3 | Diarisation paused; captions continue unlabelled | "Speaker labels paused" |
| 4 | Captions paused; alarm path continues | "Captions paused" |
| — | Alarm path never degraded; if it fails | "Sound alerts OFF" (persistent) |

## 6. Option B: removing the nearby-computer dependency (owner condition 3)

| Mechanism | Detail |
|---|---|
| Same interface | Heavy context is called through the event envelope; local and remote implementations are interchangeable |
| Core path independent | Captions, diarisation, environmental alerts and haptics are tested with the nearby computer switched off (Stage 5 test, to be written) |
| Exit plan recorded | Stage 6 V2 roadmap must state what it takes to run heavy context on the portable host (model, memory, energy), from Stage 2 benchmarks |
| Privacy | Remote link off by default, local network only, encrypted, transcripts not audio; assessment per CR-007 before first use |

## 7. Privacy and security architecture

| Data | Where | Lifetime |
|---|---|---|
| Raw audio | RAM ring buffer | Overwritten within ⟨30 s⟩; never written to disk unless the user starts a consented test recording (SR-PRIV-02, 03) |
| Speaker embeddings | RAM | Session only (SR-COM-04) |
| Transcripts | RAM rolling memory | Session only unless the user saves (SR-PRIV-02) |
| Event logs for evaluation | Disk, opt-in | Without audio or text content by default (timings, types, confidences) |
| Network | None by default (SR-PRIV-01); wearable link encrypted/paired (AP-C) | — |

## 8. Failure model

| Failure | Detected by | User-visible state | Recovery |
|---|---|---|---|
| Mic disconnected / silent | Front-end health (digital silence, link gap) | "Microphone not receiving" | Auto-reconnect; persistent until resolved |
| Wearable link lost | Heartbeat timeout | "Wearable disconnected — haptics off" | Reconnect within ⟨10 s⟩ (SR-HW-02) |
| Model worker crash | Watchdog | Layer-specific degraded state | Restart; count logged |
| Overload | Governor | Degradation ladder level | Restore when resources return |
| Battery low (wearable or host) | Battery reports | "Battery low: alerts may stop" | — |
| Clock drift between wearable and host | Time-sync pings | None unless latency budget breached | Re-sync |

## 9. Architecture decisions (proposed in AP-B)

| ID | Decision | Rejected alternative | Reason |
|---|---|---|---|
| AD-01 | Six layers + shared front end, event bus, common envelope | Monolithic pipeline | Each layer replaceable and benchmarkable; hosts can change |
| AD-02 | Coordination owns all notifications | Each subsystem alerts directly | Attention budget and unified priority are impossible otherwise |
| AD-03 | Two-tier environmental cascade with ring-buffer look-back | One large classifier always on | Same capability at lower average cost; recall/precision tuned separately |
| AD-04 | Independent DSP alarm path | ML only | Diversity for the most consequential class |
| AD-05 | Heavy context off the critical path and location-transparent | Context inside the caption path | Captions never wait; enables Option B and its later removal |
| AD-06 | Resource governor with visible degradation ladder | Static configuration | Same code across hosts with different resources |
| AD-07 | Per-host model tiers, chosen by benchmark | One model set for all hosts | Development-host limits must not dictate product capability |

## 10. Requirement traceability

Every requirement in `SYSTEM_REQUIREMENTS.md` maps to the component that satisfies it. Checked by `tools/moniq_trace_check.py`. The approved AP-E requirements add trace rows for the governance changes. Verified results are recorded separately.

| Requirement | Satisfied by |
|---|---|
| SR-COM-01 | L1 streaming ASR |
| SR-COM-02 | L0 → L1 → L5 → L6 timing budget (§4.1) |
| SR-COM-03 | L2 online diarisation |
| SR-COM-04 | L2 privacy rules; §7 |
| SR-COM-05 | L4 light tier (name/keyword cues) |
| SR-COM-06 | L4 heavy tier (benchmark-gated) |
| SR-COM-07 | L1 confidences; L6 styling |
| SR-ENV-01 | L3 tier 1 + tier 2 |
| SR-ENV-02 | L3 dual alarm path |
| SR-ENV-03 | §4.1 alert budget |
| SR-ENV-04 | L5a dedup, suppression, priority |
| SR-ENV-05 | L3 output language; L6 alert view |
| SR-HW-01 | Wearable unit → L0 input; AP-C capture/host boundary (COMPUTE_ARCHITECTURE.md §4) |
| SR-HW-02 | §3.2 protocol; §8 link-loss handling; AP-C transport evidence and soak-test gates (COMPUTE_ARCHITECTURE.md §4) |
| SR-HW-03 | L6 haptic pattern IDs; wearable pattern library |
| SR-HW-04 | L6 controls → L5 |
| SR-HW-05 | Wearable unit; AP-C documents host/transport power uncertainty, but no runtime is claimed until measured (COMPUTE_ARCHITECTURE.md §§3–4) |
| SR-HW-06 | Wearable unit (AP-C, Stage 4 enclosure) |
| SR-HW-07 | Wearable unit (AP-C power design) |
| SR-UI-01 | L6 caption view |
| SR-UI-02 | L0 health, L5c watchdog, §5.5, §8 |
| SR-UI-03 | L6 status |
| SR-PRIV-01 | §7 network: none by default; cloud assessment framework and explicit non-approval (COMPUTE_ARCHITECTURE.md §6) |
| SR-PRIV-02 | §7 RAM-only audio and transcripts |
| SR-PRIV-03 | §7 consented test recordings |
| SR-SAFE-01 | L3 language rules; L6 strings (reviewed per release) |
| SR-SAFE-02 | L3 dual path; failure analysis in TESTING_PROTOCOL (before Stage 5) |
| SR-PERF-01 | §4, §5 |
| SR-PERF-02 | §3.1 envelope timings; L5b resource measurements |
| SR-PERF-03 | L5c watchdog; §5.2 |
| SR-CTX-01 | L4 light context and bounded session memory; approved placement constraint in §6 |
| SR-COORD-01 | L5a shared ranking, attention budget, deduplication and stale-event rejection |
| SR-ARCH-01 | §3.3 portable placement and §6 computer-disconnected trial |
| SR-ARCH-02 | L6 device adapters; AP-C glasses and host assessment; costed progression review |
| SR-PRIV-04 | §§6–7 local-first boundaries; AP-C cloud-assessment framework and D-05 |

## 11. Open questions passed to later packages

| Question | Package |
|---|---|
| D-11 option A: phone-first hybrid is the working direction; exact phone and transport product remain unselected and G-1…G-6 are unmeasured | Stage 2/3 host-specific evidence; later owner purchase approval |
| Any glasses platform after D-03: SDK terms, UK availability, display readability, audio/data route, fit and power | Future engineering; AP-C paper evaluation completed |
| Candidate models and runtimes per layer; whether one runtime family can serve all layers on all hosts | AP-D |
| Measure the approved subsystem gates in SYSTEM_REQUIREMENTS.md §10 | Stage 2 and later integration |
| Whether the always-on set fits the portable host's energy budget for ⟨4 h⟩ | Stage 3/5 measurement; AP-C deliberately supplies no runtime claim |
