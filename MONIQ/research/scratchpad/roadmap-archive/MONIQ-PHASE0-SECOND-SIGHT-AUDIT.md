# MONIQ Phase 0: Second Sight technical audit

| | |
|---|---|
| Date | 2026-12-03 |
| Purpose | Establish exactly what Second Sight contains, what has been tested, what works and what MONIQ can safely reuse. **Second Sight and MONIQ are separate products**; this document only audits Second Sight from MONIQ's point of view |
| Method | Read-only. Repository `amirrahimi20212004-oss/Second-Sight` inspected on all branches; test suites run in detached worktrees; prior research documents read. No file, branch or experiment changed |
| Evidence labels | **[verified-tested]** passes automated tests here · **[verified-real]** measured on real data · **[assistant-judged]** my own judgement, not independent · **[unverified]** not tested · **[missing]** does not exist |

---

## 1. Repository state (verified 2026-12-03)

| Item | State |
|---|---|
| Production branch | `main` @ `6e68f36` (V0.3) |
| Research and feature branches | `ss-perception-001-x1` 7c676c5, `-x2a` 20988f8, `-x4` 5dac8c7, `ss-perception-002` b646665 (P2-B pilot mid-flight), `claude/serene-babbage-fzcllc` b646665, `ss-spatial-001` 395e3c0, `ss-spatial-002` 388211e, `ivp-spatial-002-docs` ea6c131, `claude/fervent-einstein-2r9vy7` b1a107e (SS-LEARNING-001) |
| Working tree | Clean, apart from one untracked file the owner asked not to commit: `docs/IVP-001-PHASE-1-REPORT.md` |

**Test runs in this cloud container (Linux, Python 3.13, no camera, microphone, `cv2`, `ultralytics` or `scipy`):**

| Branch | Tests run | Result |
|---|---|---|
| `main` | 224 | 34 errors, all `ModuleNotFoundError` (20 ultralytics, 10 cv2, 4 scipy); 1 skip; 4 expected failures. Identical to the recorded baseline |
| `ss-spatial-002` | 340 | Same 34 errors; no new failures |
| `claude/fervent-einstein-2r9vy7` | 312 | Same 34 errors; no new failures |

**Tests that cannot run here:** every test that needs the camera stack, YOLO inference or `scipy`, including `test_second_sight_v03.py` and `tests/test_diagnostics.py`.

**Camera (Phase 0 task 5): NOT VERIFIED.** The container has no `/dev/video*` and no audio device. Verifying it needs the owner's Mac (AVFoundation index 1; per SS-004 E1, "camera indices are not permanent") under supervision, as described in the Second Sight README.

---

## 2. What Second Sight is

A cautious, single-camera, macOS object-awareness prototype for blind and low-vision users. Its pipeline:

```
camera ─► YOLO11n + ByteTrack (Ultralytics) ─► TrackMemory (lifecycle) ─► EventDetector
       ─► SpeechPolicy (blind-user wording; no distance or safety words) ─► macOS `say` + stereo cue
```

It deliberately does **not** estimate distance, collision risk, world motion or safe paths. It has **no audio-input intelligence of any kind**.

---

## 3. Verified capability matrix

| Capability (MONIQ wording) | Second Sight status | Evidence |
|---|---|---|
| Object detection (80 COCO classes) | **Exists.** YOLO11n, conf > 0.55, max 10 boxes | [verified-real] COCO val2017: mAP 38.68; recall 35.1% overall, 9.1% on small objects (SS-003) |
| Person detection | Exists (COCO "person") | [verified-real] COCO person recall 46.8% at the live setting, precision 96.1% |
| Vehicle detection | Exists only as COCO classes (car, bus, truck, motorcycle, bicycle) | **[unverified]** never evaluated by Second Sight, which is indoor-focused |
| Tracking | **Exists.** ByteTrack plus lifecycle memory (tentative → active → lost → expired) | [verified-tested] synthetic suites; TrackEval-aligned metrics (SS-003A). [assistant-judged] real recordings show label transfer between objects (SS-004 E2 bt:116) |
| Temporal memory, object lifecycle | **Exists** (`second_sight_core`) | [verified-tested] about 50 core tests pass here |
| Movement estimation | Exists, **image-plane only** (left/right/up/down, with certainty and camera-motion suspicion) | [verified-tested]. Not world motion; **"approaching" is not measurable** |
| Left / centre / right position | Exists (horizontal thirds) | [verified-tested] |
| Camera-relative angles, staleness-safe world model | **Research branch only**: `second_sight_world` (ss-spatial-002) | [verified-tested] 116 synthetic tests. Self-review verdict B (conditionally accepted). **Two open high-severity defects:** H1, a held view can serve stale objects; H2, identity reuse after expiry |
| Depth / distance | **[missing]** (forbidden by design) | — |
| Structured event logging | **Exists.** JSONL events, per-frame traces | [verified-tested] |
| Recording and diagnostics | **Exists.** Camera recording with per-frame capture timestamps (`second_sight_diag/recorder.py`) | [verified-tested] partly; camera tests need `cv2` |
| Evaluation infrastructure | **Exists, strong**: `second_sight_lab` (matching, AP, calibration, CLEAR-MOT / IDF1, paired bootstrap, Holm, sealed holdout access log, run manifests, Linux resource monitor) | [verified-tested] and used in completed experiments X1, X3, X4, P2-A |
| Continuous learning / data engine | **Research branch only**: `second_sight_learning` (SS-LEARNING-001) | [verified-tested] synthetic only. IVP-001 Phase 1 found **9 critical or high governance defects** (forgeable sealed access, unauthenticated approvals …). Real models never exercised |
| Unknown-object handling | **[missing]** (unknown objects are silent or misnamed) | [verified-real] 96% of unfamiliar objects silent (X2a) |
| Audio input, sound events, speech recognition, direction of sound | **[missing]** | — |
| Multi-camera, sensor fusion | **[missing]** | — |
| Real-world accuracy on its own camera | **[missing]**: no independently annotated own-camera dataset | S1 is [assistant-judged]: 20 of 23 announcements wrong |

---

## 4. Reusable components for MONIQ

| Component | Reuse verdict | Conditions |
|---|---|---|
| `second_sight_core`: records, memory, motion, events, config, event_log (1,363 lines, pure Python, no camera or model imports) | **Reusable** as MONIQ's first visual-track layer | Reuse unchanged, by pinned commit. Its outputs are image-plane only. Its `speech.py` is Second Sight-specific: **do not reuse** |
| `second_sight_lab` evaluation (`detection.py`, `tracking.py`, `stats.py`, `splits.py`, `manifest.py`, `runner.py`, `assignment.py`, `schema.py`, `resources_linux.py`) | **Reusable**, high value | The audio-event and speech metrics MONIQ needs do not exist; add them in MONIQ's own evaluation package, following the same patterns |
| `second_sight_diag/recorder.py`, `trace.py` | **Reusable as a pattern**; the camera recorder is reusable as-is on macOS | MONIQ needs synchronised audio and video recording on one clock (new) |
| `second_sight_world` (ss-spatial-002) | **Reusable concept and code after H1/H2 are fixed and independently verified** | Its staleness contract, angle conventions and provenance model suit MONIQ's world model. It is image-plane plus angles only (no depth) |
| YOLO11n configuration and its measured baseline | **Reusable as the visual baseline** | Vehicles and outdoor scenes were never evaluated. **AGPL-3.0 licence** (Ultralytics) |
| `second_sight_learning` | **Not reusable yet** | Its IVP-001 defects must be fixed first |
| `SpeechPolicy`, `AudioAnnouncer`, `FORBIDDEN_TERMS` wording | **Not reusable** | Built for blind users' audio output; MONIQ's output is visual and haptic for deaf users |
| Research method (pre-registration, sealed holdouts, independent verification) | **Reusable as process** | — |

---

## 5. Unfinished work in Second Sight (it stays Second Sight's, not MONIQ's)

1. **SS-D1**: own-camera evaluation dataset. Draft only; not approved.
2. **SS-005 E3** (VLM verifier): blocked by memory aborts on the M2.
3. **SS-PERCEPTION-002 P2-B pilot**: mid-flight; P1 onwards need approval. The formal P2-B is not approved.
4. **SS-SPATIAL-002**: conditionally accepted; H1/H2 open; independent verification outstanding.
5. **SS-LEARNING-001**: IVP-001 critical defects open.
6. **SS-MULTIMODAL-001 roadmap**: planning documents only, never committed.
7. **Live latency** at the real camera resolution on the M2: never measured.
8. **Perception audit (2026-11-27)**: recommends SS-D1 plus SP-1; nothing approved.

---

## 6. Architectural weaknesses relevant to MONIQ

| # | Weakness | Consequence for MONIQ |
|---|---|---|
| W1 | **No real-world ground truth** for anything | Every MONIQ capability needs its own recorded, independently annotated dataset |
| W2 | **Single camera, image plane, no depth, no ego-motion** | "Approaching", "behind you" and distance cannot come from Second Sight; they need new sensors or models |
| W3 | **macOS-bound I/O** (AVFoundation index, `say`, `afplay`) | MONIQ needs a hardware abstraction layer from day one |
| W4 | **Per-source clocks** (monotonic camera time) | Audio-visual fusion needs one shared clock and explicit ordering (lesson from GR-33 and SS-SPATIAL: equal timestamps do not prove order) |
| W5 | **Confidence is uncalibrated**, and confident errors were common on own data | MONIQ must calibrate every detector and support "unknown" |
| W6 | **AGPL-3.0 dependency** (Ultralytics YOLO) | A closed commercial wearable would need an Ultralytics enterprise licence or alternative models (for example Apache-2.0 RF-DETR). **Owner decision** |
| W7 | **Safety stance** | Second Sight forbids safety claims. MONIQ's vision includes hazards and alarms, which needs its own safety case (§7 of the integration document) |
| W8 | **Compute**: M2 8 GB is already tight (E3 aborts) | MONIQ's audio, speech and vision models together need a compute budget and probably a phone or edge companion |

---

## 7. Phase 0 exit status

| Exit requirement | Status |
|---|---|
| Know what can be reused | **Met** (§4) |
| Know what needs fixing | **Met** (§5, §6) |
| Know what needs building | **Met** (§3 [missing] rows; integration document §3) |
| Camera functionality verified | **Not met**: needs a supervised check on the owner's Mac |
| Test suite fully run | **Partly**: 190 of 224 `main` tests run; 34 need dependencies that are not installed here (installing them needs approval) |

**Phase 0 is substantively complete except for camera verification.**
