# SS-PERCEPTION-002 P2-A: frozen protocol and amendment P2-A.1 (before any inference)

Status: **frozen 2026-11-15, committed before any P2-A model download or
inference.** It implements `docs/SS-PERCEPTION-002.md` section 5. The only
changes are the outcome-independent clarifications in P2-A.1.

Code: `second_sight_lab/p2a.py`. Tests: `tests/test_lab_p2a.py`.

**Preserved.**
- X4 is NOT PROMISING, with its holdout sealed.
- All X1, X2a, X3 and X4 records and branches are unchanged.
- E3's flag stays `False`.
- No runtime change.

**Commit note.** The lab code and tests were committed in `7bf8987`. A shell
quoting error left this document empty in that commit. It is written in full
in the next commit, still before any P2-A download or inference (no
`lab_results/p2a` existed).

## 1. Approval and limits (owner, 2026-11-15)

| Limit | Value | Enforced by |
|---|---|---|
| Downloads | ≤ 150 MB (4 models, 93,470,867 B) | `x4.DownloadBudget` |
| Execution | ≤ 60 min, cumulative over all P2-A supervised stages | `p2a.remaining_time_s`, passed as the hard limit |
| Process memory | ≤ 3 GB (A4) | per-stage supervisor peak RSS |
| Free memory | ≥ 20% | `X4_RULE`: OOM, lost-metric, PSI and limit strikes |
| Hardware | CPU only; no paid infrastructure; no Codespaces; no private or personal imagery; no new dependencies | the pinned `.venv-x4` |

**Model digests.** They are the owner-supplied official v8.4.0 release
digests. The release endpoint returns HTTP 403 to this session (checked
2026-11-15), so every file is re-hashed before load. An ETag is never used as
a substitute.

| Arm | File | Bytes | SHA-256 | What it is |
|---|---|---|---|---|
| B1 | `yolo11n.pt` | 5,613,764 | `0ebbc80d…44ee1` | 80-class COCO detector, labels ignored |
| C1 | `FastSAM-s.pt` | 23,851,578 | `c9f78716…d0844` | **class-agnostic segmentation / proposal method** (single class) |
| C2 | `yoloe-26s-seg-pf.pt` | 40,003,064 | `01605da3…b150a` | **prompt-free open-vocabulary segmenter with a built-in vocabulary**, labels ignored |
| C3 | `yolo26s-objv1-seg.pt` | 24,002,461 | `de0f73b0…041ef` | **365-category Objects365 segmenter**, labels ignored |

The three candidates are **not** equivalent class-agnostic detectors. Their
semantic labels are never used to decide whether a region exists.

**Checked on load (`load_arm_model`).**
- File name, size and SHA-256.
- Task and number of classes: B1 detect / 80; C1 segment / 1; C2 segment
  (vocabulary size recorded); C3 segment / 365. The head class is also
  recorded.
- Load runs inside the X4 no-install, no-download and no-network guards.
- **Licence:** AGPL-3.0, the Ultralytics distribution. The provenance of the
  original FastSAM weights is [unverified].

## 2. Data and sealing

- **P2-DEV only:** 614 X4-DEV images (digest `ea0c91a5…`), each checked
  against the archived Phase 1 SHA-256.
- **P2-TEST is sealed:** 631 images (`7791344f…`). Its ids are computed only
  to verify the frozen digest. They are never listed, inferred, scored or put
  in the P2-DEV ground-truth file.
  - These images are already on disk from X4's DEV phase. P2-A never opens
    them.
  - **B2's X4 cache** is read key by key for P2-DEV ids only. A test shows
    P2-TEST keys are never read.
- **The X4 holdout** is never involved. Every id must also be X4 DEV
  (`require_p2dev`).
- **Access log:** `lab_results/p2a/access_log.jsonl`, which records every
  P2-DEV read.

## 3. Arms and comparability (frozen)

- **One preprocessing for every inferred arm (B1, C1, C2, C3).** Ultralytics
  predict at `imgsz` 640 (letterbox), FP32, CPU, conf 0.001, **class-agnostic
  NMS** IoU 0.7, `max_det` 300, `retina_masks` off. The top 50 valid regions
  are stored, ranked by score.
  - FastSAM's documented default is `imgsz` 1024; 640 is used for every arm,
    for comparability.
  - FastSAM snaps any box covering more than 90% of the image to the full
    frame. This built-in behaviour is kept and reported.
- **B0:** the archived X1 live YOLO11n claims (conf > 0.55, `max_det` 10),
  labels ignored.
- **B2:** archived X4 DEV YOLOE-26S rows (96 prompts; conf 0.001, class-aware
  NMS, `max_det` 300). Labels are dropped and class-agnostic NMS 0.7 is
  re-applied. **Documented difference:** the X4 cache was produced with
  class-aware NMS and the 96-prompt vocabulary.
- **Budgets.** Single-arm comparisons always use the same K (10, 20, 50).
  The union arms add at most K regions. Proposal counts are reported.
- **Ranking.** By model score, descending, stable. No dedup beyond NMS.

## 4. Amendment P2-A.1: ambiguities resolved before inference (outcome-independent)

1. **Matching (changes the primary rule).**
   - **One-to-one greedy in proposal rank order:** each proposal takes the
     unmatched object with the highest box IoU ≥ 0.5.
   - So an object is recalled at most once, and a proposal recalls at most one
     object.
   - The plan's any-match rule is kept as a **sensitivity analysis**.
   - Reason: the owner's P2-A instruction requires one-to-one matching.
2. **Union U(C)+K.**
   - YOLO11n's B0 claims first, in score order.
   - Then C's regions in score order, dropping any with IoU ≥ 0.5 to a B0
     claim, up to K added.
   - So **A3 holds by construction**, and it is still checked image by image.
   - The control **U(B1)+K** is reported alongside.
3. **"R_OOV@10 of U(C)"** means U(C)+10, which has up to 20 regions, against
   B0's at most 10. **A2 is the equal-budget control** (C@10 against B1@10),
   so A1 cannot pass merely by adding regions without A2 also passing.
4. **Holm.**
   - The one-sided bootstrap p is (1 + #{d ≤ margin}) ÷ 2,001.
   - Step-down at α = 0.025, with ties in p ordered by arm name.
   - Candidate *i* passes if its Holm-adjusted lower bound, the α/(m − i)
     percentile of its paired image-level bootstrap difference (2,000
     resamples, seed 0), is ≥ +0.10 (A1) or > 0 (A2), and every earlier
     candidate passed.
5. **Primary population (unchanged).** OOV = every LVIS object whose
   category no COCO class ACCEPTs: **3,334** objects in P2-DEV.
6. **Separate reported groups.**
   - familiar (2,301);
   - OOV-strict (not ambiguous for any COCO class);
   - OOV-COCO-ambiguous (garments, tables and so on, X2a AMBIGUOUS);
   - OOV-in-Objects365 and OOV-not-in-Objects365: normalised exact name or
     synonym match against the 365 names in the pinned
     `cfg/datasets/Objects365.yaml`. This is descriptive and approximate;
   - household (220);
   - size bins.
7. **Parts, reflections, screens and overlaps.** LVIS has no such flags. Every
   LVIS annotation counts as one object as given, and nothing else is treated
   as an object or as empty. Overlapping objects are matched one-to-one.
8. **Best candidate.** Among candidates passing A1–A4, the largest A1 point
   estimate (ties by name).
9. **A4.**
   - Median per-image predict latency, after the first image, ≤ 0.50 s.
   - **And** the supervisor's peak RSS for that arm's inference stage
     ≤ 3,000 MB.

## 5. Gates (unchanged from the plan)

| Gate | Definition |
|---|---|
| A1 | R_OOV of U(C)+10 minus R_OOV of B0: Holm lower bound ≥ +10 points |
| A2 | R_OOV@10 of C minus R_OOV@10 of B1: Holm lower bound > 0 |
| A3 | Per image, familiar objects found by U(C)+10 ≥ by B0 |
| A4 | median latency ≤ 0.5 s; peak RSS ≤ 3 GB |

- **Decision.** PROCEED to P2-B (separate approval) if at least one candidate
  passes A1–A4. Otherwise STOP the discovery-first route at P2-A.
- **Not measurable in P2-A:** proposal precision, false object claims,
  exhaustive recall, naming, safety.

## 6. Stops

- any hash mismatch;
- an architecture differing from the approved model;
- a network or install attempt;
- any wrong-split id;
- a resource abort;
- download > 150 MB;
- cumulative time > 60 min.

One run per stage. Chunks of 100 images are hash-ledgered, and completed
chunks are reused, never rerun. A failed candidate's record is kept.
**No setting changes after any output.**

## 7. Tests (before inference)

- **`tests/test_lab_p2a.py`:** 22 synthetic tests. Topics:
  - one-to-one and any-match matching, the IoU boundary and rank order;
  - top-K and the groups;
  - invalid rows, agnostic NMS, the union order and the randomised A3
    property;
  - Holm, including the tie case, and A2's strictness;
  - the gate decision and best-candidate rule;
  - Objects365 normalisation and mask IoU;
  - **B2 never reads P2-TEST keys**;
  - stage refusals and the approval flag;
  - **CLI routing (each command calls exactly one stage, never E3 or X4)**;
  - the time ledger.
- **With X4 and X2a:** 122 tests pass in `.venv-x4`, and all pass under the
  system Python (the OpenCV test skipped). The full suite shows its usual 49
  missing-module errors.

## 8. Reproduction

```bash
cd /home/user/Second-Sight
python3 -m second_sight_lab p2a-run p2a-setup
python3 -m second_sight_lab p2a-run p2a-infer B1
python3 -m second_sight_lab p2a-run p2a-infer C1
python3 -m second_sight_lab p2a-run p2a-infer C2
python3 -m second_sight_lab p2a-run p2a-infer C3
python3 -m second_sight_lab p2a-run p2a-score
```

---

# P2-A run log

## Deviation PD1 (before C1–C3 inference and before any scoring): supervisor-ledger naming bug

**The bug.**
- `x4.supervise` names its run directories `*-x4-supervisor-*`, but `p2a.py`
  looked for `*-p2a-supervisor-*`.
- So the cumulative 60 min ledger read 0 s.
- And A4's peak-RSS lookup (`supervisor_rss`) would have found nothing, so A4
  would have failed for a reason unrelated to the candidates.

**Found** after `p2a-setup` (24.0 s) and `p2a-infer B1` (36.1 s), both clean
and authoritative from `87ea768`. Their own hard limits were the full 3,600 s
minus 0, so their effective limit was off by at most 24 s, and nothing was
lost.

**Fix.**
- `p2a.SUPERVISOR_EXPERIMENT = "x4-supervisor"`. The P2-A results directory
  holds only P2-A runs.
- A test now checks the ledger and the RSS lookup against supervisor records
  named as the real ones are.
- No scoring rule, setting or gate changed. No candidate had run, and nothing
  had been scored.

**Ledger after the fix:** 60.1 s used.

## Results (P2-DEV, 614 images; all runs authoritative from `fbf43ea`; scored once)

**Decision: PROCEED to P2-B (separate approval).**
- All three candidates pass A1–A4.
- The frozen "best" rule (largest A1 point estimate) selects **C3**. Its margin
  over C2 is 0.09 points, well inside the intervals, so C2 and C3 are
  effectively tied.
- This is evidence of better **recall of LVIS-annotated objects** at a fixed
  region budget. It does **not** establish proposal precision, exhaustive
  discovery, naming, behaviour on Second Sight's camera, or safety.

### Gates

Paired image-level bootstrap over 2,000 resamples. Holm at one-sided α 0.025.
All p = 1/2001, so the Holm order is by name.

| Candidate | A1: OOV recall U(C)+10 − B0 | A2: OOV recall C@10 − B1@10 | A3 | A4 (median, p95, peak RSS) | All |
|---|---|---|---|---|---|
| C1 FastSAM-s | **+18.2** (Holm LB +15.9; 95% +16.3 to +20.4) PASS | **+8.0** (Holm LB +5.8; +6.1 to +9.7) PASS | PASS | 0.325 s, 0.428 s, 1,367 MB: PASS | **PASS** |
| C2 YOLOE-26S-pf | **+19.8** (Holm LB +17.2; +17.6 to +22.2) PASS | **+8.6** (Holm LB +6.9; +7.1 to +10.2) PASS | PASS | 0.339 s, 0.498 s, 1,557 MB: PASS | **PASS** |
| C3 YOLO26s-objv1 | **+19.9** (Holm LB +17.6; +17.6 to +22.4) PASS | **+9.0** (Holm LB +7.3; +7.3 to +10.7) PASS | PASS | 0.187 s, 0.345 s, 1,362 MB: PASS | **PASS** |

### Recall of annotated objects (one-to-one, IoU ≥ 0.5)

| Arm @ budget | All 5,635 | Familiar 2,301 | **OOV 3,334** | OOV-strict 2,579 | OOV COCO-ambiguous 755 | OOV in O365\* 787 | OOV not in O365\* 2,547 | Household 220 | Small / medium / large |
|---|---|---|---|---|---|---|---|---|---|
| B0 live (≤ 10; mean 2.8 per image) | 13.7 | 28.5 | **3.5** | 1.0 | 12.1 | 1.8 | 4.0 | 0.5 | 3.4 / 18.0 / 48.1 |
| B1 YOLO11n low threshold @10 | 25.0 | 46.5 | **10.2** | 5.9 | 24.8 | 10.9 | 10.0 | 6.4 | 9.5 / 35.0 / 69.6 |
| B2 X4 YOLOE-26S, 96 prompts @10 | 26.9 | 46.5 | **13.4** | 9.6 | 26.2 | 16.0 | 12.6 | 25.9 | 11.1 / 37.9 / 70.7 |
| C1 @10 | 20.3 | 23.4 | **18.2** | 15.8 | 26.2 | 19.1 | 17.9 | 14.5 | 9.4 / 31.4 / 43.4 |
| C2 @10 | 27.7 | 40.7 | **18.8** | 15.5 | 30.1 | 29.6 | 15.4 | 22.3 | 11.3 / 39.6 / 72.4 |
| C3 @10 | 29.1 | 43.5 | **19.2** | 15.9 | 30.5 | 30.9 | 15.5 | 31.4 | 12.5 / 42.2 / 72.0 |
| B1 / C1 / C2 / C3 @20 | 31.9 / 30.9 / 39.9 / 39.1 | 56.1 / 32.9 / 51.7 / 54.8 | 15.2 / 29.6 / 31.8 / 28.3 | | | | | | |
| B1 / C1 / C2 / C3 @50 | 39.8 / 48.4 / 54.0 / 50.6 | 65.3 / 48.7 / 63.1 / 65.0 | 22.3 / 48.1 / 47.6 / 40.6 | | | | | | |
| U(B1)+10 (control) | 28.4 | 51.5 | **12.4** | 7.9 | 28.1 | 15.2 | 11.6 | 10.0 | |
| U(C1)+10 / U(C2)+10 / U(C3)+10 | 27.9 / 33.1 / 34.4 | 36.9 / 47.3 / 50.5 | **21.7 / 23.3 / 23.4** | 17.8 / 19.3 / 19.9 | | | | 18.2 / 26.4 / 42.3 | |

\* The Objects365 split uses normalised exact name or synonym matching (P2-A.1
(6)). It **under-counts** Objects365 coverage: plurals and variants such as
"Sneakers", "Glasses" and "Street Lights" are missed. Treat it as approximate.

**Sensitivity (any-match @10, OOV):**

| Arm | OOV recall |
|---|---|
| B0 | 4.1 |
| B1 | 10.9 |
| B2 | 14.3 |
| C1 | 19.0 |
| C2 | 19.8 |
| C3 | 20.3 |

The ordering is the same as under one-to-one matching.

### Regions and duplicates (top 10 per image; descriptive)

| Arm | Regions available (mean, of top 50 stored) | Top-10 pairs with IoU > 0.5 | Objects hit by ≥ 2 top-10 regions | Top-10 regions > half the image | Top-10 regions overlapping an annotated object (lower bound only, **not precision**) | Mask recall @10 |
|---|---|---|---|---|---|---|
| B0 | 2.8 | 20 | 10 | 111 | 781 / 1,715 | — |
| B1 | 42.1 | 1,474 | 296 | 265 | 1,752 / 6,022 | — |
| B2 | 45.7 | 862 | 234 | 267 | 1,754 / 6,113 | — |
| C1 | 50.0 | 99 | 28 | 184 | 1,167 / 6,140 | 20.5% |
| C2 | 49.9 | 517 | 130 | **589** | 1,696 / 6,140 | 26.5% |
| C3 | 42.4 | 815 | 215 | 222 | 1,866 / 5,999 | 28.2% |

### Reading (fixed by the plan; not a runtime or safety claim)

1. **The candidates do not just lower the threshold.**
   - At the same budget of 10, each candidate finds 8–9 points more non-COCO
     annotated objects than YOLO11n with labels ignored and a low threshold
     (A2).
   - Each also beats the existing X4 YOLOE-26S cache (B2: 13.4%).
   - Adding YOLO11n's own low-threshold regions to the live claims, U(B1)+10,
     reaches only 12.4%, against 21.7–23.4% for the candidates' unions.
2. **The size of A1 is partly a budget effect.** B0 emits only 2.8 regions per
   image, while a union adds up to 10. A2 and U(B1) are the fair comparisons:
   **+8 to +9 points at an equal budget, and +9 to +11 points over the
   low-threshold union.**
3. **The candidates differ in kind.**
   - **C1 FastSAM:** the only arm with high recall on parts and untaxonomised
     things (wheels, poles, socks, headlights, jeans; post hoc). It has the
     fewest duplicates, but it loses familiar objects at equal budget
     (familiar 23.4% against 46.5%).
   - **C2 YOLOE-pf:** emits the most frame-sized regions (589).
   - **C3 Objects365:** strongest where Objects365 has the concept (shoes,
     ski boots, streetlights, cabinets; post hoc), and fastest.
   - On objects outside both taxonomies, all three are close: 15.4–17.9%
     at 10.
4. **Recall remains low in absolute terms.** At budget 10 the best non-COCO
   recall is 19%, and 12.5% for small objects. Most annotated objects are
   still not found.
5. **Precision is unknown.** Regions not overlapping an annotation are
   unverifiable, not false. LVIS cannot tell real unannotated objects from
   background (X2a).

### Resources and validity

| Item | Value |
|---|---|
| Wall time (supervised, cumulative) | 883.3 s: setup 24.0, B1 36.1, C1 302.4, C2 309.5, C3 205.3, score 6.0 (cap 3,600 s). CPU time was not measured separately |
| Peak RSS | 1,557 MB (C2), so ≤ 3 GB; minimum free memory 85% (floor 20%) |
| Downloads | 93,470,867 B (cap 150 MB) |
| Disk | P2-A models, caches and results 103.5 MB |
| P2-TEST | Sealed. 6 access-log entries, all `development` / `p2a-p2dev`. No P2-TEST id in any cache or ground-truth file; B2 read P2-DEV keys only |
| X4 holdout | Untouched. Every id is X4 DEV |
| Deviations | PD1 (ledger naming; fixed before candidates and scoring). The protocol document was empty in `7bf8987` and written in full in `87ea768` before any inference. The per-category table is post hoc |
| Evidence | `research_evidence/ss-perception-002/p2a-v1/` (65 files, tar.xz `f8a6364af519322077fb0fc908537516fbcaa7beb869dce5df278b61d4a3cd00`) |
