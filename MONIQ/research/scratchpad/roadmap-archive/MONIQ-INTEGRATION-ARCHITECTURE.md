# MONIQ integration architecture (Phase 0 deliverable)

| | |
|---|---|
| Date | 2026-12-03 |
| Status | **Proposal for owner review.** Nothing is implemented; no MONIQ repository exists yet |
| Product | **MONIQ**: environmental awareness and communication for **deaf and hard-of-hearing** users. Separate from Second Sight (blind and low-vision users) in identity, requirements, outputs and safety case |
| Companion | `MONIQ-PHASE0-SECOND-SIGHT-AUDIT.md` |

---

## 1. Principles

1. **Separate product, separate repository.** MONIQ never edits Second Sight. It consumes Second Sight components only through **pinned versions and adapters**.
2. **Audio first.** MONIQ's core value (alarms, horns, sirens, someone calling the user, speech) is in sound. Second Sight contributes **none** of it; vision is supporting evidence.
3. **Evidence over assertion.** Every observation carries a source, timestamp, calibrated confidence and status: OBSERVED / INFERRED / CORRELATED / UNRESOLVED. Fusion may lower certainty without new evidence, never raise it.
4. **Never present an assumption as fact.** Wording is generated from status: "Horn detected" (observed) ≠ "Vehicle approaching" (inferred) ≠ "Possibly the same event" (correlated).
5. **One clock, explicit order.** All sensors are stamped on one monotonic session clock with a measured error bound. Equal timestamps are never treated as proof of order.
6. **Fail visible, not silent.** If a sensor or model degrades, MONIQ tells the user that coverage is reduced. **Silence must never read as "nothing is happening".**
7. **Measured before claimed.** No capability ships without its acceptance criteria met on real recorded data, with independent annotation.

---

## 2. Target architecture

```
SENSORS (hardware abstraction layer: Mac dev rig → wearable)
  mic array ─┐  camera(s) ─┐  (later: IMU)
             ▼             ▼
interfaces/  SensorFrame{source, t_session, t_device, clock_error, payload}
             │
intelligence/
  ├─ audio/     sound-event detection, direction of arrival (needs ≥ 2 mics), duplicate suppression ─► AudioEvent
  ├─ speech/    voice activity, ASR, diarisation, name-calling detection                       ─► SpeechSegment
  ├─ vision/    ADAPTER over Second Sight (pinned): YOLO + ByteTrack + TrackMemory + EventDetector ─► VisualTrack/Event
  ├─ spatial/   ADAPTER over second_sight_world (after H1/H2 fixed): angles, staleness, relations   ─► SpatialSnapshot
  ├─ language/  (Phase 5) translation, summaries
  ├─ attention/ priority, de-duplication, user modes
  └─ safety/    safety-class events, degradation monitor, never-suppress rules
             │
world_model/  persistent entities (sound sources, people, vehicles) with evidence lists, time-aware views
event_engine/ correlation (audio ↔ visual ↔ speech), event lifecycle (started / continuing / ended)
             │
output/      visual text, direction glyph, haptic pattern, transcript pane: status-aware wording
evaluation/  MONIQ metrics (audio events, speech, fusion, alerts) + reused Second Sight lab components
```

### 2.1 How Second Sight is consumed

| Layer | Mechanism | Why |
|---|---|---|
| `second_sight_core`, `second_sight_lab` (selected modules) | A **pinned dependency** (git commit of Second Sight, installed read-only), wrapped by `moniq/intelligence/vision/second_sight_adapter.py` | No copy drift; Second Sight stays untouched; upgrades are explicit |
| `second_sight_world` | The same, **only after** the H1/H2 fixes and independent verification | Its staleness contract is safety-relevant |
| Speech output | **Not consumed** | Different users and outputs |
| A future shared library | Only if both products need the same change. Extracting it is an **owner decision** | Avoids premature coupling |

### 2.2 Core record types (Phase 1)

`SensorFrame`, `AudioEvent`, `SpeechSegment`, `VisualTrack`, `SpatialSnapshot`, `Observation`, `CorrelatedEvent`, `Alert`. Every record has:
- session timestamp and clock-error bound;
- source and model version;
- raw score and calibrated probability (separate fields);
- status;
- an evidence trace;
- `valid_until`.

---

## 3. Build list by phase (reuse against new)

| Phase | Reused from Second Sight | New in MONIQ |
|---|---|---|
| 1 Foundation | Lab patterns: manifests, runner, splits / access log, stats | Repository, record types, async event bus, shared clock, simulated sensors, uncertainty model, Second Sight adapter interface |
| 2 Audio | Evaluation patterns only | **Everything**: microphone I/O, sound-event models, direction of arrival, audio dataset, metrics |
| 3 Vision / spatial | Core tracking and memory, lab detection and tracking metrics, recorder, (later) `second_sight_world` | Vehicles, outdoor evaluation, multi-camera, depth (new sensors or models), scene graph |
| 4 Fusion | Staleness and provenance ideas from `second_sight_world` | Audio-visual association, confidence fusion, conflict handling, event lifecycle |
| 5 Communication | None | ASR, diarisation, speaker-to-face association, translation, privacy |
| 6 Attention | None (SpeechPolicy is the wrong model) | Priority engine, modes, suppression summaries, preferences |
| 7 Wearable | None | Hardware, thermal, battery, supervised trials |

---

## 4. Measurable acceptance criteria (templates; **values to be frozen by the owner** before each phase)

| Phase | Criterion |
|---|---|
| 1 | Simulated multi-sensor replay is deterministic (byte-identical event logs); ordering is correct under clock jitter of ±ε; every record validates against its schema; 100% of records carry a status and timestamp |
| 2 | Per sound class on **own recorded** DEV and HOLDOUT (split by session and location): recall ≥ R_c at ≤ F_c false alerts per hour of ordinary background. **Safety classes** (smoke or fire alarm, siren, horn): recall target set first, false-alert budget second. Detection latency p95 ≤ L ms. Direction error ≤ D° where measured (≥ 2 mics). Duplicate rate ≤ U per event |
| 3 | Person and vehicle recall and precision per distance band and lighting; track identity switches per minute; staleness: no object served after `valid_until` (test) |
| 4 | Correlation precision ≥ P (an audio and visual pair claimed as one event really is one); no CORRELATED event worded as fact; conflicting evidence surfaces as UNRESOLVED |
| 5 | WER ≤ W per noise condition; diarisation error rate ≤ DER; speaker-to-face association accuracy; end-to-end caption latency p95 ≤ C ms |
| 6 | Alerts per hour within the user-set budget; **zero suppression of safety-class events**; user-rated usefulness in supervised sessions |
| 7 | Battery life ≥ B h, thermal ≤ T °C at the skin, all phase criteria re-met on the device, supervised user validation passed |

**Every phase also requires:**
- automated tests;
- documented limitations;
- an independent review before the next phase;
- a pre-registered holdout, scored once.

---

## 5. First audio targets (Phase 2 scope proposal)

Order by user value **and** measurability. Inside a class, recall matters more than precision:

1. **Smoke or fire alarm**: standardised temporal patterns (for example T3 in many regions); highest safety value.
2. **Doorbell and knocking.**
3. **Emergency siren** (presence first; approach or recession only later, from Doppler or level trend, as research).
4. **Car horn.**
5. **Someone calling the user's name**: needs voice activity, keyword spotting and enrolment of the name; privacy-sensitive.
6. **Shouting, glass breaking**: later, higher false-alert risk.

Candidate model families (to be verified against primary sources before any use; all **[unverified]** here): AudioSet-trained taggers (for example YAMNet, PANNs, AST or BEATs-class models) for broad classes, plus small specialised detectors for alarms and doorbells. Direction of arrival needs a microphone array with known geometry; a single laptop mic cannot do it.

---

## 6. Datasets

- **Own recordings are mandatory:** homes, streets, transport, with consent; real alarms tested under supervision.
- Public datasets (for example AudioSet, ESC-50, FSD50K, UrbanSound8K) serve **development only**. Each licence must be checked before use.
- Annotation must be independent of the analyst and the assistant (Second Sight lesson).
- Private recordings stay local. Nothing is uploaded to external services without approval.

---

## 7. Safety, regulatory and privacy considerations (decisions needed)

1. **MONIQ is not a certified alerting device.**
   - Deaf and hard-of-hearing users rely on certified visual or vibrating smoke alarms and doorbells.
   - MONIQ must be positioned as **supplementary** and must never advise removing them.
   - Wording must avoid implying guaranteed detection.
2. **Hazard wording** ("Potential vehicle hazard — left") makes safety-relevant claims.
   - Before any such output: a hazard analysis (FMEA), with missed-alert and false-alert harms analysed.
   - The regulatory status of an assistive or medical-adjacent wearable (for example UK MHRA / CE) must be **reviewed by a qualified person**.
3. **Privacy.** Continuous audio and video of third parties raises data-protection issues (UK GDPR, consent, recording laws), especially for transcription and speaker identification.
   - Default should be on-device processing.
   - No retention by default.
   - A visible recording indicator.
4. **Licences:** Ultralytics AGPL-3.0; ASR and audio model licences; dataset licences.

---

## 8. Owner decisions before Phase 1

1. Create a **separate MONIQ repository** (I cannot create repositories; once it exists it can be attached to a session).
2. Reuse mechanism: a pinned Second Sight dependency through an adapter (recommended), or copying.
3. Development hardware: the Mac as development rig, and which microphone array (direction of arrival needs ≥ 2 mics).
4. Licence strategy (AGPL Ultralytics, or alternatives for a commercial product).
5. Whether to fix Second Sight's `second_sight_world` H1/H2 first, since MONIQ Phase 3 would reuse it.
6. Data-collection consent and privacy policy for own recordings.
7. Who performs independent annotation and reviews.

---

## 9. Recommendation

Proceed to **Phase 1 (foundation) only after** decisions 1–3 in §8.

Phase 1 is fully testable without hardware:
- record types;
- the shared clock and ordering;
- the event bus;
- simulated sensors;
- the Second Sight vision adapter;
- the evaluation skeleton.

Start Phase 2 data collection planning in parallel, because own-recorded audio is the long-lead item.
