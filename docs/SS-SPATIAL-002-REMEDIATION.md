# SS-SPATIAL-002: Spatial integrity and remediation

| | |
|---|---|
| Branch | `ss-spatial-002` (local only), based on `ss-spatial-001` @ `395e3c0ffc415727784d13d279e9bfcc9f901d73` |
| Remediates | `docs/IVP-SPATIAL-001-INDEPENDENT-AUDIT.md` (carried on this branch as a byte-identical copy; SHA-256 `95be4292…14b824b76`) |
| Schema | `ss.world/0.2` (was `ss.world/0.1`); builder `ss-spatial-002/0.2` |
| Status | **Implementation evidence only.** The author of this remediation also wrote SS-SPATIAL-001 and the IVP-SPATIAL-001 audit. **Nothing here is independent verification.** A separate engineer must review and re-test before the model is accepted for SS-HAPTIC-ENCODING-001. |

---

## 1. Preservation

All values below were recorded before any change.

| Item | Value | State after remediation |
|---|---|---|
| `ss-spatial-001` | 395e3c0 | Unchanged; its worktree `/home/user/ss-spatial-001` is clean |
| IVP-SPATIAL-001 report (original, untracked in `/home/user/ivp-spatial-audit`) | SHA-256 `95be4292…14b824b76` | Untouched. A byte-identical copy is committed on this branch. |
| IVP-001 report (`/home/user/Second-Sight`, untracked) | SHA-256 `e3cfe4b4…fac61c` | Untouched |
| `main` | 6e68f36 | Unchanged |
| SS-LEARNING-001 `claude/fervent-einstein-2r9vy7` | b1a107e | Unchanged |
| Research branches (x1 7c676c5, x2a 20988f8, x4 5dac8c7, ss-perception-002 / serene-babbage b646665) | as listed | Unchanged (`git ls-remote` identical before and after) |

**History:** no rebase, amend or force; `ss-spatial-002` is one new commit on top of 395e3c0. No protected data, real camera data, model inference or training was used. Nothing was installed, pushed or merged.

## 2. Public API changes (breaking, deliberate)

| SS-SPATIAL-001 | SS-SPATIAL-002 | Why |
|---|---|---|
| `snapshot.objects`, `snapshot.object(id)`, `snapshot.current_objects(now)` | **`snapshot.view(now)`** → `SnapshotView` with `.objects` (confirmed, observed in frame), `.unconfirmed`, `.get(entity_id)`, `.relations(...)`, `.relations_of(...)`, `.diagnostics`. Raw records only via `snapshot.historical_records()`. | T3, T4: one fail-closed boundary |
| `SpatialObject.is_current`, `Freshness.status` | Removed. `Freshness.observation` ∈ {`observed_in_frame`, `last_known`}; `SpatialObject.confirmed`; `age_at_build_s` | Records never claim currency |
| `snapshot.relations` (precomputed every frame) | On demand via the view | X2–X5 |
| `rejected_inputs`, `identity_changes`, free-text `uncertainty_notes` | Structured `Diagnostic(kind, subject, detail)`; enumerated `flags`; free-text `notes` | T10, haptic interface |
| `snapshot.calibration` (dict) | Frozen `CalibrationRef` | P5 |
| `builder.calibration = …` | Read-only; `builder.set_calibration(cal, reason=…)` | C4 |
| `CameraCalibration.scaled_to(w, h)` | `transformed(StreamTransform("resize" \| "crop", …, evidence=…))` | M7 |
| `validate_detections` (filtered input) | `inspect_detections` (passes the core's input through and reports); `validate_detections` kept as a wrapper | I3 |
| `object_id` changed on adoption | `entity_id` (stable), `object_id` (TrackMemory record id) | T11 |
| Health validity | adds `degraded` | T10 |

## 3. Angle and coordinate conventions (finding M2, M5)

**Pixels (image frame)**
- Corner convention: (0, 0) is the top-left **corner** of the top-left pixel.
- The centre of pixel (i, j) is (i + ½, j + ½). A W×H image spans [0, W] × [0, H].
- +x is right, +y is **down**. Unit: px.

**Normalised:** u = x / W, v = y / H, each in [0, 1]. Origin top-left; +u right, +v down.

**Camera ray:** for a pixel (x, y), first undistort (if a distortion model is present) to (x_u, y_u) in normalised image coordinates. Then

  d = (dx, dy, 1), where dx = x_u = (x − cx)/fx and dy = −y_u = −(y − cy)/fy.

The camera axes are +x right, +y **up**, +z forward along the optical axis (right-handed). The sign flip on y converts image-down to camera-up.

**Azimuth:** az = atan2(dx, 1). Positive means right of the optical axis.

**Elevation (spherical, azimuth first):** el = atan2(dy, √(dx² + 1)). Positive means above the optical axis.

- This is the angle between the ray and the camera's horizontal x–z plane.
- The **separable (tangent)** convention would instead use el_T = atan(dy).
- The two agree only on the column x = cx. Off-centre, |el| < |el_T|, because the ray's horizontal component √(dx² + 1) is longer than 1.
- Example: in a 60° × 45° camera, the top-left corner has el = 19.73° but el_T = 22.5° = vFOV/2.
- `vfov_deg` is measured on the centre column, where the two conventions agree.

**Why the spherical convention is kept.** It is a true direction: (az, el) recovers the ray exactly, and so it composes with future IMU or world rotations. The separable pair (atan(dx), atan(dy)) is a parameterisation of the image plane, not of directions. Changing the convention would change every off-centre elevation, and that is a compatibility break.

**Grid mapping.** A future haptic encoder that maps image regions to a grid should use `box_normalised`. If it uses elevation, it must use this convention (not ±vFOV/2 linear). Every angle record now carries `"convention": ANGLE_CONVENTION`.

**Extent.** `angular_extent` measures left and right azimuth through the box's centre row, and top and bottom elevation through its centre column. Its uncertainty is stated as `unknown`.

**OpenCV.** OpenCV reports principal points in the pixel-centre convention. `CameraCalibration.from_opencv` adds 0.5 px to cx and cy. A resize in the corner convention scales cx and cy exactly (cx' = s·cx).

**Reference tests:** `ConventionTests` check against expected values derived independently from the ray equations above, across 4 camera shapes and 5 points each. They also pin the documented 19.73° vs 22.5° difference.

## 4. Remediation by finding

The format for each finding is: defect → root cause → correction → regression test → result.

### P0: stale data and validity

**T3 (High): stale objects readable as current through `.objects`, `.object()`, `is_current` and `as_dict()`.**
- **Root cause:** freshness was computed at build time and stored in the record (`status="current"`). Several accessors exposed the records directly.
- **Correction:**
  - Records no longer carry any currency claim (`Freshness.observation` is a fact about the frame).
  - `WorldSnapshot` has no `objects`, `object` or `current_objects`; the records field is private (`_records`).
  - The only current-scene accessor is `view(now)`. It evaluates `validity_at(now)` and returns empty `objects` and `unconfirmed` unless that validity is `current`.
  - `SnapshotView` is read-only.
  - `as_dict()` exposes `validity_at_build` and `valid_until`, and an `evaluation` block (validity at a given `now`, or a note that records are historical).
  - `validate_snapshot_dict` refuses any record whose freshness claims currency.
- **Tests:** `StaleAccessTests` (7 tests). They cover every audit path: view after expiry, removed accessors, serialisation, `builder.latest`, read-only view, boundaries, and invalid/unavailable snapshots. Also `SerialisationTests.test_validator_refuses_currency_claims_and_bad_validity`.
- **Result:** pass.

**T4 (High): tentative tracks returned as current.**
- **Correction:** `SpatialObject.confirmed` follows TrackMemory's rule (active or lost). `view.objects` contains only confirmed objects observed in the frame. Tentative tracks are in `view.unconfirmed`, carry the `tentative` flag, are excluded from relations unless explicitly requested, and cannot be fetched with `view.get`.
- **Tests:** `UnconfirmedTests` (3). This includes a confirmation-timing test: nothing appears in `view.objects` until the third frame, matching `min_confirmations=3`.
- **Result:** pass.

**T10 (High): an object could be dropped from a snapshot that still claimed `current`.**
- **Correction:** if any tracked object cannot be represented, the snapshot becomes **`degraded`**, the view is empty (fail-closed), and each exclusion is an `object_excluded` diagnostic naming the track and the error.
- **Tests:** `DroppedObjectTests` (2): a box with no overlap with the frame, and a frame-size shrink with an old track.
- **Result:** pass.

**T12, T5–T9 (verified in the audit):** behaviour unchanged. Covered by the ported `test_world_temporal` and `StaleAccessTests.test_invalid_and_unavailable_snapshots_fail_closed`.

### P0: lens distortion

**M8 (Critical), M9 (High), M10 (High): silent wrong (including reversed) directions outside the invertible domain; `ZeroDivisionError`; non-invertible coefficients accepted.**

- **Root cause:** a fixed 20-iteration fixed-point undistortion with no convergence, domain or Jacobian check, and only a magnitude bound (|k| ≤ 10) on the coefficients.
- **Correction** (`calibration.py`):
  1. At construction, find r_mono, the first stationary point of the radial function g(r) = r(1 + k1r² + k2r⁴ + k3r⁶), by a dense scan plus bisection. rd_max = g(r_mono) is the largest distorted radius the model can produce.
  2. Validate the image corners plus a border sample. The maximum distorted radius of a rectangle is at a corner, so if every corner is invertible, every pixel is (radial model, g strictly increasing on [0, r_mono]). Otherwise the calibration is **refused** (`DistortionDomainError`, `reason="outside_invertible_domain"`, `pixel=…`).
  3. **Invert per pixel** by solving g(r) = r_d with safeguarded Newton–bisection on [0, r_mono]. On that interval the root is unique.
  4. **Tangential terms** are limited to |p| ≤ 0.05 (larger values give `reason="tangential_unsupported"`). With tangential terms, a 2-D Newton refinement must reach residual < 1e-12 with a positive Jacobian determinant.
  5. **Verify every solution:** forward residual < 1e-9, det J > 0, and the result inside the monotonic domain. Otherwise `DistortionDomainError` is raised. There is no pinhole fallback, and every arithmetic failure is a structured `CalibrationError`.
  6. **Angular uncertainty under distortion is reported as unknown** (bounds through the non-linear inverse are not established).
- **Tests** (`DistortionTests`, 6):
  - **Exact audit cases**, all refused with structured errors: k1 = −0.2, −0.3, −0.5 and −0.9, and (−2, 1), at fx = 400.
  - **No `ZeroDivisionError`** for those cases or for (−1000) and (5, −9).
  - **Large tangential terms** refused.
  - **Accepted models invert exactly:** −0.1; −0.2 at a 60° FOV; (−0.2, 0.05); (0.3, 0.1, 0.001, 0.001); 9.9. The check reconstructs the undistorted ray from the reported angles and re-distorts it with an **independent forward model**: equal to 1e-6 px at 17 × 13 grid points, with **no sign reversal**.
  - **Uncertainty under distortion is unknown.**
  - **The builder refuses** a bad distortion.
- **Result:** pass.
- **Note:** k1 = 9.9 is accepted because it is mathematically invertible over the image. Physical plausibility must come from the calibration's provenance.

**U9:** superseded. Distortion bounds are now `unknown` rather than approximate.

### P1: calibration integrity

**P5 (Medium): mutable calibration dict.**
- **Correction:** frozen `CalibrationRef`.
- **Test:** `test_snapshot_calibration_record_is_immutable`.
- **Result:** pass.

**C4 (Medium): calibration changes unflagged, and no guard against a non-calibration object.**
- **Correction:**
  - `builder.calibration` is read-only.
  - `set_calibration(cal, reason=…)` records a `calibration_changed` diagnostic in the next snapshot (once).
  - Changing parameters under an existing `id@version` is refused (identity collision).
  - On every build, the calibration's type and digest are re-checked. Tampering behind the API gives `calibration: invalid`, and directions are withheld.
- **Tests:** 4 tests (attribute swap, explicit change, tampering through the private attribute including a dict, collision).
- **Result:** pass.

**M7 (Medium): an aspect-preserving crop accepted as a resize.**
- **Correction:**
  - `scaled_to` is removed.
  - Stream changes must be declared as `StreamTransform("resize" | "crop", …, evidence=…)`, with evidence required.
  - A crop keeps fx and fy and shifts cx and cy; a resize scales them.
  - The transform is part of the calibration `ref` and digest (`…@v1+crop:480,270,960x540`).
  - Any undeclared size change withholds directions (`calibration_mismatch`).
- **Limitation:** a crop still cannot be detected from sizes alone. It is the declaring party's responsibility, recorded with its evidence.
- **Tests:**
  - `test_crop_is_not_a_resize`: the crop edge is at atan(480/fx), computed independently, vs 39.0° for the resize; refs differ; an out-of-image crop is refused; evidence is required.
  - `test_undeclared_size_change_withholds_directions`.
- **Result:** pass.

**M5 (Low): pixel-centre convention.**
- **Correction:** `from_opencv` (+0.5 px), plus the documentation in §3.
- **Test:** `test_opencv_principal_point_convention`.
- **Result:** pass.

**C2 (questionable values accepted).**
- **Correction:** pixel aspect fy/fx outside [1/5, 5] is refused. Coefficient plausibility is replaced by the domain validation above.
- **Test:** `test_implausible_pixel_aspect_is_refused`.
- **Result:** pass.

**C6 (no physical calibration):** **not addressed.** It requires authorised capture with the real camera (see §8).

### P1: uncertainty labelling

**U6 (Medium): `AngularExtent` had no uncertainty field.**
- **Correction:** it now carries `"uncertainty": "unknown"` with a reason, plus the convention.
- **Test:** `test_extent_uncertainty_is_stated`.
- **Result:** pass.

**U5 (Low): zero-width bounds were labelled as if complete.**
- **Correction:** every angle carries `uncertainty_method`. With a pixel bound below 0.5 px, it says "excludes pixel quantisation".
- **Test:** `test_zero_width_bounds_say_they_exclude_quantisation`.
- **Result:** pass.

**U1–U4 (verified in the audit):**
- **Correction:** the bounded-angle computation was rewritten in closed form (dx = (x − cx)/fx over independent intervals, extremes at the corners). It replaces the 64-ray enumeration and gives the same intervals.
- **Test:** `test_closed_form_bounds_cover_parameter_combinations`, which checks all 64 parameter corners against an independent reference. The original coverage test in `test_world_coords` was kept.
- **Result:** pass.

### P1: adapter behaviour

**I3 (Medium): the adapter dropped boxes past the frame edge and removed exact duplicates, so events differed from the core.**
- **Root cause:** validation filtered the input before `TrackMemory`.
- **Correction:**
  - `inspect_detections` passes **every** `RawDetection` to `TrackMemory` unchanged and in order (as `second_sight_v03.Pipeline` does). It reports problems as diagnostics:
    - `input_dropped_by_core`, using the core's own `_valid_detection` (imported, not re-implemented);
    - `input_out_of_frame`, `input_duplicate`, `input_irregular`.
  - Boxes past the frame edge are clipped for geometry and flagged (`box_clipped`, `overshoot_px`). Only a box with no overlap at all is excluded, which degrades the snapshot (T10).
  - Malformed dicts and non-detection objects are refused and not passed on. The original pipeline never produces dicts, and for a non-detection object `TrackMemory` raises `AttributeError`.
- **Test:** `AdapterParityTests` (3). This is a differential comparison of **events and the full `TrackMemory.describe()` state** for 11 identical synthetic sequences through the bare core and the adapter:
  - out of frame; far out of frame; exact duplicate; conflicting tracker ids;
  - NaN and zero area; no identity; float tracker id; boolean confidence;
  - camera motion; appear/disappear; empty.
  
  It also checks the remaining documented divergence (non-detections) and that every input issue is reported.
- **Result:** pass; **identical** in all 11 cases.

**I4 (scope of the equivalence claim):** the differential test now covers edge inputs and full memory state. It still does **not** execute `second_sight_v03.Pipeline` itself, because that needs `cv2`, which is not installed.

### P2: object identity

**T11 (Medium): `object_id` changed on tracker adoption.**
- **Correction:**
  - A new `entity_id` is carried across `UpdateResult.renamed`, which is TrackMemory's unambiguous adoption.
  - The view is keyed by `entity_id`; `object_id` remains the TrackMemory record id; the `identity_adopted` flag is set.
  - No other association is made. Ambiguous adoptions, which TrackMemory refuses to merge, stay separate entities.
  - Entity map entries are removed with their records.
- **Tests:** `IdentityTests` (3): survival across adoption, ambiguous adoption not merged, no map leak after removal.
- **Result:** pass.

### P2: relationship performance

**X2–X5: O(n²) relations computed and serialised on every frame.**
- **Correction:**
  - No relations at build time. They are computed **on demand** from the view, with identical semantics, through:
    - `view.relations(kinds=…, among=…, include_unconfirmed=…)`, selective and cached per query;
    - `view.relations_of(entity_id)`, O(n).
  - Physical relation kinds are rejected with an explanation.
  - The snapshot digest is computed once (cached); `as_dict` no longer serialises twice.
- **Tests:** `RelationOnDemandTests` (5):
  - no relations in the content;
  - **semantics identical** to an exhaustive `pair_relations` enumeration;
  - selective queries are subsets;
  - caching and determinism;
  - the benchmark's timed function never calls `tracemalloc`.
- **Result:** pass.

**X1 (Medium): benchmark timed under `tracemalloc`.**
- **Correction:** `benchmarks/bench_world.py` rewritten. Timing (`time_builds`) and memory (`memory_pass`) are separate passes, and stages are reported separately.
- **Test:** the AST check above.
- **Result:** pass.
- **Erratum:** the performance table in `docs/SS-SPATIAL-001-IMPLEMENTATION.md` §12 is wrong (inflated 4–6×). See §5 for corrected figures.

### Findings with no change needed

These were VERIFIED in IVP-SPATIAL-001, and their behaviour is preserved and still tested by the ported original suite: G1–G9, M1, M3, M4, M6, M11, M12, U1–U4, C1, C3, R1, R2, R5–R12, T1, T2, T5–T9, T12, P1–P4, P7, I1, I2, I5–I7.

- **R3 (relation flicker under 1-px jitter)** and **R4 (identical boxes contained both ways):** documented semantics, not changed. Hysteresis belongs to the future encoder, not to a snapshot model.
- **P6 (`object.__setattr__` bypass):** inherent to Python; documented.

## 5. Performance

**Command:**

```bash
python3 benchmarks/bench_world.py
```

- 200 frames per object count, 10 warm-up frames, medians in milliseconds.
- **No tracemalloc while timing.** Peak allocation is measured in a separate 40-frame pass.
- Machine: this cloud container (Linux x86_64, 4 vCPU, Python 3.13.18), **not the M2**.
- Two consecutive runs were taken (the second run is shown); they agree within about 10% except the first-row warm-up.

| Bounds | Objects | Build (median) | Build p95 | `view(now)` | All relations | (count) | `relations_of` one | 8-object selection | `as_dict` | Peak alloc (separate pass) |
|---|---|---|---|---|---|---|---|---|---|---|
| none | 1 | 0.13 | 0.16 | 0.01 | 0.00 | 0 | 0.00 | 0.00 | 0.11 | 25 KB |
| none | 8 | 0.57 | 0.61 | 0.02 | 0.26 | 112 | 0.04 | 0.24 | 0.57 | 116 KB |
| none | 16 | 1.01 | 1.15 | 0.03 | 0.85 | 352 | 0.11 | 0.25 | 1.04 | 246 KB |
| none | **32** | **1.89** | 1.98 | 0.05 | 3.72 | 1,664 | 0.24 | 0.26 | 1.95 | 676 KB |
| none | 64 | 3.78 | 5.78 | 0.08 | 19.4 | 7,168 | 0.55 | 0.27 | 3.92 | 3.3 MB* |
| none | 100 | 5.93 | 9.00 | 0.13 | 50.8 | 18,180 | 0.85 | 0.28 | 6.18 | 7.4 MB* |
| 2 px | 32 | **2.24** | 2.54 | 0.05 | 3.81 | 1,664 | 0.25 | 0.26 | 2.16 | 686 KB |
| 2 px | 100 | 6.83 | 8.19 | 0.13 | 50.9 | 18,180 | 0.85 | 0.29 | 6.63 | 7.5 MB* |

\* The memory pass includes a full relation query each frame.

**Against the 2 ms target at 32 objects:**
- **Met without angular bounds:** 1.89 ms median.
- **Not met with bounds:** 2.21–2.24 ms median.
- For comparison, the IVP-SPATIAL-001 corrected measurement of SS-SPATIAL-001 (same machine, no tracing) was **6.20 ms**, because it included all-pairs relations.

**Where the remaining time goes** (cProfile, 32 objects, bounded): all per object, about 0.06 ms each.
- bounded `pixel_to_angle`: about 25%;
- field validation (`finite()` about 33 times per object): about 18%;
- `box_extent`: about 13%;
- provenance hash (`json.dumps` + SHA-256): about 7%;
- the rest is record construction.

Removing validation or provenance would trade correctness and traceability for speed, so they were kept.

**Trade-offs of on-demand relations:**

| | |
|---|---|
| **Gains** | Build and serialisation are linear. A consumer that needs relations for a few objects pays O(n) (`relations_of`) or O(k²) (`among`). |
| **Costs** | Relations are no longer part of the snapshot digest; they are reproducible from records, which are in the digest. Every consumer must query. A full query on a dense scene is still O(n²): about 3.7 ms at 32 objects and 51 ms at 100, because the *output* itself is quadratic. |

A spatial index (option C in the audit) was not adopted. It cannot reduce an output that is quadratic by definition.

## 6. Tests

| Suite | Command | Result |
|---|---|---|
| Ported SS-SPATIAL-001 tests (70) | `python3 -m unittest tests.test_world_{coords,schema,relations,temporal,integrity,isolation}` | 70 OK |
| New remediation tests (46) | `python3 -m unittest tests.test_world_remediation` | 46 OK |
| All world tests | the above together | **116 OK**, repeated 3 times, identical |
| Core tests that can run here | `tests.test_lifecycle tests.test_motion tests.test_identity_and_time` | 51 OK |
| Full discoverable suite | `python3 -m unittest discover -s tests -t .` | 340 run (224 existing + 116 world): `FAILED (errors=34, skipped=1, expected failures=4)`. The 34 errors are **identical** (sorted diff) to the baseline recorded before SS-SPATIAL-001: 20 `ultralytics`, 10 `cv2`, 4 `scipy`. **No new failures.** |
| `test_second_sight_v03.py`, `tests.test_diagnostics` | — | **Not executed:** `cv2` is missing (pre-existing; nothing installed) |
| Compilation | `py_compile` on every world-model, test and benchmark file | OK |
| Isolation | `tests.test_world_isolation` (3) | OK. Only allowed added paths since 6e68f36; no existing module imports `second_sight_world`; no camera, model, numpy or network imports |

**Ported original tests** (each test's intent kept; changes visible in `git diff 395e3c0 -- tests`):
- Run unmodified against the remediated code, **30 of the original 70 failed**:
  - **27** used accessors that were removed because they bypassed freshness (`.objects`, `.object()`, `current_objects`, `.relations`, `rejected_inputs`, `identity_changes`, `freshness.status`, `scaled_to`);
  - **2** asserted the old input policies;
  - **1** was the isolation allow-list.
  
  The list is kept in the run log.
- All 30 were ported. Accessor uses now go through `historical_records()`, `view(now)` and diagnostics, via helpers in `tests/world_support.py`.
- **Tests whose expectation changed** because the policy changed deliberately:
  - `test_marginal_detector_overshoot_is_clipped_and_flagged_large_is_refused`: overshoot is now clipped and flagged; only no-overlap boxes are refused.
  - `test_invalid_input_rejection`: RawDetections pass through to the core and are reported (I3).
  - `test_exact_duplicate_detections_are_reported`: the duplicate reaches the core and is reported as `input_duplicate` (I3).
  - `test_malformed_detector_output`: assertions now use structured diagnostics.
  - `test_tracking_id_change_is_recorded`: it now asserts the stable `entity_id` (T11).
  - `test_old_frame_makes_snapshot_stale_and_hides_objects`: staleness is asserted on the view, not on a record field.
- **Isolation allow-list:** gains `docs/SS-SPATIAL-002-REMEDIATION.md` and `docs/IVP-SPATIAL-001-INDEPENDENT-AUDIT.md`.

**What the tests are, and are not:**
- All inputs are synthetic: generated boxes and fixed calibrations.
- Expected geometric values in the new tests come from independently written formulas in the test file (the pinhole ray, the forward distortion model, crop geometry), not from the implementation.
- They remain **implementation tests written by the implementer**. They are not independent verification, and they exercise no real camera, lens or detector.

## 7. Acceptance matrix (against IVP-SPATIAL-001)

| Finding | Severity | Status after SS-SPATIAL-002 | Evidence |
|---|---|---|---|
| M8 distortion outside domain / reversed direction | Critical | **Corrected** (refused at construction; per-pixel verified inverse; no fallback) | `DistortionTests` |
| M9 `ZeroDivisionError` | High | **Corrected** | `test_no_zero_division_escapes` |
| M10 non-invertible coefficients accepted | High | **Corrected** (domain validation) | `test_exact_audit_cases_are_refused…` |
| T3 stale objects readable as current | High | **Corrected** | `StaleAccessTests` |
| T4 tentative as current | High | **Corrected** | `UnconfirmedTests` |
| T10 silent exclusion in a current snapshot | High | **Corrected** (`degraded`, fail-closed view, diagnostics) | `DroppedObjectTests` |
| M2 elevation convention undocumented | Medium | **Corrected** (documented, explained, tagged, tested) | §3, `ConventionTests` |
| M7 crop accepted as resize | Medium | **Corrected** (declared transforms only; crop geometry correct) | `test_crop_is_not_a_resize` |
| U6 extent without uncertainty | Medium | **Corrected** | `test_extent_uncertainty_is_stated` |
| C4 calibration change unflagged / unguarded | Medium | **Corrected** | `CalibrationIntegrityTests` (4) |
| I3 adapter altered input | Medium | **Corrected** (identical core state in 11 differential cases) | `AdapterParityTests` |
| P5 mutable calibration dict | Medium | **Corrected** | `test_snapshot_calibration_record_is_immutable` |
| T11 id changes on adoption | Medium | **Corrected** (stable `entity_id`, no fabricated merges) | `IdentityTests` |
| X1 benchmark under tracemalloc | Medium | **Corrected**; SS-SPATIAL-001 table superseded | `test_benchmark_does_not_trace_memory_while_timing`, §5 |
| X2–X5 quadratic relations every frame | Medium | **Corrected** (on demand, selective, per object; semantics identical) | `RelationOnDemandTests` |
| R3 relation flicker | Medium | Not changed (encoder concern); documented | — |
| M5 pixel-centre convention | Low | **Corrected** (`from_opencv`, documented) | `test_opencv_principal_point_convention` |
| U5 zero-width bounds | Low | **Corrected** (labelled) | `test_zero_width_bounds…` |
| R4 identical boxes contained both ways | Low | Not changed; documented | — |
| C2 implausible pixel aspect | — | **Corrected** (fy/fx ∈ [1/5, 5]) | `test_implausible_pixel_aspect_is_refused` |
| C6 no physical calibration | — | **Open** (needs authorised capture) | — |
| U8 detector box error unmeasured | — | **Open** | — |
| I4 / I8 runtime Pipeline not exercised | — | **Open** (`cv2` unavailable; integration out of scope) | — |
| All other audit items | VERIFIED | Preserved | Ported 70 tests |

**Against the brief's acceptance requirements:**

| # | Requirement | Evidence |
|---|---|---|
| 1 | Stale objects cannot reach consumers as current | `StaleAccessTests` |
| 2 | Unconfirmed objects distinguished | `UnconfirmedTests` |
| 3 | Distortion cannot produce silent incorrect directions | `DistortionTests` |
| 4 | Unsupported calibration rejected | Distortion domain, tangential limit, pixel aspect, identity collision tests |
| 5 | Calibration changes detected | `test_explicit_change…`, `test_tampering…` |
| 6 | Crop handling correct | `test_crop_is_not_a_resize`, `test_undeclared_size_change…` |
| 7 | Angle conventions documented | §3, `ConventionTests` |
| 8 | Adapter compatible with the original core | `AdapterParityTests` (11 identical cases); `Pipeline` itself not run (cv2) |
| 9 | Identity stable where supported | `IdentityTests` |
| 10 | Relations optimised | §5, `RelationOnDemandTests` |
| 11 | New regression tests pass | 46/46 |
| 12 | Existing relevant tests pass | 70 ported + 51 core; full-suite error set identical to baseline |
| 13 | Original implementation preserved | 395e3c0 unchanged; its worktree clean |
| 14 | No protected data accessed | Synthetic inputs only; isolation test |
| 15 | No production or main changes | `main` 6e68f36; remote heads identical |

## 8. Remaining limitations

1. **No physical camera calibration** (C6). Before real-camera use, the following is needed (requires authorisation):
   - a ChArUco or checkerboard capture of the actual stream, at the resolution passed to the model;
   - device identification (AVFoundation indices are not stable);
   - conversion with `from_opencv`;
   - worst-case bounds from residuals and a bootstrap;
   - validation against targets at surveyed angles.
2. **Distortion uncertainty is unknown,** not bounded. Tangential terms are limited to |p| ≤ 0.05, and uniqueness with tangential terms is numerically verified, not proven.
3. **Crops cannot be detected** automatically; they must be declared, with evidence.
4. **Detector box error is unmeasured** (U8); `centre_bound_px` remains caller-supplied.
5. **The 2 ms target is met at 32 objects only without angular bounds,** on this container, not the M2. A full relation query on a dense scene is still about 4 ms at 32 objects (quadratic output).
6. **Not integrated** with `second_sight_v03.Pipeline`. Its tests could not run here (`cv2` missing).
7. **Relations are image-frame only,** with no hysteresis (R3).
8. **Entity continuity** is only what TrackMemory's record continuity supports. Re-identification after expiry is not attempted.

## 9. Independent verification required

This document is implementation evidence. Before SS-HAPTIC-ENCODING-001 depends on this model, a separate engineer should:
- repeat the IVP-SPATIAL-001 probes against `ss-spatial-002`;
- independently re-derive the distortion domain argument (§4) and the convention (§3);
- re-run the benchmark on the target hardware;
- review the 30 ported tests' diffs for loss of intent.
