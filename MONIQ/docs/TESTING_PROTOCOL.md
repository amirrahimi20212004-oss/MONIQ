# MONIQ V1 — Testing protocol

| Item | Value |
|---|---|
| Version | 0.3 (2026-12-08) |
| Status | Evidence rules in force from Stage 0. Detailed test procedures are written in Stage 2 (software) and Stage 5 (system), **before** the tests they govern are run |

## 1. Evidence rules (apply to every result in every MONIQ document)

1. **No number without a source.** Every metric cites the run: commit hash, command, input data identifier, date, machine.
2. **Test sets are declared before tuning.** A test set used to choose a model or threshold becomes a development set; final numbers come from a set not used for choices. The repository's existing `second_sight_lab` manifest and sealed-split tools (`manifest.py`, `splits.py`) are the intended mechanism (component map: ADAPT for MONIQ Eval).
3. **Failures are recorded, not deleted.** A failed run stays in the log with its cause.
4. **Realistic conditions are mandatory.** Quiet-room-only results are reported as such and never as headline figures (`SYSTEM_REQUIREMENTS.md` §1).
5. **Self-evaluation is labelled.** Results judged only by the owner or by Claude are marked "self-assessed".
6. **No user feedback is invented or paraphrased beyond what was said.** User testing happens only within decision D-02.
7. **Container results ≠ MacBook results.** Tests run in a cloud container prove code correctness only; performance numbers come from the target host.

## 2. Test levels

| Level | What | When | Tooling |
|---|---|---|---|
| Unit | Pure functions, rules, parsers | Every commit | `python -m unittest` (repository standard) |
| Component | ASR / diarisation / classifier on recorded files | Stage 2 | Scripts writing hash-verified run directories |
| Integration | Wearable ↔ host link, haptics, buttons | Stage 3 | Logged soak tests (≥ 60 min) |
| System | Wearable demonstrator end to end, latency, battery | Stages 4–5 | Procedures written before execution |
| Usability | Wearability, readability, haptic discrimination | Stages 4–5 | Within D-02 |

## 3. Metrics (definitions fixed now so results are comparable later)

| Metric | Definition | Requirement |
|---|---|---|
| WER | (S + D + I) / N words, after a fixed text normalisation (lower-case, punctuation removed, numbers as words); normaliser version recorded | SR-COM-01 |
| DER | Diarisation error rate = (missed speech + false alarm + speaker confusion) / total speech time, 0.25 s collar, overlap **included**; collar and overlap policy always stated | SR-COM-03 |
| Caption latency | Time from the end of a word in the reference audio (forced alignment or manual mark) to its first appearance on screen; report p50/p95 | SR-COM-02 |
| Event latency | Sound onset (annotated) → haptic actuation (logged on the MCU); p50/p95 | SR-ENV-03 |
| Per-class precision / recall | On event level, an event counts as detected if any detection overlaps it | SR-ENV-01/02 |
| False alerts per hour | Detections with no matching event / hours of audio | SR-ENV-02 |
| Real-time factor | Processing time / audio duration on the target host | SR-PERF-01 |
| Battery runtime | Full charge → shutdown under a scripted duty cycle; current measured with an inline meter | SR-HW-05 |

## 4. AP-D component benchmark plan

Execute in Stage 2 after the benchmark harness and fixtures are ready. Criteria come from the applicable requirements and AP-E review. The columns below are measurements to collect. AP-D records no measured model results.

### 4.1 Inputs and fair comparison

1. Use generated speech, non-speech and timing fixtures for harness checks. Before using existing recordings, document source, permitted use, privacy review, retention and licence. No recruitment, participant recording or identifiable participant data collection under the current owner restrictions. An approved, pinned LibriSpeech subset is one read-speech comparator with provenance. Its sample quality and training overlap limit what its scores establish for Zipformer. [Corpus and licence](https://www.openslr.org/12/)
2. Declare a tuning partition and a separate held-out partition before comparisons. Hold out source speakers, source clips and scene templates across partitions. Manifest each fixture with hash, audio format, condition (TC-Q, TC-G, TC-N or TC-E), expected words and times, anonymous speaker-turn map and any event onset/class. Use noise levels and overlap defined by the current test conditions, including synthetic scenes with exact annotations to debug timing. Identify simulated or read speech in the report and disclose gaps in real-world coverage.
3. On the M2/8 GB MacBook and the iPhone 15 Pro Max, use identical fixtures and model hash where feasible. Record OS/build, backend, model precision, threads, windows/hops, load order, input route, charge state, thermals and competing workloads. Record parity across converted artifacts. Keep run caches, weights and approved audio outside Git. Use the recorded Stage 2 disk plan and pin dependencies in a separate MONIQ environment.
4. Stage models locally before each network-disabled run. On the iPhone, use the actual device and keep the nearby context computer disconnected for the core test. Replay PCM at real-time pace for online latency. Run a separate accelerated fixture replay for throughput. For each candidate and condition, record cold model load and repeat warmed runs under the same settings. Keep failed launches, missed outputs and rejected model conversions in the results.
5. After isolated comparisons, replay the mixed workload with captions, speaker labels, sound detection, coordination and display active. Compare with context idle and context requested. Track queue growth, worker failures and recovery. Record elapsed runtime, process memory/footprint, CPU time, thermals and supported energy metrics. Log battery change as percentage points, with brightness, screen state, radios, workload and start/end charge recorded. Report joules or watts only from suitable measurement instrumentation.

### 4.2 Scorecards

| Area | Collect | Evidence separation |
|---|---|---|
| ASR and voice activity | WER by condition, clipped starts/ends, word timing alignment, first and stable partial latency, final latency, revisions, coverage and output confidence. Measure partial, final and display separately. | Report missed words separately from latency on detected words. Include silence and nonspeech false outputs. |
| Online anonymous diarisation | DER using §3 policy, speaker-count error, time to first usable label, revisions and assignment uncertainty during overlap. | Record emitted live labels and final relabelled output separately. Verify a new session resets labels and leaves no embedding files. |
| Environmental events and keywords | Per-class precision/recall, false alarms per hour, onset-to-event dispatch, similar-sounding cue errors, performance with speech overlaid and alarm-class vs nuisance sounds. | Report DSP, model and fused outputs separately. End-to-end onset-to-haptic uses an actual haptic timestamp in later integration. |
| Summary and context | Compare the extractive baseline and both local models on pinned synthetic transcripts with known facts, negatives and speaker-turn identifiers. Score factual omissions, unsupported claims, source-span validity, latency, peak memory and change to core latency with summary active. | Keep summary scores separate from captions and core acceptance. Label scripted assessments and retain only synthetic examples in Git. |
| Coordination and presentation | Replay simultaneous events, retries, stale candidates, rate limits and link-loss events. Verify priority, duplicate suppression, truthful availability indicators and display latency. | First test components with a simulated endpoint. Repeat later with the actual wearable, including haptic response. |
| Sustained host and USB audio | In the test app log the selected input route, frame timestamps/gaps, receiver reconnect, interruptions and lock/unlock transitions. Compare fixed fixture replay with controlled loudspeaker-to-receiver input. Measure responsiveness and resources during a continuous core session. | Owner tap check is preflight. A longer link soak with logged failures, portable-host and wearable runtime measurements, and the final integrated demonstration supply separate evidence. |

Use a shared monotonic clock within each device. Record sample-to-clock mapping, the offset or external marker used for cross-device timestamps, clock uncertainty and missing/lost detections. Report raw counts alongside p50/p95 and metrics by condition.

### 4.3 Run record and decision

Store a run record with repository commit, artifact and fixture hashes, host/settings, date, fixture condition, repetitions, expected outputs, observed metrics, limitations and pass status against the approved baseline. Use separate fields for proposed thresholds, approved thresholds and observed results. Compute aggregated metrics from run data and publish a host-specific trade-off table. Apply the [selection rule](SOFTWARE_SPECIFICATION.md#42-stage-2-selection-rule) after measuring both hosts. Flag missing data, a failed portable configuration and any unsupported operation explicitly.

Stage 2 adds executable component procedures (checkpoint CP-5, 2026-12-24). Stage 3 covers the hardware soak and integrated link. Stage 5 adds the detailed system and usability procedures under the existing governance.


## 5. AP-E acceptance checks

Apply the owner-approved gates in [system requirements §10](SYSTEM_REQUIREMENTS.md#10-approved-subsystem-performance-gates) for acceptance. Record any deferred gate as pending. For each run record host, commit and benchmark IDs, required conditions, approved threshold, observed result and pass, fail or inconclusive. Leave the results column blank until linked evidence exists.

| Check | Procedure and pass evidence |
|---|---|
| Portable core and privacy (SR-ARCH-01, SR-PRIV-01/02/04, SR-COM-04) | Disable internet connectivity while retaining the required local wearable link. Power off the nearby computer. Replay the mixed workload through the wearable path and verify all core functions and explicit optional-context status. Inspect local storage and logs after session reset for raw audio, text or embeddings retained contrary to policy. Exercise loss of the optional context path and confirm core operation continues. For any cloud proposal, inspect the written assessment and D-05 decision separately. |
| Speaker, context and coordination (SR-COM-03, SR-CTX-01, SR-COORD-01) | Compare annotated onset times with emitted anonymous labels. Verify cue precision and recall, summary timing and factuality on frozen synthetic transcripts, and context expiration. Replay conflict cases with all four candidate sources, expired events, duplicates and an alarm during exhausted low-priority budget. Log the exact delivery decisions for each input and run with context unavailable. |
| Resource and fault tests (SR-PERF-01/02/03, SR-UI-02) | Measure throughput with accelerated replay and latency and queue bounds with real-time playback. Record memory, CPU and device thermal state under matched workloads. Inject an input disconnect, local-link loss, simulated low battery state and worker failure. Verify health detection, explicit unavailable state and recovery. Keep injected failures separate from sustained normal-run crash counts. |
| Wearable link, runtime and inspection (SR-HW-01/02/04/05/07) | Confirm input format and local links using the intended hardware. Log dropouts and reconnection during the wearable link soak. Measure wearable runtime under the declared duty cycle, and log phone runtime and conditions separately. Demonstrate physical control actions and inspect electrical protection and charging before prototype runtime trials. |
| Documentary and governed checks (SR-ARCH-02, SR-PRIV-03, SR-SAFE-01/02, SR-HW-03/06) | Review the route to head-worn output and its dated costs. Inspect data permissions and retention records and review product claims and each alert class's false-positive and missed-event failure modes. Bench-check haptic outputs and enclosure properties. Reserve wearer and perception evidence for methods permitted under D-02 and standing restrictions. |

A clean MacBook mic playback is setup evidence. It does not supply an AP-E accuracy, timing, memory, reliability or battery result.

## 6. AP-F initial harness

Run from the repository root with Python 3.11 or later on macOS or Linux. Replay is local and generates PCM in memory.

~~~sh
python3 tools/moniq_benchmark.py --scene noisy --seconds 1800
python3 tools/moniq_benchmark.py --scene quiet --seconds 2 --paced
python3 -m unittest tests.test_moniq_benchmark
~~~

The accelerated command processes 30 minutes of repeated synthetic input as fast as possible. The paced command releases each frame at the end of its nominal capture interval and reports input scheduling lateness separately from frame compute time. Both report aggregate activity counts, CPU time, process peak RSS and a SHA-256 fingerprint of the PCM frames and labels. The quiet and noisy names identify generated fixtures, distinct from the approved acoustic conditions. They exercise the measurement path before running any model. A timed reliability run requires the actual workload for the full elapsed duration.

Score a local JSON export from a caption model using `python3 tools/moniq_benchmark.py --asr-results path/to/results.json`. Example layout with synthetic tokens:

~~~json
{"schema_version":1,"utterances":[{"id":"fixture-1","condition":"TC-Q","reference":["a","bell"],"hypothesis":["a","shell"]}]}
~~~

Provide each utterance exactly once against the frozen fixture manifest. Normalize reference and hypothesis using the same versioned routine from §3 before export. Use an empty hypothesis for missed utterances and empty references for annotated silence so false inserts count. The CLI reports corpus-weighted WER and operation counts by condition plus the input file hash. Keep the input outside Git. Check set coverage and run provenance against §4.3 before using a score for acceptance.
