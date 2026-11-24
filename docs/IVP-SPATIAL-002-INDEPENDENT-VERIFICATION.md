# IVP-SPATIAL-002: Adversarial verification of SS-SPATIAL-002

## 1. Executive verdict

**B: CONDITIONALLY ACCEPTED.** The core architecture is sound and most remediation claims reproduce. Two high-severity defects must be corrected and verified before haptic encoding:

| | Defect | Where |
|---|---|---|
| H1 | A `SnapshotView` keeps returning objects, and reporting `"current"`, after the snapshot has expired. Stale data can still reach a consumer through the official API. | `schema.py` `SnapshotView` |
| H2 | A new physical object can inherit an old object's `entity_id` when TrackMemory reuses a track id after expiry. | `builder.py` `WorldModelBuilder._update_entities` |

There are no critical defects.

> **Independence caveat (must be read with the verdict).** This verification was carried out by the same AI agent that wrote SS-SPATIAL-001, the IVP-SPATIAL-001 audit, and the SS-SPATIAL-002 remediation. The brief asks for a reviewer who is not the implementer; **that condition is not met.** The work below was adversarial: independent reference formulas, random differential fuzzing, mutation testing, and an independent benchmark harness. It is still a self-review. **It does not constitute independent verification.** A separate engineer must review at least H1, H2 and Parts 2–5 before acceptance.

---

## 2. Exact commit and environment

| Item | Value |
|---|---|
| Target | `388211ea7e9951f36413d2bc2c181653ec060296` (`ss-spatial-002`) |
| Parent | `395e3c0ffc415727784d13d279e9bfcc9f901d73` (`ss-spatial-001`) |
| Ancestry | 395e3c0 and 6e68f36 are ancestors of 388211e (`git merge-base --is-ancestor`); 1 commit since 395e3c0 |
| Change set | 20 files (`git diff --name-status 395e3c0 388211e`): 17 modified (package, 7 tests/fixtures, benchmark); 3 added (`tests/test_world_remediation.py`, `docs/SS-SPATIAL-002-REMEDIATION.md`, `docs/IVP-SPATIAL-001-INDEPENDENT-AUDIT.md`). No change to `second_sight_core`, `second_sight.py`, `second_sight_v03.py`, `second_sight_lab`, `second_sight_diag`, `tools`, `tests/helpers.py` |
| Audit report copy | SHA-256 `95be429215f1cfd6dea9012922d1c40d9a9c4800832f99e7d5f572e14b824b76` for the original (untracked, `/home/user/ivp-spatial-audit`), the working-tree copy, and the blob in 388211e: **byte-identical** |
| IVP-001 report | SHA-256 `e3cfe4b4…fac61c`; untouched |
| Other branches | `main` 6e68f36, `ss-spatial-001` 395e3c0, `claude/fervent-einstein-2r9vy7` b1a107e; all remote heads identical before and after (`git ls-remote` diff empty) |
| Working trees | Clean at start and end (`git status --porcelain --untracked-files=all`), apart from the two untracked IVP reports, which were not touched |
| Verification worktree | `/home/user/ivp-spatial-002-verify`, detached at 388211e. This report is its only addition. |
| Machine | Linux 6.18.44 x86_64 cloud container, 4 vCPU (Intel Xeon @ 2.10 GHz), Python 3.13.18. **No Apple M2 measurement was possible.** |

**Note on "changed on disk".** The agent's environment reported that files in the `ss-spatial-001` and `ss-spatial-002` worktrees had changed on disk since they were last read. `git status` showed both worktrees clean at their commits, and the 21 target files' SHA-256 values were unchanged at the end of the verification. No uncommitted modification exists.

## 3. Methodology

- **Read-only.** No repository file was modified apart from this report in the disposable worktree. Nothing was installed. No protected, pilot, holdout or real camera data was accessed, and no model inference was run.
- **Probe scripts** are kept outside the repository, in the session scratchpad `…/scratchpad/ivp-spatial-002/`: `probe_api.py`, `probe_distortion.py`, `probe_flips.py`, `mutate.py`, `perf.py`. Results are stored as JSON there.
- **Independent references** were written in the probe files, not taken from the implementation:
  - pinhole ray and spherical angles;
  - the Brown–Conrady forward model;
  - the radial domain limit, from a separate fine scan of the cubic g′(s) with bisection;
  - closed-form crop and resize intrinsics.
- **Differential fuzzing:** 300 random seeds × 25 frames, run through the bare `TrackMemory` + `EventDetector` and through the adapter. Inputs included out-of-frame boxes, zero sizes, NaN and out-of-range confidences, repeated and missing ids, and exact duplicates.
- **Mutation testing:** 20 targeted mutants, each applied to a **scratch copy** of the package. Each mutant re-introduces an audited defect or breaks a contract. The six world-model test modules were run against each mutant.
- **Benchmarks:** an independent harness. Warm-up of 20 frames, 150 frames, 3 repetitions, GC disabled during timing, no tracemalloc anywhere. The repository benchmark was also re-run.

## 4–5. Tests performed and results

### Part 1: Git and reproducibility

All items are **VERIFIED** (§2).

### Part 2: Stale data and consumer access

| Test | Expected | Result | Status |
|---|---|---|---|
| Public surface of `WorldSnapshot` | No current-object accessor | `as_dict, builder_version, calibration, clock_tolerance_s, config_digest, content_dict, diagnostics, digest, expired_ids, frame_index, frame_size, frame_time, health, historical_records, relation_config, schema, sequence, session_id, snapshot_time, valid_until, validity_at, view`: no `objects`, `object`, `current_objects` or `relations` | VERIFIED |
| `view(late).objects`, `.unconfirmed`, `.relations()`, `.get()` | Empty / KeyError | 0 / 0 / 0 / KeyError | VERIFIED |
| Boundaries | before by 1 s → invalid; within tolerance (−5 ms) → current; beyond → invalid; at `valid_until` → current; `valid_until` + 1e-12 → stale; `nextafter(valid_until)` → stale | As expected | VERIFIED |
| Invalid `now` (NaN, inf, str, None, bool) | Refused | `ValidationError` in every case (fail-closed by exception; consumers must catch it) | VERIFIED |
| Out-of-order frame; missing timestamp | Invalid, no records | `invalid`, 0 records, in both cases | VERIFIED |
| Degraded snapshot | View empty | Empty | VERIFIED |
| **Cached view reused after expiry** | A view must not report current objects after `valid_until` | **`view = snap.view(t0)` held past expiry still returns 2 objects, `.validity == "current"`, and 2 relations** | **FAILED: H1** |
| `historical_records()`, `_records`, `view._snapshot._records` | Explicitly raw or private | Reachable. They carry no currency claim, but nothing stops a consumer rendering them. | PARTIALLY VERIFIED (by convention) |
| `as_dict()` | Validity explicit | `validity_at_build: "current"` plus `valid_until` plus an `evaluation` note. A naive log reader could take `validity_at_build` as current. There is no typed deserialiser (`from_dict` absent), so a reader of a serialised snapshot cannot obtain a time-checked view. | PARTIALLY VERIFIED (L3) |
| `dataclasses.replace(snap, valid_until=1e18)` | Deliberate forgery | Produces a "current" view at any time | Noted (deliberate misuse; not an accident path) |
| Tentative silently confirmed | Impossible | `replace(record, lifecycle="tentative", confirmed=True)` raises `ValidationError` | VERIFIED |
| Round trip | Validates | `validate_snapshot_dict(json.loads(json.dumps(as_dict())))` passes | VERIFIED |

**Answer:** expired objects **can** still reach a consumer, through a previously obtained `SnapshotView` (H1). Every other accidental route is closed.

### Part 3: Lens distortion

| Test | Result | Status |
|---|---|---|
| Refusal decision against the **independent** domain limit (r_d of corner vs rd_max from a separate cubic scan): k1 ∈ {−0.2, −0.3, −0.5, −0.9}, (−2, 1), +0.3, (0.05, −0.02, k3 = 0.001), each at fx ∈ {200, 400, 554.256, 1000, 5000} | **35/35 agree.** For example, −0.2 is refused at fx 200 and 400 (corner r_d 2.0 and 1.0 > 0.8607) and accepted at 554 (0.72); −0.3 at fx 554 is refused (0.7217 > 0.7027). | VERIFIED |
| Random sweep: 600 calibrations (k1 ±0.6, k2 ±0.4, k3 ±0.15, p ±0.05 or 0), four aspect ratios, including 4000×10 and 480×640, fx 0.35–3× half-width | 421 accepted, 179 refused. On a 65×49 grid of every accepted calibration: **worst forward reprojection 5.5e-9 px**; **0 runtime refusals inside the image**; 0 crashes | VERIFIED |
| Sign reversals | Radial-only (112 models): **0**. Tangential (309): reversals occur, at most 45 px from the axis. This is **correct geometry**: tangential terms up to 0.05 legitimately shift the ray across the axis, and the forward residual is ≤ 5.5e-9. | VERIFIED (see L2) |
| Silent pinhole fallback | None found. Refusals raise `DistortionDomainError` with `reason` and `pixel` | VERIFIED |
| Mathematical sufficiency of refusal | For radial models the argument is sound: g strictly increasing on [0, r_mono], and the maximum r_d of a rectangle containing the principal point is attained at a corner. **But r_mono is found by a sampled scan.** Constructed counter-example: g′(s) = 7k3(s−1)²(s+1) − δ with δ = 1e-8, k = (−0.33333, −0.2, 0, 0, 0.142857). The true first stationary point is r = 0.99996; the implementation finds `r_mono = inf` and **accepts** the calibration. With δ ≥ 1e-6 it is correctly refused. The non-monotone interval here is about 1e-4 wide, so the resulting angular ambiguity is negligible, but the claim of a provable domain check does not strictly hold. | PARTIALLY VERIFIED (L1) |
| Extremes | fx = 20 with k1 = −0.01 refused (corners beyond the domain); fx = 1e6 accepted (az −0.018°); 4000×10 accepted; p = (0.05, 0.05) at fx 300 refused (`singular_jacobian`); k1 = 9.9 at fx 100 accepted (az −29.03°, invertible) | VERIFIED |

### Part 4: Transforms and calibration integrity

| Test | Independent expected | Result | Status |
|---|---|---|---|
| Crop (x0 200, y0 100, 960×540) of a 1920×1080, 78° camera, pixel x = 0 | atan((0 − (cx − 200))/fx) = −32.66308059° | −32.66308059° | VERIFIED |
| Crop then resize to 480×270, x = 480 | fx′ = fx/2, cx′ = (cx − 200)/2 → 9.575916365° | 9.575916365°; ref `c@v1+crop:200,100,960x540+resize:480x270` | VERIFIED |
| Crop beyond the image; crop excluding the principal point | Refused | Both refused | VERIFIED |
| Spherical round trip (az, el) → ray → pixel, 21×16 grid | 0 | Max error 5.7e-14 px | VERIFIED (convention internally consistent and invertible) |
| In-place tamper of a frozen calibration (`object.__setattr__(cal, "fx", …)`) | Detected | `health.calibration = "invalid"` | VERIFIED |
| Tamper of both the calibration and the builder's stored digest | — | `valid`: undetected (requires deliberate access to private state) | Noted (L4) |
| `transforms=(StreamTransform(crop…),)` given at construction without changing intrinsics | — | Accepted; the ref claims a crop that was never applied | Noted (L4: provenance forgery possible) |
| Version reuse in another builder | — | Accepted (the collision registry is per builder, not global) | Noted (L4) |
| Undeclared resolution change | Directions withheld | `calibration_mismatch` (existing test) | VERIFIED |

### Part 5: Adapter and identity

| Test | Result | Status |
|---|---|---|
| Adapter passes `RawDetection` objects unchanged (spy on `TrackMemory.update`) | Same objects, same order, same count, including out-of-frame, NaN and duplicate inputs | VERIFIED |
| Differential fuzz: 300 seeds × 25 frames; events plus full `TrackMemory.describe()` | **0 mismatches** | VERIFIED |
| Legitimate adoption (fallback → tracker id) | Entity continues (existing tests) | VERIFIED |
| Ambiguous adoption | Not merged (existing test) | VERIFIED |
| **Track id reused after expiry, with prior adoption** (`fb:1` adopted as `bt:5`, lost, expired; then `bt:5` re-appears at x = 100 for a different object) | The new object is reported with **`entity_id = "fb:1"`**, the identity of the earlier object | **FAILED: H2** |
| Same reuse without adoption | The new object gets `entity_id = "bt:5"`, the same as the expired object. It is indistinguishable from continuity. | **FAILED: H2** |
| Dropped objects | `object_excluded` diagnostic; snapshot `degraded`; view empty | VERIFIED |
| One unplaceable box (no overlap with the frame) | Degrades **every** frame for as long as the track exists: `[("degraded", 0)] × 3` | Noted (M1: fail-closed, but one bad detection blanks the whole scene) |

### Part 6: Relationships

| Case | Result | Status |
|---|---|---|
| Touching (gap 0) | `left_of`, `adjacent_to` | VERIFIED (documented) |
| Overlap of 1e-12 px | `overlapping` only | VERIFIED |
| Identical | `overlapping`, `contained_in` (both ways) | VERIFIED (documented) |
| Partial containment | `overlapping` only | VERIFIED |
| Nested | `contained_in`, `overlapping` | VERIFIED |
| Corner touch | `left_of`, `above` | VERIFIED |
| Degenerate box | `ValidationError` | VERIFIED |
| `between` (3 in a row) | (bt:2, bt:1, bt:3) | VERIFIED |
| Depth kinds requested (`near`) | Refused with an explanation; listed in `unassessed_relations` | VERIFIED |
| `relations_of` | Excludes `between` (documented) | VERIFIED |

Complexity, medians in milliseconds (independent harness):

| Objects | `relations()` | `relations_of(one)` |
|---|---|---|
| 8 | 0.25 | 0.061 |
| 16 | 0.93 | 0.126 |
| 32 | 3.80 | 0.26 |
| 64 | 15.7 | 0.55 |
| 100 | 39.2 | 0.86 |

The full query is quadratic in the output; the per-object query is linear.

### Part 8: Test quality

- **Runs:** the 116 world tests ran (`... ok` counted = 116), with 0 skips and 0 expected failures among them. The 51 core tests pass. The full suite ran 340 tests with `errors = 34, skipped = 1, expected failures = 4`. The 34 errors are **identical** to the recorded baseline (sorted diff): 20 `ultralytics`, 10 `cv2`, 4 `scipy`. The skip and the 4 expected failures are pre-existing lab tests (`test_lab_coco`, `test_lab_memory_identity`).
- **Migration did not weaken assertions.** Per migrated file, assertion counts went 53 → 55, 13 → 13, 24 → 24, 43 → 44, 58 → 60 and 3 → 3; test counts are unchanged. Each removed assertion has a 1:1 replacement.

**Mutation testing (20 mutants): 17 killed.**

| Mutant | Outcome |
|---|---|
| M01 view treats tentative as confirmed | killed |
| M02 validity ignores `valid_until` | killed |
| M03 view ignores validity (T3) | killed |
| M04 domain check removed | **survived** (see below) |
| M05 solution verification removed | **survived** (see below) |
| M06 exclusion does not degrade (T10) | killed |
| M07 entity not carried on adoption (T11) | killed |
| M08 adapter drops out-of-frame boxes (I3) | killed |
| M09 separable elevation | killed |
| M10 focal uncertainty ignored | killed |
| M11 crop treated as resize (M7) | killed |
| M12 calibration change not recorded (C4) | killed |
| M13 touching boxes not `left_of` | **survived**: no test pins the boundary |
| M14 clock tolerance removed | killed |
| M15 azimuth sign flipped | killed |
| M16 tangential limit removed | killed |
| M17 `view.get` returns unconfirmed | killed |
| M18 stale frame accepted | killed |
| M19 digest re-check removed | killed |
| M20 identity-collision check removed | killed |

- **M04 and M05 survive because the defences overlap.** With **both** removed, k1 = −0.3 is still refused by the third layer (the radial bracket check). Behaviour is protected; the individual layers are not tested in isolation.
- **Tests that genuinely reproduce prior audit failures:**
  - `StaleAccessTests`, `UnconfirmedTests`, `DroppedObjectTests`;
  - `DistortionTests` (exact audit cases);
  - `test_crop_is_not_a_resize`;
  - `AdapterParityTests` (differential);
  - `CalibrationIntegrityTests`, `IdentityTests`.
- **Implementation-detail tests:** `test_benchmark_does_not_trace_memory_while_timing` (static AST check) and `test_relation_queries_are_cached…` (object identity of the cache).
- **Missing edge cases:**
  - a cached view after expiry (H1);
  - track-id reuse after expiry (H2);
  - the touching boundary (M13);
  - narrow non-monotone distortion (L1);
  - a persistently degrading single detection (M1).
- **Shared assumptions:** the geometry tests use independent formulas, which is good. The adapter differential compares against the same core code the adapter wraps, so it proves input pass-through, not correctness of the core. No test executes `second_sight_v03.Pipeline`.

## 6. Defects

| ID | Severity | Defect | File / function | Evidence | Recommendation |
|---|---|---|---|---|---|
| **H1** | **High** | A `SnapshotView` is evaluated once at construction and never expires. A consumer that keeps a view (natural in a render loop, a cache, or another thread) gets stale objects labelled `current` indefinitely. This re-opens the hazard behind IVP-SPATIAL-001 T3 through the sanctioned API. | `schema.py` `SnapshotView.__init__`, `.objects`, `.validity`, `.relations` | `probe_api.py` → `access_paths["CACHED view reused after expiry"] = 2 objects, validity "current"` | Bind every read to a time: `view.objects_at(now)`, or store `valid_until` in the view and require `now` on access, or make views single-use with an explicit expiry check; add regression tests |
| **H2** | **High** (low likelihood with monotonic ByteTrack ids; certain if ids are reused, for example after tracker re-initialisation) | `_update_entities` keeps the entity mapping of a track id across TrackMemory's deletion and re-creation of that id after expiry (`UpdateResult.removed` is ignored). A different physical object inherits the earlier identity: `fb:1` in the adoption case, `bt:5` otherwise. | `builder.py` `WorldModelBuilder._update_entities` | `probe_api.py` → `reused_id_after_expiry_*` | Retire the entity on `UpdateResult.removed` (and when a record's `first_seen` changes). Mint entity ids that are never reused (for example a session counter). Add tests |
| M1 | Medium | A single detection that cannot be placed (no overlap with the frame) degrades every snapshot for as long as its track lives, so the whole tactile scene is blank. This is fail-closed, but it is a denial-of-service path driven by one bad detection, and it can last seconds (track TTL). | `builder.py` `build` (exclusion → degraded) | `degraded_persistent_blank` | Decide the policy explicitly. For example, degrade only when an excluded object was previously placeable, or expose `view.partial` with the excluded entities listed, so an encoder can signal "incomplete" rather than "nothing" |
| L1 | Low | The monotonic-domain search samples g′. A non-monotone interval narrower than the sample spacing (about 7e-4 in r near r = 1) is missed, and the calibration is accepted. | `calibration.py` `CameraCalibration._r_mono` | `narrow_dip` (δ = 1e-8) | Find the roots of the cubic in s = r² analytically (or with a certified bracketing method) |
| L2 | Low | `MAX_TANGENTIAL = 0.05` permits models whose rays cross the optical axis up to about 45 px from the pixel. This is mathematically correct, but far outside typical lenses (\|p\| ≲ 0.005), so implausible calibrations are accepted. | `calibration.py` `_validate_distortion` | `probe_flips.py` | Tighten the limit, or require provenance (`source = "measured"`) to exceed a plausibility threshold |
| L3 | Low | There is no typed deserialiser, and `validity_at_build: "current"` appears in serialised snapshots. A consumer of logs could misread historical data. | `schema.py` `WorldSnapshot.as_dict`, missing `from_dict` | `deserialiser_exists = false` | Provide `WorldSnapshot.from_dict` that returns an object usable only through `view(now)`; rename the field, for example `validity_when_built` |
| L4 | Low | Provenance and identity can be forged deliberately: transforms claimed without geometry changes; digest tampering; version reuse across builders. | `calibration.py` `CameraCalibration` (`transforms` constructor argument); `builder.py` per-builder registry | `transforms` probes | Construct derived calibrations only through `transformed()`; consider a process-wide registry; document the threat model (accidents, not adversaries) |
| L5 | Low | No test pins touching-box semantics (mutant M13 survived). | `tests/test_world_relations.py` | Mutation run | Add a boundary test |

## 7. Tests that could not run

- `test_second_sight_v03.py` and `tests.test_diagnostics`: `ModuleNotFoundError: cv2`.
- 20 tests needing `ultralytics`, 10 needing `cv2` and 4 needing `scipy`: the same as the baseline.
- `second_sight_v03.Pipeline` itself was never exercised, so live-runtime equivalence is **NOT VERIFIED**.

No dependency was installed.

## 8. Performance (this container only; **no M2 measurement**)

Independent harness: median per repetition, 3 repetitions, ms. Build includes angles, extents, validation and provenance, and excludes relations.

| Objects | Build, no bounds | Build, 2 px bounds | p95 with bounds |
|---|---|---|---|
| 1 | 0.105–0.107 | 0.113–0.117 | 0.14–0.15 |
| 8 | 0.50–0.52 | 0.57–0.62 | 0.63–0.99 |
| 16 | 0.95–0.96 | 1.11–1.14 | 1.17–1.34 |
| **32** | **1.86–1.89** | **2.22–2.23** | **2.73–3.48** |
| 64 | 3.61–3.63 | 4.24–4.34 | 5.2–6.7 |
| 100 | 5.67–5.77 | 6.60–6.75 | 7.7–10.0 |

**Component costs:**
- `pixel_to_angle` is 3.3 µs unbounded and 10.4 µs bounded;
- `box_extent` is 4.7 µs;
- the provenance hash for all 32 objects is 0.18 ms;
- bounds add about 0.36 ms per frame at 32 objects.

**Repository benchmark reproduced** (`bench_world.py --objects 32`): 1.87 ms without bounds and 2.18 ms with bounds, consistent with the independent harness.

**The 2 ms target at 32 objects with angular bounds enabled is NOT met** on this container (median 2.22 ms; p95 up to 3.5 ms). It is met without bounds (median 1.86–1.89 ms), but the p95 reaches 2.3 ms in one repetition. Performance on the Apple M2 is unknown.

## 9. Comparison with IVP-SPATIAL-001

| IVP-SPATIAL-001 finding | Now |
|---|---|
| M8/M9/M10 distortion (critical/high) | **Corrected.** 35/35 domain decisions agree with the independent reference; 0 reprojection errors > 5.5e-9 px over 421 accepted random models. Residual L1. |
| T3 stale access (high) | **Partially corrected:** all removed paths are gone, but a new cached-view route exists (**H1**) |
| T4 tentative as current (high) | **Corrected** |
| T10 silent exclusion (high) | **Corrected** (degraded); new policy concern M1 |
| T11 identity change on adoption | **Corrected for adoption.** A new failure exists on id reuse (**H2**) |
| M2 convention | **Corrected:** documented and internally consistent (round trip 5.7e-14 px) |
| M7 crop | **Corrected** (declared transforms; exact geometry) |
| C4 / P5 calibration integrity | **Corrected**, apart from deliberate tampering (L4) |
| I3 adapter | **Corrected** (0/300 fuzz mismatches) |
| X1 benchmark | **Corrected** (no tracing; results reproduced) |
| X2–X5 relations | **Corrected** (on demand; semantics identical) |
| U5, U6, M5, C2 | **Corrected** |
| C6, U8, I8 | **Still open** (no real calibration, no measured box error, no runtime integration) |

## 10. Haptic-readiness assessment

The model is **not yet ready** to feed a haptic encoder.

| Need | Status |
|---|---|
| Reliable object presence | Presence means "confirmed detection in this frame". The detector's measured recall is low (YOLO11n about 35% on COCO indoor classes in earlier research). **An empty current view does not mean an empty scene**, and no contract states this. |
| Stable identity | Good for adoption; **broken on id reuse (H2)** |
| Direction and uncertainty | Accurate geometry. Uncertainty is **unknown by default**: `centre_bound_px = None`, distortion bounds are unknown, and there is no measured box error. An encoder must not render "unknown" as precise. |
| Temporal freshness | Correct per call; **unsafe for held views (H1)** |
| Prioritisation | **Absent.** There is no salience or ranking; the encoder must supply it. |
| Many objects / density | Linear build. Full relations are quadratic; per-object queries are linear. |
| Missing detections | Not represented (no recall or completeness estimate) |
| Calibration confidence | `CalibrationRef.source` (synthetic / measured) and the `synthetic_calibration` flag. No real calibration exists. |
| Degraded snapshots | Empty view, but no "partial scene" contract (M1) |

**Missing contracts a future encoder needs:**
1. A time-bound view (fixes H1).
2. Never-reused entity identities (fixes H2).
3. A statement that absence of objects is not evidence of absence.
4. A partial or degraded scene representation distinct from "empty".
5. A defined behaviour for direction uncertainty that is unknown.
6. A salience or priority input.
7. A typed deserialiser for cross-process use.

A technically valid spatial model is not a validated sensory-substitution system. Human-factors evidence is entirely outside this verification.

## 11. Outstanding risks

- H1 and H2 (above).
- Self-review: no independent party has verified any of this.
- No real camera calibration; no measured detector box error; no runtime (`cv2`) integration evidence.
- Performance on target hardware unknown; the 2 ms target with bounds is not met here.
- Detector recall limits what any spatial model can convey.

## 12. Acceptance criteria for the next milestone (before SS-HAPTIC-ENCODING-001)

1. **H1 fixed.** A held view can never yield objects after `valid_until`. Regression tests cover a held view, a view passed to another thread, and a view serialised and reloaded.
2. **H2 fixed.** Entity ids are never reused. A track id reused after expiry yields a new entity. Regression tests cover reuse with and without prior adoption.
3. **M1 decided** by the owner (fail-closed blank vs explicit partial view) and tested.
4. **L1** (analytic domain), **L3** (typed deserialiser) and **L5** (boundary test) addressed or explicitly accepted.
5. A **new mutation run** kills every mutant in §5, plus new mutants for H1 and H2.
6. The benchmark is repeated on the target hardware (Apple M2), reporting median and p95 with and without bounds.
7. **Verification by an engineer who is not the implementer.**

---

*No source, test, documentation, configuration or branch was modified. Nothing was committed, pushed, merged or installed. No protected, pilot, holdout, private or live-camera data was accessed. This file exists only in the disposable detached worktree `/home/user/ivp-spatial-002-verify`.*
