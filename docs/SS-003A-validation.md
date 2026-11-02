# SS-003A: independent validation of the evaluation lab

Status as of 2026-11-02. The lab is used only for evaluation; the runtime
(`second_sight.py`, `second_sight_v03.py`, `second_sight_core/`) is unchanged.

## 1. Reference dependencies (lab only)

These are installed in the project venv from `requirements-lab.txt` with
`pip install --require-hashes --no-deps -r requirements-lab.txt`. Nothing
else changed: `pip freeze` before and after differs only by these four lines,
and `pip check` is clean.

| Package | Version | Licence | Source / notes |
|---|---|---|---|
| pycocotools | 2.0.11 | BSD-2-Clause ("FreeBSD") | PyPI, the maintained COCO API (github.com/ppwwyyxx/cocoapi). abi3 wheel for CPython ≥3.12 on macOS universal2. Depends only on numpy. |
| scipy | 1.18.1 | BSD-3-Clause | PyPI, cp313 macOS 14 arm64 wheel. Requires numpy ≥2.0,<2.8 (installed: 2.5.4). |
| trackeval | 1.3.0 | MIT | PyPI fork (github.com/kovalp/TrackEval) of the official JonathonLuiten/TrackEval. The official repo's last commit is `12c8791b` (2022), and its Identity metric uses `np.int`, which numpy ≥1.24 removed, so it cannot run here. A normalised diff of every file we use (`metrics/clear.py`, `metrics/identity.py`, `metrics/_base_metric.py`, `datasets/_base_dataset.py`, `datasets/mot_challenge_2d_box.py`) shows only `np.int`/`np.float` → `int`/`float` (exact aliases), import order and type hints. The installed files match the inspected sdist. The declared dependency `opencv-python>=4.11` is already satisfied by the installed 5.0.0.93 and was not touched (`--no-deps`). |
| tabulate | 0.10.0 | MIT | Imported by trackeval. |

## 2. What is validated

| Metric | Reference | Status |
|---|---|---|
| AP@0.5, AP@0.5:0.95, mAP (area "all", no detection limit) | pycocotools 2.0.11 | **Validated.** Equal to 1e-12 in 17 named tests (including the Phase 0 toy fixture) and 300 randomised multi-frame cases in the test suite, plus 6,000 randomised cases during investigation. |
| Same, with COCO maxDets | pycocotools | Convention verified: COCO truncates per image **per category**. Our scorer has no limit; truncating its input per (frame, class) reproduces COCO. |
| COCO area ranges (small/medium/large) | pycocotools | **Not implemented by our scorer.** COCO area AP must come from pycocotools. |
| Operating-point precision/recall, confusion matrix, calibration (ECE) | none | **Provisional** (hand-calculated fixtures only). |
| CLEAR: TP, FN, FP, IDSW, Frag, MT, PT, ML, MOTA, MOTP | TrackEval 1.3.0, MOTChallenge 2D box pipeline | **Validated** (MOTP when TP > 0). Equal in 12 named tests (including the Phase 0 toy fixture) and 300 randomised sequences in the suite, plus 6,000 during investigation. |
| Identity: IDTP, IDFN, IDFP, IDF1, IDP, IDR | TrackEval Identity | **Validated.** |
| Ignore regions in tracking | TrackEval MOT distractor preprocessing | **Validated** for MOT semantics. Other TrackEval pipelines (TAO, BDD) preprocess differently and are not validated. |
| Frag_strict | none | **Lab-defined, provisional.** |
| HOTA | not implemented | n/a |
| SYN-MEM scores | none (synthetic engineering test) | **Provisional.** Scorer v2 is hand-checked. |
| Paired bootstrap | none | **Provisional** (determinism and input checks only). |

The reference suite (`tests/test_lab_reference.py`) catches these deliberate
mutations, each of which reverts a convention:
- first-index ties;
- rounded IoU thresholds;
- no TrackEval frame skip;
- reversed assignment order;
- strict `>` in Identity;
- Phase 0 ignore removal;
- AP divided by 100.

## 3. Discrepancy register

Every difference found against the references is listed here. None remains
unexplained.

| ID | Where | Phase 0 behaviour | Reference behaviour | Resolution |
|---|---|---|---|---|
| D1 | Detection matching | Equal-IoU tie → first ground truth | pycocotools → **last** ground truth (`if iou < best: continue`) | Adopted COCO's rule. It changed AP in 1 of 400 random cases. |
| D2 | AP thresholds | `round(arange(0.5, 0.96, 0.05), 2)` | `np.linspace(.5, .95, 10)`; the 0.90 threshold is 0.8999999999999999 | Adopted COCO's exact values. A test pair with exactly that IoU proves the difference matters. |
| D3 | CLEAR continuity and Frag | Every annotated frame broke unmatched segments | TrackEval skips frames with **no GT or no tracker boxes**, keeping continuity, so they never create a fragment | Adopted for `Frag`. Our stricter count is kept as `Frag_strict`. Two Phase 0 hand tests had asserted the stricter behaviour "like TrackEval" and were wrong; they are corrected. |
| D4 | CLEAR assignment ties | `lap.lapjv` | `scipy.optimize.linear_sum_assignment` | Now uses the same solver on the same matrix, so equally optimal ties resolve identically. Under exact ties the result is a convention, not a fact. |
| D5 | MOTA with no GT or no tracker boxes | (TP−FP−IDSW)/max(1, TP+FN) | Per-sequence early return leaves MOTA at 0; TrackEval's own sequence combination recomputes our value | Kept our value. The adapter reports both, and the test asserts both. |
| D6 | Identity overlap test | IoU ≥ 0.5 − eps | Exact `>= 0.5` (CLEAR uses 0.5 − eps) | Adopted. |
| D7 | Tracking ignore regions | Drop any tracker box whose best ignore IoU ≥ 0.5 beats its best object IoU | One-to-one Hungarian over objects and regions; drop boxes assigned to a region | Adopted. |

D3 matters for Second Sight. Its dominant live failure is frames where the
tracker outputs nothing (SS-002), and TrackEval's `Frag` does not count those
breaks. Report `Frag_strict` alongside `Frag` for Second Sight data.

## 4. V0.3 memory under tracker identity changes

Investigated with SYN-MEM-v1, the new SYN-MEM-ID-v1 scenarios and controlled
variants. Nothing was changed in the runtime.

| Observation | Cause | Classification |
|---|---|---|
| Old record emits LOST and EXPIRED while the object is visible after a new tracker id (id_change_short; also when continuously visible) | Memory is keyed by tracker id. Re-association exists only for id-less fallback records (`TrackMemory._resolve_tracked`). A ByteTrack→ByteTrack change creates a second record, and the old one ages out. Same scenario with an unchanged id gives a clean REAPPEARED. | **Expected consequence of the current design**, not a coding error. It produces two concurrent records for one object (44 frames in id_change_short) and a LOST event for a visible object when the switch happens while visible. |
| id_change_late "duplicate announcement" | Memory expires after 5 s. An unchanged tracker id returning after 12 s is announced again in exactly the same way. | **Scoring error in scorer v1**, not a V0.3 defect. Scorer v2 classifies it as a re-announcement after absence. |
| Same object announced twice when the tracker id switches while it stays visible more than 10 s after the first announcement (new scenario id_switch_visible_late) | `SpeechPolicy` suppresses (label, region) for 10 s from the last **announcement**, not the last **sighting**. | **Design gap against the policy's stated intent** ("guards against a tracker ID switch re-announcing the same object"). User-facing. |
| A different phone placed in the same spot within 10 s is never announced (replaced_same_place) | Same (label, region) suppression | **Risk of the current policy**. Any identity-merging fix makes this case worse unless it is guarded. |
| Scorer v1 attributed a record's events to every object it ever covered (id_swap double count) | Lab scoring | **Fixed in scorer v2.** Events are attributed to the object that fed the record at that frame, and renames propagate so wrong merges are visible. |

### Proposed runtime solution (not implemented; needs approval)

1. **P1: identity handoff in `TrackMemory`.**
   - When an unknown ByteTrack id appears, consider non-fallback records that:
     - have a compatible label;
     - were not observed in the current frame;
     - were last seen within `handoff_within_seconds` (≤ memory TTL);
     - overlap the new box at IoU ≥ `match_iou`, unambiguously by `ambiguity_margin`.
   - Adopt the best such record as an alias, emitting IDENTITY_ADOPTED with certainty "probable". A LOST record yields REAPPEARED, not APPEARED.
   - Never adopt a record that was matched in the same frame, which protects id_swap and two-object scenes.
2. **P2: suppression keyed on sightings.** Refresh the (label, region) suppression time whenever a confirmed record of that label is observed in that region, so suppression ends only after the object has been unobserved for 10 s.
3. **P3: replacement guard.** Before merging or suppressing, require that the gap since the old record's last sighting is no longer than `handoff_within_seconds`. Report merges as "probable", never "observed".

### Acceptance criteria (measurable, synthetic first)

- **SYN-MEM-ID-v1** (`IDENTITY_TARGETS`, development seeds): every target met.
  - false_lost = 0;
  - false_expired = 0;
  - max_concurrent_records = 1;
  - duplicate_announcements = 0;
  - id_change_after_gap gives appeared 1 and reappeared 1;
  - no record spans two objects in two_phones_one_switch.
- **SYN-MEM-v1:** every expectation met except the ones the fix is meant to change, which are listed and changed in the same commit (id_change_short: appeared 2 → 1, reappeared 0 → 1, false_expired 1 → 0).
- **replaced_same_place:** the merge rate is measured and reported. The second phone must not be described with certainty "observed".
- **Existing 115 runtime tests:** pass unchanged.
- **Real data, before any claim:** replay of the S1 recordings with hand-annotated identity, scored on development recordings only.

### Regression tests

`tests/test_lab_memory_identity.py`:
- characterisation tests pin today's behaviour;
- four `expectedFailure` tests encode the targets. When a fix lands, unittest reports unexpected successes and the markers must be removed in the same change.

## 5. Reproducibility and scientific validity

- **Phase 0 commit re-run.** Re-running `experiments/phase0_example.yaml` at commit `7c0f51c` in a clean worktree reproduced `metrics.json`, `memory_scenarios.json` and `report.md` byte for byte. That run is `20261102T080448015917Z-phase0-example-da7f6f6a`.
- **Phase 0 results preserved.** All three Phase 0 run directories still verify against their manifests.
- **Holdout protection:**
  - The runner refuses a non-development split before anything is logged.
  - `max_seeds` cannot reach holdout.
  - SYN-MEM benchmark scenarios now refuse holdout seeds at generation unless given a logged `holdout_final` access entry.
  - No holdout seed has been generated.
- **Access logging.** Ad-hoc development access during this investigation is recorded retroactively in the access log. Unit tests read development seeds 0, 1, 10, 11 and 12 without per-run logging.
- **Cached-detection scope** (`cache_scope.py`). Cached detections count as equivalent only for a setup covered by an authoritative, verified, EXACT cache-check run. A covered setup matches all of:
  - recording hash;
  - model hash;
  - ultralytics, torch, numpy, cv2 and Python versions;
  - image size and decoder;
  - live conf and max_det;
  - cache spec;
  - tracker config.

  Today only the two S1 recordings at conf 0.55, max_det 10 and ByteTrack track_buffer 30 are covered. An SS-002 C1 experiment, which changes the tracker's input confidence, needs its own cache-check.
- **SS-002 C1.** C1 has not been implemented, and none of this work touches it.

## 6. Commands

```bash
cd ~/Second-Sight && source .venv/bin/activate && export YOLO_OFFLINE=1
pip install --require-hashes --no-deps -r requirements-lab.txt   # once
python -m unittest discover
python -m unittest tests.test_lab_reference -v                  # reference comparisons only
python -m second_sight_lab run experiments/phase0_example.yaml
python -m second_sight_lab verify lab_results/<run_id>
```
