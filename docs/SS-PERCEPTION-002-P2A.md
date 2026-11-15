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
