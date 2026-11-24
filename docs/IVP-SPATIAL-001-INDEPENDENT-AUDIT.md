# IVP-SPATIAL-001: Audit of SS-SPATIAL-001 (environmental spatial world model)

| | |
|---|---|
| Subject | Branch `ss-spatial-001`, commit `395e3c0ffc415727784d13d279e9bfcc9f901d73` (parent `6e68f36ab955…`, `main`) |
| Method | Read-only. Detached audit worktree `/home/user/ivp-spatial-audit` at 395e3c0. Probe scripts outside the repository. Expected values derived independently (pinhole geometry, an independent Newton undistortion solver, random parameter sampling, an independent SHA-256). |
| Date | 2026-11-24 |
| **Independence caveat** | **This audit was performed by the same agent that wrote SS-SPATIAL-001.** It was adversarial and used independently derived references, but it is **not** independent verification in the IVP sense. A second party should repeat at least §3, §4, §7 and §10. |

**Probe scripts and raw outputs** (temporary scratchpad, not in the repository), all under `/tmp/claude-0/-home-user-Second-Sight/75beafad-a163-58bf-8cec-c471e710afec/scratchpad/ivp-spatial/`:
- maths: `audit_math.py` → `math_results.json`;
- distortion: `audit_distortion.py`;
- behaviour: `audit_behaviour.py` → `behaviour_results.json`;
- performance: `audit_perf.py` → `perf_results.txt`, and `audit_tracemalloc.py`;
- git and test records: `git_state_before.txt`, `inventory.txt`, `file_hashes.txt`, `tests.txt`.

**Classification labels**
- **VERIFIED**: independently reproduced.
- **PARTIALLY VERIFIED**: correct within a narrower scope than claimed.
- **NOT VERIFIED**: cannot be established here.
- **FAILED**: the evidence contradicts the claim, or a defect was demonstrated.

**Severity:** Critical / High / Medium / Low.

---

## 1. Source and Git integrity

| ID | Check | Evidence | Result | Status |
|---|---|---|---|---|
| G1 | Implementation commit | `git rev-parse ss-spatial-001` | 395e3c0ffc41… | VERIFIED |
| G2 | Base is `main` | Parent of 395e3c0 = 6e68f36ab955…; `origin/main` = 6e68f36 | Matches | VERIFIED |
| G3 | Only authorised files | `git diff --name-status 6e68f36 395e3c0` | 18 files, all `A`: `second_sight_world/` (9), `tests/test_world_*.py` (6), `tests/world_support.py`, `benchmarks/bench_world.py`, `docs/SS-SPATIAL-001-IMPLEMENTATION.md` | VERIFIED |
| G4 | No core modules modified | Diff restricted to `second_sight_core`, `second_sight.py`, `second_sight_v03.py`, `second_sight_lab`, `second_sight_diag`, `tools`, `tests/helpers.py` | 0 entries | VERIFIED |
| G5 | Implementation checkout unchanged | `git -C /home/user/ss-spatial-001 status --porcelain --untracked-files=all` before and after | 0 entries; HEAD 395e3c0; 18 file SHA-256 values unchanged (`sha256sum -c`) | VERIFIED |
| G6 | Original checkout and SS-LEARNING-001 unchanged | HEAD b1a107e; only `?? docs/IVP-001-PHASE-1-REPORT.md` | Unchanged | VERIFIED |
| G7 | Protected and research branches unchanged | `git ls-remote --heads origin` diffed against the pre-audit record | Identical; `ss-spatial-001` is not on the remote | VERIFIED |
| G8 | IVP-001 report byte-identical | SHA-256 `e3cfe4b4…fac61c` before and after, and equal to the hash recorded before SS-SPATIAL-001 began | Identical | VERIFIED |
| G9 | Branch changed since the implementation report? | HEAD equals the reported commit; no further commits | No change | VERIFIED |

## 2. Coordinate mathematics

**Independent reference** (derived here). Pixel (x, y), image y down; ray d = ((x−cx)/fx, −(y−cy)/fy, 1). Then:
- azimuth = atan(dx);
- elevation has two standard conventions:
  - (T) separable: atan(dy);
  - (S) spherical, azimuth then elevation: atan2(dy, √(dx²+1)).

| ID | Finding | Source | Independent test | Expected | Actual | Severity | Status |
|---|---|---|---|---|---|---|---|
| M1 | Azimuth | `calibration.py` `CameraCalibration.pixel_to_angle`, `_angles` | 6 resolution/FOV pairs × 8 points (centre, 4 corners, edge midpoints, interior), including 4000×10 and 10×4000 | atan((x−cx)/fx) | Max abs error **0.0°** | — | VERIFIED |
| M2 | Elevation **convention** is spherical (S), **not documented** | `_angles`; doc §4 says only "elevation + = up" | Same grid | — | Matches (S) to 3.6e-15°. Differs from (T) by up to **18.4°** (10×4000, 170° vFOV). At 640×480, 60°/45°: top-left corner elevation **19.73°** vs vFOV/2 = **22.5°**. `vfov_deg` and `box_extent` are tangent-like, measured through the centre column. | **Medium**: a haptic mapper that assumes elevation spans ±vFOV/2 linearly will place corner objects low (about 12% of the half-range here, far more at wide FOV). | PARTIALLY VERIFIED |
| M3 | Sign conventions | `_ray` | Right/up quadrants | az > 0 right, el > 0 up | As expected | — | VERIFIED |
| M4 | FOV round trip | `from_fov`, `hfov_deg`, `vfov_deg` | 6 cases | Input FOVs | Exact (≤ 1e-9°). With `vfov` omitted, square pixels are assumed and **recorded in `notes`** | — | VERIFIED |
| M5 | Pixel-centre convention | `coords.py` docstring (origin = corner of pixel (0,0)); `from_fov` cx = W/2 | Import an OpenCV-style cx = 319.5 | OpenCV places pixel centres at integers, so its cx needs +0.5 | Unconverted import gives a **0.052°** azimuth offset at centre. No conversion helper; the convention difference is not documented. | Low | PARTIALLY VERIFIED |
| M6 | Resolution change | `check_matches`, `scaled_to` | Mismatch; uniform resize; aspect change; letterbox 640×384 | Refuse mismatch and aspect changes | All correct | — | VERIFIED |
| M7 | **Aspect-preserving crop accepted as a resize** | `scaled_to` | 1920×1080 at 78° → `scaled_to(960, 540)` | A centre crop has a ~44.1° hFOV | Accepted; assumed hFOV **78.0°** | **Medium**: a digital-zoom or crop stream would get angles wrong by nearly 2×. Undetectable from sizes alone; documented only as "uniform resize". | PARTIALLY VERIFIED |
| M8 | **Undistortion outside the model's invertible domain** | `_undistort` (20 fixed-point iterations, no convergence or domain check) | Independent Newton solver on the forward Brown–Conrady model | Refuse, or flag pixels whose distorted radius exceeds the model's maximum | k1 = −0.2: exact where invertible; at r_d = 1.0 (outside the domain) it returns **63.5° silently**. k1 = −0.3 at the right edge (r_d = 0.8): returns **−10.96°** where the nearest root is about **−65°**. At the corners it returns **+1.49° for a left-side pixel**, i.e. **the wrong side of the wearer**. Inside the domain the error is ≤ 0.104° (near the boundary) and 0.000° elsewhere. | **Critical** for any calibration that uses distortion. **None does yet**: all fixtures, and `from_fov`, use no distortion model. | FAILED |
| M9 | Unhandled exception type | `_undistort` | k = (−2, 1, 0, 0, 0), `pixel_to_angle(0, 0)` | `CalibrationError` or `ValidationError` | **`ZeroDivisionError`**. Inside the builder, the same parameters instead exclude the object (§6, T10) | High | FAILED |
| M10 | Distortion coefficient validation | `CameraCalibration.__post_init__` | k1 = 9.9 | Reject models that are not invertible over the image | Accepted (only \|k\| ≤ 10 is checked) | High (root cause of M8) | FAILED |
| M11 | Frames never silently interchanged | `coords.py` (every type carries `frame`); `relations._same_frame`; `require_frame` | Mixed frame sizes; wrong frame tag | `CoordinateFrameError` | Raised | — | VERIFIED |
| M12 | `camera_3d` / `world` never produced | Grep for producers; `position_3d` is always `None`; the validator rejects a 3-D position without depth | — | Never emitted | Never emitted | — | VERIFIED |

## 3. Uncertainty and error bounds

| ID | Finding | Independent test | Expected | Actual | Severity | Status |
|---|---|---|---|---|---|---|
| U1 | Pinhole bounds contain every admissible combination | 400 random cameras (hFOV 5–170°, four resolutions, focal bounds up to 20% of f, principal-point bounds 0–20 px, pixel bounds 0–10 px) × 200 random parameter draws inside the bounds, scored against the independent reference | 0 violations | **0 violations / 80,000** | — | VERIFIED |
| U2 | Tightness | 21×21 dense grid over fx, cx, plus pixel extremes | Interval equals the grid range | Identical to machine precision (25.7364°–27.8861°) | — | VERIFIED (not overstated) |
| U3 | fx and fy bounded independently even when `from_fov` ties them | Inspection | — | Slightly conservative for square-pixel calibrations | Low | VERIFIED (conservative) |
| U4 | Unknown stays unknown | No pixel bound, or no calibration uncertainty | `uncertainty: unknown` | Correct | — | VERIFIED |
| U5 | Zero-width interval labelled "bounded" | All bounds 0 | Pixel quantisation (≥ 0.5 px) is real | Width 0.0 reported as `bounded` | Low | PARTIALLY VERIFIED |
| U6 | **`AngularExtent` has no uncertainty field at all** | `box_extent().as_dict()` | Unknown or bounded | No field: implicitly exact | Medium | FAILED (labelling) |
| U7 | Distortion-coefficient uncertainty not modelled | Doc and code | Documented | Documented ("approximate") | — | VERIFIED (as documented) |
| U8 | Detector box error | `WorldConfig.centre_bound_px` defaults to `None` | Unknown unless supplied | Correct. **No measured value exists anywhere.** | — | NOT VERIFIED (no evidence base) |
| U9 | Bounds under distortion inside the domain | k1 ∈ {−0.5, −0.3, 0.3, 0.6} on a 17×13 grid | Nominal value lies inside its interval | 884/884 constructed without self-inconsistency (outside-domain pixels give wrong values, M8) | — | PARTIALLY VERIFIED |

## 4. Camera calibration

| ID | Finding | Status |
|---|---|---|
| C1 | Validation: negative or tiny focal length, principal point on or outside the edge, NaN, boolean version, infinite distortion, non-positive FOV, FOV ≥ 179°, wrong source, missing provenance are all refused (`calibration_validation` probes) | VERIFIED |
| C2 | Accepted but questionable: fx = 1e12 (valid narrow FOV); fy/fx = 1000 (no plausibility bound on pixel aspect); k1 = 9.9 (M10) | PARTIALLY VERIFIED |
| C3 | Versioning and provenance: `calibration_id`, `version`, `source`, `provenance`, `digest`, `ref`; the round trip is exact | VERIFIED |
| C4 | **Calibration can change between frames without being flagged.** `builder.calibration` is a plain attribute. Swapping it mid-session changes angles with no health reason (`noted_as_change: false`). Setting it to a non-calibration object raises `AttributeError` at the next build: there is no guard after construction. | FAILED (Medium) |
| C5 | Crop detection impossible from sizes (M7) | PARTIALLY VERIFIED |
| C6 | **No real-camera calibration exists.** Every calibration in tests is `source="synthetic"`. Nothing here validates against a physical camera. | NOT VERIFIED |

**What calibrating the real Second Sight camera requires** (not done; needs authorisation):
1. A ChArUco or checkerboard capture **at the resolution passed to the world model**, which is the original frame (Ultralytics returns boxes in original coordinates, not the 640-px letterboxed inference size).
2. Identification of the physical device. V0.3 uses AVFoundation index 1, and SS-004 E1 notes that "camera indices are not permanent".
3. Conversion of OpenCV's pixel-centre principal point to the module's corner convention (M5).
4. A distortion model only together with a domain check (M8).
5. Uncertainty from reprojection residuals plus a bootstrap over views, expressed as worst-case bounds as the API defines them.
6. Validation against targets at surveyed angles (roadmap item V-P2).
7. Recalibration whenever resolution, crop or zoom changes.

## 5. Spatial relationships

| ID | Case | Result | Assessment | Status |
|---|---|---|---|---|
| R1 | Touching edges (gap 0) | `left_of` + `adjacent_to` | Defensible (non-overlapping); undocumented | VERIFIED |
| R2 | Overlap of 1e-9 px | `overlapping` only | Correct | VERIFIED |
| R3 | **1-px jitter flips** `overlapping` ↔ `left_of`+`adjacent_to` | No hysteresis or tolerance | Medium for a haptic consumer (flicker); fine for a snapshot model | PARTIALLY VERIFIED |
| R4 | Identical boxes | `overlapping` + `contained_in` **both ways** | Mathematically consistent; semantically odd; undocumented | PARTIALLY VERIFIED |
| R5 | Nested | `contained_in` + `overlapping` | Correct | VERIFIED |
| R6 | Corner touch / near-diagonal | `left_of` + `above`, no adjacency | Correct by the stated rule | VERIFIED |
| R7 | Zero-area, negative-coordinate or degenerate boxes | Refused at `ImageBox` | Correct | VERIFIED |
| R8 | Different image sizes | `CoordinateFrameError` | Correct | VERIFIED |
| R9 | `between` | Horizontal only, with vertical overlap required; skipped (and reported) above 12 objects | Correct as implemented; "between" never means vertical | VERIFIED |
| R10 | Image-relative labelling | Every relation has `frame: "image"`; `Relation` refuses other frames; `in_front_of`, `behind`, `inside`, `near` and `far` are never emitted, and are listed in `unassessed_relations` with "requires depth" | Correct. The **names** (`left_of`, `above`) are the same words a physical relation would use; consumers must read `frame` | VERIFIED (with naming risk noted) |
| R11 | Lost or stale objects excluded from relations | Verified | Correct | VERIFIED |
| R12 | Camera roll | Not compensated (no IMU) | Documented limitation | VERIFIED (as limitation) |

The model **does not imply physical distance or depth anywhere**: depth and size are `unknown` with reasons; `position_3d` is `null`; the validator rejects a fabricated depth. Only the relation names carry an implicit physical connotation.

## 6. Temporal integrity and staleness

| ID | Test | Expected | Actual | Severity | Status |
|---|---|---|---|---|---|
| T1 | `validity_at` at `valid_until` / −1e-9 / +1e-9 | current / current / stale | current / current / stale (inclusive bound) | — | VERIFIED |
| T2 | Frame age exactly 0.25 s / +1e-9 | current / stale | current / stale | — | VERIFIED |
| T3 | **Stale objects through other access paths** | After expiry, every read path should refuse or mark stale | `current_objects(late)` = 0 ✔. But `snapshot.objects` still holds the object; `objects[0].is_current` is **True**; `object(id).freshness.status` is **"current"**; `as_dict()` reports **"current"**. `builder.latest` returns the old snapshot. | **High**: only one accessor is fail-closed. The per-object status is frozen at build time, and a consumer that iterates `.objects` gets stale data labelled current. | FAILED |
| T4 | **Tentative (unconfirmed) tracks in `current_objects`** | A single-frame detection should not be presented as current scene content | `[("tentative", True)]` | **High** for haptics: one-frame noise would be rendered. `include_tentative` defaults to True. | FAILED |
| T5 | Out-of-order / backwards time | `invalid`, no objects | `invalid` with the TrackMemory reason, 0 objects | — | VERIFIED |
| T6 | Recovery after an invalid snapshot | The next good frame is current | current, 1 object | — | VERIFIED |
| T7 | Duplicate timestamps with a new frame index | Accepted (documented core behaviour) | Accepted | Low (velocity over dt = 0 is the core's concern) | VERIFIED |
| T8 | Missing or non-finite timestamps; `now = inf` | `invalid` | `invalid`; time recorded as 0.0 with a reason | — | VERIFIED |
| T9 | Camera disconnect → reconnect | `unavailable`, then current | As expected; the track survives in memory | — | VERIFIED |
| T10 | **Object silently absent from a "current" snapshot** | An object that cannot be converted should degrade the snapshot | Under extreme distortion (M8/M9 parameters), or when the frame size shrinks with an old track, the object is excluded. The snapshot stays **`current`**; the exclusion appears only in `rejected_inputs` | High (fail-quiet: "nothing there" when something is) | FAILED |
| T11 | Identity change | `object_id` continuity, or an explicit link | `fb:1` becomes `bt:7`. The **object_id changes**; it is linked through `identity_changes` and `aliases` | Medium (an encoder must handle the rename) | PARTIALLY VERIFIED |
| T12 | Invalid snapshots are fail-closed | No objects, no relations, `valid_until` = None | As expected in every invalid or unavailable case tested | — | VERIFIED |

**Answer to the staleness question:** an old representation **can** be presented as current, through `snapshot.objects`, `snapshot.object()`, `SpatialObject.is_current` and `as_dict()`. The documented contract (use `current_objects(now)`) is fail-closed. The data structure as a whole is not.

## 7. Provenance and determinism

| ID | Test | Result | Status |
|---|---|---|---|
| P1 | Independent SHA-256 of the verbatim observation | Equal to `observation_digest` | VERIFIED |
| P2 | Verbatim label, confidence, box and frame index; calibration ref | Equal | VERIFIED |
| P3 | Snapshot unchanged after memory advances | Digest unchanged | VERIFIED |
| P4 | Repeat determinism (two fresh pipelines, 5 frames) | Identical digests. There are no wall-clock, host or random fields; times are caller-supplied | VERIFIED |
| P5 | **`WorldSnapshot.calibration` is a mutable `dict`** | `snap.calibration["ref"] = "tampered"` succeeds and changes `digest` | FAILED (Medium) |
| P6 | `object.__setattr__` bypass on frozen dataclasses | Possible (inherent to Python). Not a defect, but the immutability claim means "conventional", not tamper-proof | PARTIALLY VERIFIED |
| P7 | Canonical JSON | Python float `repr`; `-0.0` is preserved distinctly (the implementation normalises it in angles only) | VERIFIED (stable on CPython; cross-implementation stability NOT VERIFIED) |

## 8. Builder and adapter integration

| ID | Finding | Evidence | Status |
|---|---|---|---|
| I1 | Interfaces used as documented: `RawDetection`, `TrackMemory.update` / `records` / `frame_index`, `UpdateResult`, `TrackRecord`, `Observation`, `MotionEstimate.as_dict`, `TrackState`, `CameraStatus`, `EventDetector.process` | Source inspection | VERIFIED |
| I2 | Builder never writes to `TrackMemory` | Existing test plus P3 | VERIFIED |
| I3 | **The adapter changes perception input relative to the existing pipeline.** A box 5 px beyond the frame edge: direct `TrackMemory` + `EventDetector` gives `["appeared"]`, the adapter gives `[]`. An exact duplicate detection: direct gives `["identity_uncertain", "appeared"]`, the adapter gives `["appeared"]`. Normal and integer-confidence inputs are equal. | `adapter_vs_direct_events` | FAILED (Medium): "does not change behaviour" is untrue for these inputs |
| I4 | What the 35-frame "equivalence" test proves: `SpatialPerception.step` and `tests/helpers.Sim` produce identical events and speech **for one scene of valid, in-frame, non-duplicate detections of one object**. What it does **not** prove: equivalence with `second_sight_v03.Pipeline` (not executed; needs `cv2`); behaviour for out-of-frame, duplicate, malformed or multi-object input; audio, overlay or logging paths. Both sides of the test call the same `TrackMemory` / `EventDetector` code, so the test mainly shows that validation did not filter that scene. | `tests/test_world_integrity.py::CompatibilityTests` | PARTIALLY VERIFIED |
| I5 | Malformed input: NaN, inf, negative or zero dimensions, huge coordinates, confidence −0.1 / NaN / bool, non-string label, float tracker id, missing confidence, unknown fields, `None` output: each refused with a specific reason | Adversarial probes 1–8, 11 | VERIFIED |
| I6 | Duplicate tracker ids with conflicting objects: passed to `TrackMemory`, which keeps 1 record and emits an identity note (core behaviour) | Probe 12/13 | VERIFIED (core behaviour) |
| I7 | Camera-motion suspicion propagated to an uncertainty note | Probe | VERIFIED |
| I8 | Live-runtime integration: not done (by scope). `Pipeline.process` discards the `UpdateResult` | Inspection | NOT VERIFIED (out of scope) |

## 9. Performance and scalability

| ID | Finding | Status |
|---|---|---|
| X1 | **The implementation's published latencies are inflated 4–6× by its own benchmark method.** `benchmarks/bench_world.py` calls `tracemalloc.start()` *before* the timing loop, so every timed build runs under allocation tracing. Same scene, same machine: 8 objects 0.76 → 3.17 ms (×4.2); 32 objects 6.20 → 32.03 ms (×5.2); 64 objects 22.4 → 138.3 ms (×6.2) (`audit_tracemalloc.py`). The table in `docs/SS-SPATIAL-001-IMPLEMENTATION.md` §12 is therefore wrong. | FAILED (Medium: documentation and benchmark defect, not a runtime defect) |
| X2 | Corrected costs, measured without tracing in this container (4 vCPU x86_64, Python 3.13.18, not the M2) | VERIFIED (this machine only) |

Medians in milliseconds, 50 warm frames:

| Layout | Objects | Relations | Build (total) | Relations | Build − relations | Angles (all objects) | `as_dict` | Canonical JSON | JSON size |
|---|---|---|---|---|---|---|---|---|---|
| grid | 1 | 0 | 0.14 | 0.00 | 0.14 | 0.05 | 0.07 | 0.05 | 3 KB |
| grid | 4 | 16 | 0.48 | 0.05 | 0.43 | 0.16 | 0.24 | 0.18 | 13 KB |
| grid | 8 | 112 | 1.04 | 0.24 | 0.80 | 0.30 | 0.60 | 0.44 | 33 KB |
| grid | 16 | 348 | 2.35 | 0.79 | 1.56 | 0.61 | 1.43 | 1.09 | 78 KB |
| grid | 32 | 1,640 | 6.93 | 3.51 | 3.43 | 1.23 | 5.18 | 3.88 | 255 KB |
| grid | 64 | 7,164 | 24.8 | 17.6 | 7.2 | 2.46 | 20.2 | 15.8 | 925 KB |
| grid | 100 | 18,000 | 57.8 | 46.8 | 11.0 | 3.88 | 53.5 | 38.6 | 2.1 MB |
| row | 32 | 1,054 | 5.82 | 2.68 | 3.15 | 1.23 | 4.22 | 3.01 | 198 KB |
| row | 100 | 10,098 | 40.5 | 31.0 | 9.5 | 3.86 | 33.1 | 22.9 | 1.3 MB |

**Source of growth** (cProfile, 32 objects):
- `pair_relations` is called n(n−1) times and dominates;
- `Relation` construction and validation follows (32,800 `__init__` calls in 20 builds);
- `pixel_to_angle` with bounds costs about 40 µs per object (64 parameter combinations);
- everything except relations is linear (about 0.1 ms per object);
- relation **output** grows quadratically (18,000 relations at 100 objects), so serialisation (`as_dict`, `digest`) grows quadratically as well. `as_dict()` also recomputes the digest, so it serialises the content twice.

| ID | Strategy (not implemented) | Advantages | Disadvantages | Complexity |
|---|---|---|---|---|
| X3 | **A. On-demand relations** (query API, nothing precomputed) | Build becomes linear (about 3.4 ms at 32 objects here); snapshot and serialisation shrink to O(n); consumers pay only for what they ask | Relations leave the digest and snapshot content (provenance by reproducibility instead); every consumer needs the query API; repeated queries need caching | Low–medium |
| X4 | **B. Selective relations** (top-K salient objects, or pairs involving a target) | Bounded cost (K = 8 gives 56 pairs ≈ 0.25 ms); matches the haptic encoder's top-K selection | Needs a salience definition, which belongs to the haptic programme, not the world model; risks dropping a relation someone needs | Medium |
| X5 | **C. Spatial index** (sorted intervals / sweep line for the x and y axes) | Fewer comparisons for overlap and adjacency | **Does not fix the dominant cost**: left_of and above are true for most pairs by definition, so their output is inherently O(n²) | High for little gain |

**Recommendation:** combine A and B.
- Keep overlap, containment and adjacency (sparse) precomputed.
- Make the dense ordinal relations (`left_of`, `right_of`, `above`, `below`, `between`) query-time functions.
- Optionally precompute for a consumer-supplied object subset.
- Emit one direction per inverse pair.
- Fix `as_dict` so it does not serialise twice.
- Repeat the benchmark without `tracemalloc` on the target hardware (M2).

## 10. Test suite verification

| Suite | Command | Result | Notes |
|---|---|---|---|
| SS-SPATIAL-001 tests | `python3 -m unittest tests.test_world_{coords,schema,relations,temporal,integrity,isolation}` | **70 OK** | Synthetic fixtures only |
| Existing core tests | `tests.test_lifecycle`, `tests.test_motion`, `tests.test_identity_and_time` | **51 OK** | `tests.test_diagnostics` **not executed**: `cv2` missing |
| Full discoverable suite | `python3 -m unittest discover -s tests -t .` | 294 run; `FAILED (errors=34, skipped=1, expected failures=4)` | The 34 errors are **byte-identical** (sorted list diff) to the baseline recorded before SS-SPATIAL-001: 20 × `ultralytics`, 10 × `cv2`, 4 × `scipy`. **No new failures.** |
| `test_second_sight_v03.py` | `python3 -m unittest test_second_sight_v03` | **Not executed** (`cv2` missing) | Pre-existing |
| Compilation | `py_compile` on all 18 added Python files | OK | |
| Isolation | `tests.test_world_isolation` (3 tests) | OK | |

**The complete project has not passed.** About a tenth of the suite (34 test modules and cases) could not run in this container, including every test touching the V0.3 runtime, the camera stack and Ultralytics.

**Test-quality observations:**
- Most coordinate tests compare against closed-form values, which is good.
- `test_distortion_model_undistorts` checks only a direction (sign) inside the valid domain, which is why M8 was not caught.
- No test covers stale access through `.objects` (T3), tentative objects in `current_objects` (T4), or adapter parity for edge inputs (I3).

## 11. Haptic compatibility

| Need | Provided | Gap |
|---|---|---|
| Position | `direction` (angles), `box_normalised` | Elevation convention undocumented (M2); distortion defect (M8) |
| Boundaries | `angular_extent`, `box_normalised` | No uncertainty on the extent (U6); box only, no masks |
| Relative image position | `relations` (image frame) | Flicker without hysteresis (R3); O(n²) volume (X2) |
| Identity | `object_id`, `category`, `tracking_id` | `object_id` changes on adoption (T11); confidence uncalibrated |
| Movement | `motion_image` (fractions of frame per second, with certainty) | No angular velocity (deg/s), so the encoder would have to re-derive geometry |
| Freshness | `current_objects(now)`, `validity_at(now)` | Other accessors are not fail-closed (T3); tentative objects count as current (T4) |
| Confidence and uncertainty | Raw score, intervals, notes | Notes are free text, not machine-readable flags |
| Interface stability | Schema string `ss.world/0.1`; `validate_snapshot_dict` | **No typed deserialiser**, so a consumer in another process can only validate dicts; no versioning or compatibility policy |

**Recommendations for interface stability:**
1. Freeze a **consumer view** (for example `snapshot.view(now)`) that is the only haptic-facing accessor. It should be time-aware and exclude tentative objects by default.
2. Replace free-text notes with enumerated flags.
3. Add a stable identity that survives fallback-to-tracker adoption.
4. Publish the elevation convention, and offer both spherical and separable coordinates (or the normalised box only) to the encoder.
5. Add `from_dict` with versioned compatibility rules.

## 12. Verdicts

| # | Area | Verdict |
|---|---|---|
| 1 | Overall engineering | **Sound core with specific defects.** Structure, validation, explicit unknowns, frames, provenance and determinism are good. Several fail-open or fail-quiet paths exist. |
| 2 | Mathematical correctness | **Pinhole: VERIFIED** (azimuth exact; elevation exact for the spherical convention, but the convention is undocumented). **Distortion: FAILED** outside the invertible domain, including wrong-side directions. |
| 3 | Calibration | **PARTIALLY VERIFIED.** Validation, versioning and provenance are good. No physical calibration exists. Crops go undetected. Coefficient plausibility is not checked. Calibration changes between frames are unflagged and unguarded. |
| 4 | Uncertainty | **VERIFIED for pinhole bounds** (0/80,000 violations, tight). **FAILED for labelling** of angular extents (no uncertainty field). Detector error has no evidence base. |
| 5 | Spatial relationships | **VERIFIED** as image-frame geometry and labelling; physical relations correctly withheld. Partial on jitter stability and identical-box semantics. |
| 6 | Temporal integrity | **FAILED** on fail-closed access (T3), tentative-as-current (T4) and silent exclusion inside a current snapshot (T10). **VERIFIED** for ordering, clocks, boundaries and invalid snapshots. |
| 7 | Provenance | **VERIFIED**, except the mutable calibration dict (P5). |
| 8 | Performance | **PARTIALLY VERIFIED.** True costs are about 5× better than published (X1). Still quadratic and above the 2 ms target at 32 objects (6–7 ms here). |
| 9 | Integration | **PARTIALLY VERIFIED.** Uses the existing interfaces correctly. The adapter is not input-equivalent for edge cases (I3). No live-runtime evidence. |
| 10 | Haptic compatibility | **PARTIALLY VERIFIED.** The information is mostly present; the access contract and stability need the changes in §11 before an encoder depends on them. |

## 13. Critical and high-severity defects

| ID | Severity | Defect | Location |
|---|---|---|---|
| M8 | Critical (latent: no distortion calibration is in use) | Undistortion returns confident, sometimes wrong-side angles outside the model's invertible domain | `calibration.py` `_undistort`, `pixel_to_angle`, `box_extent` |
| T3 | High | Stale objects readable as `"current"` through `.objects`, `.object()`, `is_current` and `as_dict()` | `schema.py` `SpatialObject.is_current`, `Freshness.status`, `WorldSnapshot` |
| T4 | High | Tentative (unconfirmed) tracks returned by `current_objects` | `builder.py` `WorldConfig.include_tentative`, `_object` status |
| T10 | High | Objects excluded from a snapshot that remains `current` (fail-quiet) | `builder.py` `build` (except `ValidationError` → `rejected_inputs`) |
| M9 / M10 | High | `ZeroDivisionError` escapes; implausible coefficients accepted | `calibration.py` |

Medium:
- M2: elevation convention undocumented.
- M7: crop accepted as resize.
- U6: extent has no uncertainty field.
- C4: calibration change unflagged and unguarded.
- I3: the adapter alters input.
- P5: mutable calibration dict.
- T11: id changes on adoption.
- X1: benchmark inflated; the implementation document's performance table is wrong.
- R3: relation flicker.

Low: M5, U5, R4.

## 14. Recommended remediation (for a later, authorised implementation phase)

1. **M8–M10:**
   - Compute the model's maximum distorted radius and refuse, or mark `outside_calibrated_domain`, any pixel beyond it.
   - Replace the fixed-point loop with a convergent solver and a residual check.
   - Map arithmetic failures to `CalibrationError`.
   - Validate at construction that the distortion is monotonic over the image diagonal.
2. **T3:**
   - Remove or rename the build-time `status` (to `status_at_build`).
   - Make `is_current` a function of `now`.
   - Expose a single time-aware consumer view.
   - Consider withholding `objects` on stale snapshots.
3. **T4:** default `include_tentative=False` for current views, or add `confirmed` and exclude unconfirmed tracks from `current_objects`.
4. **T10:** any object exclusion in an accepted frame should set `health` to `degraded` or `stale` with the reason, not leave the snapshot `current`.
5. **M2:** document the spherical convention; add separable (tangent) angles or a normalised-image projection for grid mapping.
6. **U6:** give `AngularExtent` an explicit uncertainty status.
7. **C4:** make the calibration immutable per builder, or record calibration changes in `health` and `identity_changes`; type-check on every build.
8. **I3:** make the adapter report-only for inputs `TrackMemory` accepts (or document the divergence), and add a parity test for edge inputs.
9. **P5:** store the calibration summary as an immutable structure.
10. **T11:** add a stable `entity_id` that persists across fallback-to-tracker adoption.
11. **X1, X3–X5:**
    - correct the benchmark (tracemalloc in a separate pass);
    - correct the implementation document;
    - implement the A + B relation strategy (§9);
    - stop `as_dict` from serialising twice.
12. **Tests:** add tests for every FAILED item here. Distortion tests should use an independent forward-model check across the whole image.
13. **Calibration:** a measured calibration of the real camera stream (§4), under separate authorisation.

## 15. Requirements for acceptance

Before the world model is used as input to SS-HAPTIC-ENCODING-001:
- **R-1:** M8, M9 and M10 fixed, **or** distortion models disabled (refused) until fixed. Plus tests against an independent forward model.
- **R-2:** T3, T4 and T10 fixed, with a single fail-closed consumer view covered by tests.
- **R-3:** M2 documented, and the encoder-facing coordinate defined unambiguously.
- **R-4:** the benchmark corrected and re-run (no tracemalloc in timed runs) on the target hardware. Relation strategy A + B adopted, or the encoder restricted to the consumer view without relations.
- **R-5:** the adapter parity divergence fixed or explicitly accepted by the owner.
- **R-6:** a re-audit by a party other than the implementer, covering §2, §3, §6 and §9.
- **R-7 (before any real-camera use, not before simulator work):** a measured calibration of the actual camera stream.

## Decision

**B. CONDITIONALLY ACCEPTED: SPECIFIC REMEDIATION REQUIRED.**

The pinhole mathematics, the uncertainty bounds, the explicit handling of unknown depth, the frame discipline, provenance and determinism are a trustworthy foundation. Most of these were reproduced independently.

**It is not yet trustworthy as the *temporal* foundation for a tactile display.**
- Stale and unconfirmed objects can reach a consumer labelled "current".
- Objects can vanish from a snapshot that still claims to be current.
- The distortion path can report a direction on the wrong side of the wearer.

These are specific and fixable, not architectural. With R-1 to R-6 satisfied, the model is suitable as the input to a simulator-only haptic encoder. R-7 is additionally required before any real-camera use.

---

*Read-only audit. No implementation, test, configuration or protocol file was modified. Nothing was installed, committed, pushed or merged. No protected data, real camera data or model inference was used.*
