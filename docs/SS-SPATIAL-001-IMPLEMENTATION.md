# SS-SPATIAL-001: Environmental spatial world model (implementation milestone 1)

| | |
|---|---|
| Status | **Implemented on the isolated research branch `ss-spatial-001`.** Not wired into the V0.3 runtime. Not a navigation or safety component. |
| Base | `main` at `6e68f36` (equal to `origin/main` when work began) |
| Package | `second_sight_world/` (pure Python: standard library + `second_sight_core`) |
| Scope excluded | Haptic encoding, simulation, hardware, firmware, depth estimation, audio changes, production integration, learning engine, training, protected data |

The world model is a **research representation of what Second Sight's existing perception reports**, in explicit coordinate frames, with provenance, freshness and uncertainty. It does not know distance, physical size, 3-D position or world motion, and it says so in every record.

---

## 1. Architecture

```
 EXISTING (unchanged)                                     SS-SPATIAL-001 (this milestone)                FUTURE (NOT IMPLEMENTED)
 ──────────────────────────────────────────────────      ─────────────────────────────────────────      ─────────────────────────────
 Camera / video / image ─► FrameSource (v03)
        │                                                  second_sight_world.ingest
        ▼                                                  validate_detections()  ◄── reasons for every
 YOLO11n + ByteTrack ─► extract_raw_detections (v03) ───►        │                     rejected detection
        RawDetection(label, confidence, bbox, tracker_id)        ▼
                                                           second_sight_core.TrackMemory.update  (reused)
                                                                 │  UpdateResult, TrackRecord, Observation,
                                                                 │  MotionEstimate, TrackState
                                                                 ├─► second_sight_core.EventDetector (reused) ─► SpeechPolicy ─► AudioAnnouncer
                                                                 ▼                                                 (existing audio: unchanged)
                                                           second_sight_world.WorldModelBuilder.build
                                                                 │  + CameraCalibration (pixel → angle)
                                                                 │  + derive_relations (image frame only)
                                                                 ▼
                                                           WorldSnapshot  ss.world/0.1 (immutable)  ──────────►  haptic encoder   [NOT IMPLEMENTED]
                                                                                                    ──────────►  multimodal orchestrator [NOT IMPLEMENTED]
                                                                                                    ──────────►  scene understanding / depth [NOT IMPLEMENTED]
```

`SpatialPerception` (`integration.py`) composes the existing components in the same order as `second_sight_v03.Pipeline.process`:
1. `TrackMemory.update`;
2. `EventDetector.process`.

It adds validation in front and the builder behind. **It does not replace `Pipeline`.** Its use in the live app is a later, separately approved integration step (§11).

## 2. Package structure

| File | Lines | Purpose |
|---|---|---|
| `second_sight_world/__init__.py` | 28 | Public API |
| `errors.py` | 23 | `WorldModelError`, `ValidationError`, `CoordinateFrameError`, `CalibrationError`, `OrderingError` |
| `coords.py` | 267 | Frames, `Interval`, `FrameSize`, `ImageBox`, `NormalisedBox`, `AngularPosition`, `AngularExtent` |
| `calibration.py` | 266 | `CameraCalibration`, `CalibrationUncertainty`, pixel → angle, box angular extent |
| `schema.py` | 431 | `Estimate`, `Freshness`, `Provenance`, `SpatialObject`, `Relation`, `Health`, `WorldSnapshot`, `validate_snapshot_dict` |
| `relations.py` | 113 | Image-frame relations, plus the list of relations that cannot be assessed |
| `ingest.py` | 89 | Detector-output validation with reasons |
| `builder.py` | 251 | `WorldConfig`, `WorldModelBuilder` |
| `integration.py` | 47 | `SpatialPerception` adapter over the existing core |

Tests:
- `tests/test_world_{coords,schema,relations,temporal,integrity,isolation}.py` (70 tests);
- fixtures in `tests/world_support.py`.

Benchmark: `benchmarks/bench_world.py`.

### 2.1 Existing interfaces consumed (verified on `main` @ 6e68f36)

| Interface | Location | Used for |
|---|---|---|
| `RawDetection(label, confidence, bbox, tracker_id)` | `second_sight_core/records.py` | Detector output (produced by `second_sight_v03.extract_raw_detections`) |
| `TrackMemory.update(detections, now, frame_index, w, h) -> UpdateResult` | `second_sight_core/memory.py` | Identity, lifecycle and motion (not reimplemented) |
| `UpdateResult` (`rejected`, `rejection_reason`, `renamed`, `identity_notes`, `camera_status`, `timestamp`, `frame_index`) | `memory.py` | Ordering, identity changes, camera-motion suspicion |
| `TrackMemory.records`, `TrackMemory.frame_index` | `memory.py` | Object state |
| `TrackRecord` (`track_id`, `state`, `label`, `last_observation`, `first_seen`, `hits`, `tracking_confidence`, `identity_uncertain`, `aliases`, `is_fallback`, `observed_in_frame`, `motion`) | `records.py` | Object fields |
| `Observation` (`timestamp`, `frame_index`, `label`, `confidence`, `bbox`) | `records.py` | Provenance (verbatim) |
| `MotionEstimate.as_dict()` | `motion.py` | Image-plane motion (copied, labelled `frame: image`) |
| `TrackState` | `records.py` | Lifecycle |
| `CameraStatus.SUSPECTED` | `motion.py` | Uncertainty note |
| `EventDetector.process` | `events.py` | Events (unchanged; returned alongside snapshots) |

**Verified behaviour of the existing core** (relevant to staleness; confirmed while testing):
- A track becomes LOST only when **both** `lost_after_missed_frames = 2` and `lost_after_seconds = 0.4` are reached.
- EXPIRED records are retained for `expired_retention_seconds = 2.0` and then removed.
- `TrackMemory` rejects frames whose timestamp goes backwards or whose frame index does not increase.
- It silently drops non-finite or zero-area detections (`_valid_detection`). The world model's `ingest` reports these with reasons instead.

## 3. Data schema (`ss.world/0.1`)

`WorldSnapshot.as_dict()` fields:
- `snapshot_id` (content hash);
- `sequence`;
- `schema`, `session_id`, `builder_version`, `config_digest`;
- `snapshot_time`, `frame_time`, `frame_index`, `frame_size`, `valid_until`;
- `calibration` (`ref`, `digest`, `source`);
- `health` (`validity`, `camera`, `calibration`, `input`, `reasons`);
- `objects`, `relations`, `unassessed_relations`, `rejected_inputs`, `identity_changes`, `expired_ids`.

Each **object** carries the following fields.

**Identity and lifecycle:**
- `object_id` (the TrackMemory record id) and `tracking_id` (`null` for IoU-matched fallback records);
- `category`, the confidence-weighted majority label;
- `detection_confidence` (the raw score, with a note that it is not a calibrated probability);
- `lifecycle` and `observed_now`;
- `identity_uncertain`.

**Geometry:**
- `box` (image px, with frame size and a `clipped` flag);
- `box_normalised`;
- `direction`: angular, with intervals or `"uncertainty": "unknown"`, and the calibration ref;
- `direction_status`;
- `angular_extent`.

**Physical quantities (all unknown in this milestone):**
- `depth`, an `Estimate`, always `basis: unknown` here;
- `position_3d`, always `null`, with its reason;
- `dimensions`, width and height Estimates, unknown;
- `orientation`, unknown.

**Everything else:**
- `motion_image`;
- `freshness`;
- `provenance`;
- `segmentation_ref` (`null`; no segmenter in the runtime);
- `uncertainty_notes`.

`validate_snapshot_dict` checks a serialised snapshot: fields, schema version, confidence range, frame-bounded boxes, angle range, units, no fabricated depth, and timestamps.

## 4. Coordinate conventions

| Frame | Unit | Origin | Axes | Produced? |
|---|---|---|---|---|
| `image` | px | top-left corner of the top-left pixel | +x right, +y **down** | Yes |
| `normalised` | 1 | top-left | +u right, +v down; range [0, 1] | Yes |
| `angular` | deg | optical axis | azimuth + = right; elevation + = **up**; each in (−90, 90) | Yes, only with a calibration matching the frame size |
| `camera_3d` | m | optical centre | +x right, +y up, +z forward (right-handed) | **Never**: needs depth |
| `world` | m | — | — | **Never**: needs a camera pose |

- Every value type carries a `frame`. Combining or comparing values from different frames, or from boxes with different frame sizes, raises `CoordinateFrameError`.
- There are no implicit conversions. A calibration is never applied to a frame of a different resolution. `scaled_to()` must be called explicitly, and it refuses aspect-ratio changes (crop or letterbox).
- Detector boxes up to 1 px outside the frame are clipped **and flagged**, with the raw box kept in provenance. Boxes further outside are refused.

## 5. Calibration

- **Model:** pinhole `fx, fy, cx, cy`, with optional Brown–Conrady distortion `(k1, k2, p1, p2, k3)` in the OpenCV convention.
- **Undistortion** is iterative (20 fixed-point iterations).
- `CameraCalibration.from_fov(hfov, vfov?)` records its assumptions in `notes`: principal point at the centre, no distortion model, and square pixels if `vfov` is omitted.
- **Required metadata:**
  - `calibration_id`, `version`, `source` (`measured`, `manufacturer_nominal`, `synthetic` or `assumed`);
  - free-text `provenance`;
  - `digest` and `ref` (`id@vN`), carried by every derived angle.
- **Uncertainty:** `CalibrationUncertainty(focal_px, principal_point_px, method)` holds worst-case half-widths. Together with a caller-stated box-centre bound (`WorldConfig.centre_bound_px`), `pixel_to_angle` returns intervals that cover every combination of the bounds. This is exact for the pinhole model. Under distortion it is approximate, because coefficient uncertainty is not modelled.
- **If either the calibration bound or the pixel bound is missing, the angle's uncertainty is reported as unknown.**
- **Not yet available:** no calibration exists for any real Second Sight camera. Only synthetic fixtures are used. A measured calibration (for example a checkerboard procedure) is a recommended next step (§12).

**A calibration gives directions, not distances.** Nothing in this package converts an angle or a box size into a distance.

## 6. Uncertainty handling

| Quantity | Representation |
|---|---|
| Detection confidence | Raw detector score with an explicit note; never relabelled as a probability |
| Tracking | `tracking_confidence` (seen ÷ window), `identity_uncertain`, aliases, identity changes |
| Direction | Interval or "unknown", per §5 |
| Depth, 3-D position, size, orientation | `Estimate(basis="unknown", reason=…)`. A known `Estimate` must carry an interval that contains its value, plus a method. A bare number is refused. |
| Motion | Image-plane `MotionEstimate` with its certainty; labelled `frame: image`; camera-motion suspicion is noted |
| Relations | Image-frame only; physical relations listed in `unassessed_relations` with reasons |

## 7. World-model construction

`WorldModelBuilder.build(memory, update, *, now, frame_size, camera, rejected_inputs)`:

1. Check the builder time, camera state, update presence, update timestamp, `update.rejected`, ordering against the last built frame, clock consistency, memory/update frame agreement, and frame size. **Any failure gives an invalid or unavailable snapshot with no objects** (§9).
2. Classify validity: `current` if the frame age is ≤ `max_frame_age_s` and the camera is `ok`; otherwise `stale`.
3. For each non-expired record, sorted by id (tentative records are optional):
   - create an `ImageBox` from the last observation;
   - compute the normalised box;
   - compute the direction and extent if the calibration matches;
   - set depth, size and orientation to unknown;
   - copy the motion;
   - set freshness and provenance (a verbatim copy of the last observation plus its SHA-256);
   - add uncertainty notes.
4. Derive relations.
5. Record identity changes and expired ids.
6. Return a frozen `WorldSnapshot`.

**Determinism:**
- Objects and relations are sorted.
- All times are passed in, with no wall-clock reads.
- `digest` is the SHA-256 of canonical JSON of the content. It includes the config digest and excludes the builder's `sequence` counter.
- Identical inputs give identical snapshots (tested).

**Non-modification:** the builder only reads `TrackMemory`. `describe()` and every record's history are unchanged after a build (tested).

## 8. Temporal handling and staleness policy

**Configurable thresholds** (`WorldConfig`):

| Setting | Default | Meaning |
|---|---|---|
| `max_frame_age_s` | 0.25 | Frame older than this at build time → snapshot `stale` |
| `validity_window_s` | 0.25 | `valid_until = frame_time + window` |
| `clock_tolerance_s` | 0.005 | Allowed lag of builder time behind frame time |

**Object freshness:**
- `current` only if the object was observed in this frame **and** the snapshot is current.
- LOST objects and objects in a stale snapshot are `stale`. Their position is labelled the last observation, with its frame.
- EXPIRED objects are not emitted as objects, only listed in `expired_ids`.

**Consumer rule:**
- Use `snapshot.current_objects(now)`. It returns nothing unless `snapshot.validity_at(now) == "current"`.
- `validity_at` returns `stale` after `valid_until`, and `invalid` if the consumer's clock is behind the producer's.
- A future haptic encoder therefore cannot render an old snapshot as current by accident, even if it holds on to it.

**Time base:** `now` must be on the same clock as the frame timestamps given to `TrackMemory`: `time.monotonic()` for `CameraSource`, the replay clock for `VideoSource` and `ImageSource`.

## 9. Failure behaviour

| Condition | Result |
|---|---|
| Camera disconnected | `unavailable`, no objects |
| Camera state unknown | `stale` |
| Missing or non-finite builder time | `invalid` (time recorded as 0.0 with a reason) |
| No update / missing or non-finite update timestamp | `invalid` |
| `TrackMemory` rejected the frame (time backwards, frame index not increasing, bad size) | `invalid`, with the memory's reason |
| Duplicate or out-of-order update | `invalid`; the previous snapshot is **not** re-served |
| Builder time earlier than frame time (clock inconsistency) | `invalid` |
| Memory and update describe different frames | `invalid` |
| Calibration missing | Snapshot can be current; directions `no_calibration` |
| Calibration resolution mismatch | Directions withheld (`calibration_mismatch`), with a reason |
| Invalid calibration object or values | `CalibrationError` at construction |
| Malformed detections (missing confidence, out-of-range confidence, bad or non-finite box, outside frame, wrong types, unknown fields, non-objects, `None` output) | Rejected before `TrackMemory`, each with an index and reason, in `rejected_inputs` |
| Exact duplicate detections in one frame | First kept, repeats reported |
| No tracker id | Fallback record; `tracking_id = null`; noted |
| Tracker id change | `identity_changes` (renamed / adopted / possible swap) |

**When the world model is unavailable:**
- Consumers receive a snapshot whose `health.validity` is `unavailable` or `invalid` and which holds no objects.
- If no snapshot arrives at all, any held snapshot becomes `stale` at `valid_until` through `validity_at`.
- There is no path by which old content is presented as current.

## 10. Testing

**Command:**

```bash
python3 -m unittest tests.test_world_coords tests.test_world_schema tests.test_world_relations tests.test_world_temporal tests.test_world_integrity tests.test_world_isolation
```

All inputs are synthetic: generated boxes and fixed calibrations. No camera, model, dataset, image or hardware is used.

| Requirement | Tests |
|---|---|
| A. Schema validation | `test_world_schema`: estimates (unknown vs known, intervals, methods), units, freshness timestamps, health, 18 serialised-snapshot corruptions |
| B. Coordinates | `test_world_coords`: image → normalised, outside-frame refusal, clipping flags, frame mixing; centre and edges; sign conventions; closed-form pinhole; 4 resolution/FOV pairs; resolution mismatch and explicit scaling; invalid calibrations; round trip; uncertainty unknown vs bounded; interval coverage over 72 parameter combinations; growth with uncertainty; distortion |
| C. Relations | `test_world_relations`: left/right, above/below, diagonal, overlap with IoU, containment, adjacency, mixed-frame refusal, between, depth relations unassessed, single object, lost objects excluded, large-scene skip, order-independence |
| D. Temporal | `test_world_temporal`: fresh, stale, late consumer, configurable thresholds, out-of-order, duplicate update, memory/update mismatch, missing timestamp, duplicate detections, lifecycle, age growth, identity change |
| E. Integrity | `test_world_integrity`: determinism, provenance, non-modification, immutability, sequence vs digest, 15 objects, empty scene, unknown depth, input rejection |
| F. Failure injection | Camera loss, unknown camera, calibration failures, malformed output, missing identity, clock inconsistency, invalid size and config |
| G. Compatibility | Events and speech produced through the adapter are identical to the existing `tests/helpers.Sim` path over a 35-frame scene; azimuth signs agree with the left/centre/right thirds |
| Isolation | `test_world_isolation`: only allowed added files since 6e68f36; no existing module imports `second_sight_world`; no camera, model, numpy or network imports in the package |

**Results (this container, 2026-11-24):**
- New tests: **70, OK**. Repeated 3 times: OK each time.
- Full suite: **294 tests** (224 existing + 70 new); `FAILED (errors=34, skipped=1, expected failures=4)`.
- The 34 errors are **identical** (`diff` of the sorted error lists) to the baseline taken on the clean worktree before any change. All are `ModuleNotFoundError`: 20 for `ultralytics`, 10 for `cv2`, 4 for `scipy`.
- `test_second_sight_v03.py` cannot be imported in this container (`cv2` is missing) before or after. **The cv2- and ultralytics-dependent tests were not exercised here.**

## 11. Integration interfaces

```python
from second_sight_world import (CameraCalibration, CalibrationUncertainty, WorldConfig, WorldModelBuilder,
                                SpatialPerception, validate_detections)

builder = WorldModelBuilder(calibration=cal, config=WorldConfig(centre_bound_px=2.0), session_id="s1")

# (a) adapter: validate -> TrackMemory -> EventDetector -> snapshot
perception = SpatialPerception(builder)
snapshot, events = perception.step(raw_detections, frame_time=t, frame_index=i, width=w, height=h)

# (b) with an existing TrackMemory that has just been updated
snapshot = builder.build(memory, update_result, now=t, frame_size=(w, h), camera="ok")

# consumers
for obj in snapshot.current_objects(now):   # empty unless current at `now`
    obj.direction, obj.box_normalised, obj.angular_extent, obj.freshness, obj.provenance
```

**Live-runtime integration point (not done; needs approval):**
- `second_sight_v03.Pipeline.process` calls `self.memory.update(...)` and discards the `UpdateResult` after events are produced.
- A future change would pass that result and the frame size to `WorldModelBuilder.build`, or use `SpatialPerception` in place of the memory and detector pair.
- That edits the production runtime, so it is outside SS-SPATIAL-001.

## 12. Performance

**Command:**

```bash
python3 benchmarks/bench_world.py
```

Add `--json` for machine-readable output. The scene is synthetic: objects in an 8-column grid of 40 px boxes with slight motion, 300 frames at 30 fps, and the first 10 frames excluded as warm-up.

**Machine:** this cloud container (Linux x86_64, 4 vCPU, Python 3.13.18), **not** the Apple M2 used by V0.3. Two runs were taken; the table is the first run, and the second run was within the same order of magnitude.

| Objects | Build median ms (unbounded / bounded angles) | Build p95 ms | Relations median ms | Relations in snapshot | Peak Python alloc |
|---|---|---|---|---|---|
| 1 | 0.50 / 0.87 | 0.56 / 1.41 | 0.02 | 0 | 72–87 KB |
| 8 | 3.32 / 6.31 | 5.57 / 6.95 | 1.2 | 112 | 0.2 MB |
| 16 | 8.30 / 12.89 | 11.03 / 16.39 | 3.6–4.0 | 352 | 0.4–0.45 MB |
| 32 | 29.98 / 46.61 | 43.41 / 59.53 | 20–23 | 1,664 | 1.3–1.4 MB |
| 64 | 142.1 / 169.7 | 165.7 / 203.7 | ~123 | 7,168 | 5.3 MB |

Coordinate conversion: `pixel_to_angle` takes **2.4 µs** unbounded and **31.9 µs** bounded (64 parameter combinations).

**Interpretation:**
- Typical V0.3 scenes (a handful of tracks) cost single-digit milliseconds.
- Dense scenes are **too slow** for the ≤ 2 ms build budget proposed in the roadmap. Relation output grows quadratically: every pair yields left/right and above/below relations, and the grid scene maximises that.
- The build time includes the relations, which are 40–85% of it at 32 or more objects. Bounded angles add about 30 µs per object.
- These are **not** real-time guarantees and not end-to-end latencies.

## 13. Known limitations

1. **No depth, size, 3-D position, orientation or world motion.** The fields exist and are explicitly unknown.
2. **No real camera calibration** yet. Only synthetic fixtures exist, and the V0.3 camera (AVFoundation index 1, with 1920×1080 frames letterboxed for inference) needs a measured calibration of the frame actually used.
3. **Relations are image-frame only.** "left_of" is about the picture, not the room, and camera roll is not compensated (there is no IMU).
4. **Relation density cost** at 32 or more objects (§12). Possible remedies, which need approval as design changes:
   - emit only one direction per inverse pair;
   - restrict relations to the top-K salient objects;
   - compute relations lazily.
5. **Detection confidence is uncalibrated**, as measured in earlier research (S1: correct and incorrect announcements had similar scores).
6. **Direction-uncertainty intervals cover calibration and localisation bounds only.** Detector box error is represented solely by the caller's `centre_bound_px`. No value for it has been measured.
7. **Not integrated with the live runtime** (§11). Compatibility is shown through `SpatialPerception` against the existing core, not through `second_sight_v03.Pipeline`, whose tests need `cv2`.
8. **No segmentation:** `segmentation_ref` is always `null`.
9. **Timestamp quality** is only as good as the frame source's (`timestamp_source` in V0.3).

## 14. Future haptic compatibility (design notes only; nothing implemented)

A future encoder can consume `snapshot.current_objects(now)` and use the following, without any knowledge of YOLO, ByteTrack or the camera:

| Need | Field |
|---|---|
| Position | `direction` (angles) or `box_normalised` |
| Boundaries | `angular_extent` / `box_normalised` |
| Identity | `object_id`, `category` |
| Relative location | `relations` |
| Movement | `motion_image`, with its certainty |
| Freshness | `freshness` + `validity_at` |
| Uncertainty and confidence | `direction` intervals, `detection_confidence`, `uncertainty_notes` |

The staleness rule in §8 is the contract that keeps stale data off a tactile display.

---

*No haptic, simulation, hardware, firmware, depth, audio, runtime, learning-engine or protected-data work was done in this milestone.*
