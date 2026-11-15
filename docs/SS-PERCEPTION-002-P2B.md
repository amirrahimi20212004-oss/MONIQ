# SS-PERCEPTION-002 P2-B: human-verified discovery precision (protocol for approval)

Status: **protocol only. Not approved. Nothing executed.**
- No image, annotation, inference or download.
- The only actions were read-only checks of P2-A, HEAD requests on image
  sources, and a sample-size simulation on the already-used P2-DEV
  annotations (`p2b/statistical-analysis-plan.md` §6).

Companion documents (`docs/p2b/`):

| Document | Contents |
|---|---|
| `annotation-handbook.md` | object definition, every edge case, the two-phase blind workflow |
| `sampling-and-independence.md` | data source, sampling rule, licence, overlap with earlier work |
| `statistical-analysis-plan.md` | endpoints, matching, intervals, Holm, power, disagreement handling |
| `budget.md` | hours, cost options, calendar |
| `reproducibility-and-integrity.md` | hashes, lock points, blinding, access control |
| `approval-checklist.md` | every yes or no needed before anything runs |

**Preserved.**
- P2-A as committed (`7bf8987`, `87ea768`, `fbf43ea`, `07c613d`). All 6 run
  manifests verify, all 4 arm caches are present, and the `p2a-v1` archive
  checksums pass.
- P2-TEST is sealed: all 6 P2-A access-log entries are DEV.
- The X4 holdout is sealed (`calibration_record()` refuses).
- E3 is blocked, and production is unchanged. P2-B uses neither P2-DEV,
  P2-TEST nor any X4 image.

---

## 1. What P2-B will and will not establish

**It will establish,** on 80 independent public photographs with exhaustive
human annotation by two independent annotators and adjudication:
1. The share of each arm's top-10 regions that are distinct genuine physical
   objects (**region precision**), and how the rest divide among duplicates,
   object parts, groups, background or stuff, texture, reflections or
   shadows, depicted objects (screens, pictures), poorly fitted boxes and
   unresolvable cases.
2. How many genuine objects each candidate adds beyond YOLO11n's live output,
   and whether those additions are more often real than what low-threshold
   YOLO11n adds (**the added-region yield**).
3. Object-level recall against exhaustive human ground truth (the denominator
   P2-A lacked), by size and by type (COCO-familiar, household, other).
4. The precision–recall trade-off from 1 to 10 regions per image.

**It cannot establish:**
- performance on Second Sight's camera, homes, motion or lighting (these are
  still photographs);
- naming or identity accuracy (no labels are used for regions);
- tracking or identity stability;
- anything about speech or user benefit;
- safety for navigation.

It also cannot reliably rank C2 against C3: their expected difference (1–2
points) is below what 80 images can resolve (SAP §6). Any statement would be
"tied".

## 2. Central question and primary endpoints

> Do discovery candidates add genuine physical objects beyond YOLO11n, and are
> their added regions more often real objects than simply lowering YOLO11n's
> threshold?

| ID | Primary endpoint (per candidate C ∈ {C1, C2, C3}) |
|---|---|
| **E1 added-region yield** | Y(C) = genuine objects newly found by U(C)+10 that B0 did not find ÷ regions U(C)+10 added beyond B0. Uses the adjudicated ground truth |
| **E2 discovery gain** | Recall(U(C)+10) − Recall(U(B1)+10) on the **Phase-1 consensus** objects (set before any proposal was seen) |

**Definitions.**
- **U(X)+10** is the frozen P2-A union: B0's live claims first, then X's
  regions in score order with IoU < 0.5 to every B0 claim, up to 10 added.
- **B1** is YOLO11n at a low threshold with labels ignored, the "just lower
  the threshold" control.

Secondary endpoints are in SAP §3:
- region precision of each arm's top 10 (strict and resolvable);
  *[SUPERSEDED by B.1.1 and B.2.5: the primary precision is the conservative
  precision (genuine ÷ all evaluated regions); "resolvable" is reported only
  as sensitivity (a).]*
- the duplicate, part, group, background, texture, reflection, depicted and
  poor-fit rates;
- recall at K = 1–10;
- recall by size and type;
- additional objects per image;
- the agreement statistics.

## 3. Decision criteria (frozen with approval; values chosen before any P2-B data)

Paired image-level bootstrap (2,000 resamples, seed 0). Holm across the 3
candidates for each gate (one-sided α = 0.025), as in P2-A.

| Gate | Criterion | Rationale |
|---|---|---|
| **PB0 validity** | (a) ≥ 72 of 80 images annotated by both annotators and adjudicated; (b) Phase-1 inter-annotator object F1 ≥ 0.75 (one-to-one, IoU ≥ 0.5); (c) Phase-2 category agreement Cohen's κ ≥ 0.60; (d) unresolvable ≤ 15% of each arm's reviewed regions | Without trustworthy ground truth nothing else is interpretable |
| **PB1 more reliable additions** | Y(C) − Y(B1): Holm lower bound > 0 | Additions must be more often real than low-threshold YOLO11n's |
| **PB2 more genuine objects** | E2: Holm lower bound > 0 | Discovery must beat lowering the threshold, on unbiased ground truth |
| **PB3 acceptable precision** | ~~Resolvable region precision~~ *[SUPERSEDED by B.1.1 / B.2.5: **conservative precision** = genuine ÷ all evaluated regions]* of C@10, each candidate: Holm lower bound ≥ **0.40** | At most 6 in 10 regions handed to a later identity stage may be non-objects. The P2-A proxy lower bound is 0.19–0.31 (SAP §6), so this is a real test, not a formality |
| **PB4 familiar retention** | Per image, familiar objects found by U(C)+10 ≥ by B0 (true by construction; checked), plus C@10 familiar recall reported against B1@10 | The union must never lose what YOLO11n found |

**Outcome.**

| Outcome | Condition |
|---|---|
| **INCONCLUSIVE** | PB0 fails. Report what is missing; no claim |
| **PASS** (candidate) | PB0 and PB1–PB4 |
| **FAIL** (candidate) | PB0 holds, and PB1, PB2 or PB3 fails |

- **Study result.** PASS if at least one candidate passes. FAIL if PB0
  holds and none does; the discovery-first route is then not supported at a
  10-region budget on this evidence.
- **No winner by a negligible difference.** A single preferred candidate is
  named only if its Y and E2 both beat every other passing candidate with
  Holm-adjusted paired intervals excluding 0. *[Clarified by B.2.4: the Holm
  family is always the fixed three pairs C1–C2, C1–C3 and C2–C3, two-sided
  α = 0.05, for each of Y and E2.]* Otherwise the passing set is
  reported as **tied**. Any choice among tied candidates (for example by
  latency) is an engineering decision, labelled non-evidential.
- **No thresholds or definitions change after any P2-B annotation or output
  exists.**

## 4. Data (summary; see `p2b/sampling-and-independence.md`)

- **The set.** 80 COCO **test2017** images, chosen by a frozen hash rule, plus
  5 pilot images for annotator training (excluded from analysis) and 10
  reserve images (replacements only for decode failure or exact duplicates,
  never for content).
- **Why test2017.** Public, CC BY / Flickr per-image licences. Its labels
  were never released, so no supervised model learned them. It was **never
  used in X1–X4 or P2-A**. It is fetchable one image at a time (about 16 MB in
  total) from the already-reachable COCO S3 source.
- **Fallback.** The 191 val2017 images outside LVIS are weaker: YOLO11n was
  scored on them in X1 and X3. **Alternative:** Open Images V7 validation
  (reachable; CC BY 2.0; needs a new metadata download).

## 5. Arms and settings (frozen from P2-A)

- **B1 and C1–C3:** exactly the P2-A predict settings (`imgsz` 640, conf
  0.001, class-agnostic NMS 0.7, `max_det` 300, top 50 stored, top 10
  evaluated) and the same pinned files and hashes.
- **B0:** on new images it must be re-run. YOLO11n at the live setting
  (conf > 0.55, `max_det` 10, NMS 0.7, `imgsz` 640), the same file as P2-A.
- **No setting is tuned on P2-B.**

Inference cost is about 95 images × about 1 s across all arms, under 5 min.

## 6. Workflow (summary; see the handbook)

1. **Freeze.** Commit the selected image ids and their SHA-256 before anyone
   sees an image.
2. **Phase 1 (blind, independent).**
   - Two annotators separately mark every distinct physical object in every
     image.
   - They see no model output, and not each other's work.
   - Each annotator's file is hashed and committed (**lock 1**).
3. **Adjudication 1.** A third person (or the owner, if not an annotator)
   resolves Phase-1 disagreements by fixed rules. The consensus ground truth
   is committed (**lock 2**).
4. **Inference.** Only after lock 2. The proposals are produced and pooled
   across arms; near-identical regions (IoU ≥ 0.9) are merged for display;
   arm identity is stripped; the order is randomised (seed 0). The key file is
   committed as a hash only.
5. **Phase 2 (blind to arm).**
   - Proposals matching a consensus object (IoU ≥ 0.5) are resolved by script.
   - Both annotators independently classify each unmatched pooled region into
     the handbook categories, including "missed whole object".
   - Locked (**lock 3**).
6. **Adjudication 2.** Then the arm key is revealed, and one scoring run is
   made.

## 7. Cost and time (summary; see `p2b/budget.md`)

| Item | Estimate |
|---|---|
| Annotation | about **36 person-hours** in total: 2 × 16 h, plus about 4 h of adjudication |
| Cost | **$0** with two volunteer annotators (for example the owner plus one other person). About **£420–£480** if both annotators are paid (2 × 16 h × £13–£15 per hour [unverified wage]). About **£210–£240** with one paid annotator and the owner as the other |
| Calendar | about 2–4 weeks, dominated by annotation |
| Compute and downloads | under 10 min of CPU; about 17 MB (80 + 15 images and the 1.1 MB image-info file); $0 |

## 8. What would justify continuing

**Continue to a lab-only discovery shadow mode** (design in §9) only if
P2-B passes, meaning a candidate:
- passes PB0–PB4;
- adds genuine objects beyond both YOLO11n and its low-threshold control;
- has ~~resolvable~~ conservative region precision *[SUPERSEDED wording; see
  B.2.5]* whose lower bound is at least 40%.

**Even then,** the next test must be on Second Sight's own recordings, with
independent annotation (SS-D1-style, private data local only), before any
runtime proposal.

**If P2-B fails,** the P2-A recall gain is mostly unreliable regions. The
discovery-first route stops at this budget. Any next experiment would have to
be a newly approved design (for example region verification, or a different
budget), not a re-analysis.

## 9. Future architecture (proposal only; not authorised)

```
camera → YOLO11n (unchanged) → + discovery regions (lab log only)
       → temporary region IDs (geometry hypotheses; never inherit names on re-association)
       → evidence-based identification (VERIFIED only via an independently evaluated verifier)
       → GENERIC / UNKNOWN otherwise → speech gate: unverified regions never spoken
```

Constraints:
- no production change;
- no speech from unverified proposals;
- no navigation;
- no automatic name inheritance across track re-association;
- no private recording to any external service.

---

# Amendment P2-B.1 (2026-11-15): conditional preparation approval; frozen definitions; tool and scorer built

**Approval scope.** The owner approved **tool preparation and synthetic
testing only**. Approved now:
- the 80 COCO test2017 images, **provisionally**;
- the PB0 thresholds, retained: completion ≥ 72 of 80, F1 ≥ 0.75,
  κ ≥ 0.60, unresolvable ≤ 15%.

**Not approved:**
- image download;
- P2-B inference;
- human annotation;
- paid annotation;
- any access to P2-TEST or the X4 holdout.

This amendment changes no gate value. It **tightens** the precision
definition and fixes the exact statistics.

## B.1.1 Precision denominator (frozen; supersedes "resolvable precision" for PB3)

- **Every evaluated region is accounted for:** each of the top 10 of B1 and
  C1–C3, each B0 claim, and each union-added region gets exactly one status:
  `genuine`, `duplicate`, `ambiguous_object`, `poor_fit`, `part`, `group`,
  `background_stuff`, `texture`, `reflection_shadow`, `depicted`,
  `ambiguous` or `unresolvable` (`p2b.region_statuses`).
- **Primary (conservative) precision** = genuine ÷ **all** evaluated regions.
  Duplicates, parts, background, shadows, reflections, depicted, ambiguous
  and unresolvable regions all stay in the denominator.
- **Sensitivity analyses, reported:**
  - (a) unresolvable removed from the denominator;
  - (b) unresolvable counted as genuine (an upper bound).
- **Reported counts per arm:**
  - confirmed distinct objects (`genuine`);
  - duplicates;
  - part-only;
  - background, stuff and other non-objects (`background_stuff`, `texture`,
    `reflection_shadow`, `depicted`, `group`, `poor_fit`);
  - ambiguous;
  - unresolvable.
- **PB3** applies to **each candidate separately**: the conservative
  precision of C@10, with Holm over the 3 candidates, needs a lower bound
  ≥ 0.40. There is no pooled result.
- **Y (E1)** uses the same conservative denominator: all added regions.
  Sensitivity: unresolvable added regions excluded.
- All intervals are paired image-level (2,000 resamples, seed 0).

## B.1.2 Agreement statistics

F1 and κ are defined exactly in `docs/p2b/blinding-and-adjudication.md`:
- **Object F1:** one-to-one greedy at IoU ≥ 0.5, all marked objects,
  F1 = 2M ÷ (n_A + n_B). Class agreement is reported, not gated.
- **κ:** unweighted Cohen's κ over the 10 Phase-2 categories, on items
  labelled by both annotators before adjudication 2.
- **Disagreements** go to the separate adjudicator J. An annotator never
  adjudicates their own disagreements.

## B.1.3 Dataset documentation required at lock L-sel (before any annotation or inference)

| Item | How |
|---|---|
| Exact image ids and SHA-256 | They **cannot be listed yet**: the rule needs `image_info_test2017.zip` (1.14 MB), and downloading is not approved. At L-sel the manifest records, for 5 pilot, 80 study and 10 reserve images: id, file name, size, SHA-256, S3 ETag (MD5 cross-check) and licence id |
| Selection rule | Sort test2017 ids by SHA-256(`"ss-perception-002-p2b-v1:<id>"`). Ids 1–5 are pilot, 6–85 study, 86–95 reserve. Replacement only for a decode failure or an identical SHA-256. No content-based exclusion (`p2b.select_images`, tested) |
| Previous splits | `p2b.previous_image_sets()` loads the ids and SHA-256 of all 5,000 val2017 images from the committed X1 archive. Every earlier experiment's images (X1, X2a, X3, X4 DEV and HOLDOUT, P2-DEV, P2-TEST) are subsets of val2017 by construction, so this covers them **without listing or opening any sealed split**. `p2b.independence_problems()` rejects any id or content overlap (tested) |
| Licence and provenance | Flickr images under per-image licences listed in `image_info_test2017.json`; COCO terms of use. Images are **never redistributed**; only ids, hashes and annotations are committed |
| Limitation | Experimental independence (never used by us, labels never public) does **not** establish that no pretrained component saw these images during web-scale, label-free pre-training |

## B.1.4 Built and tested (synthetic only)

| Deliverable | Where | Tested by |
|---|---|---|
| Offline annotation tool (Phase 1 and Phase 2), CSP `default-src 'none'`, local SHA-256 check | `tools/p2b_annotator.html` | Browser end-to-end on synthetic images (`tests/e2e/run_p2b_annotator_e2e.py`): 13 checks, including **0 network requests** and tampered-image rejection; static offline and vocabulary tests |
| Data schema | `docs/p2b/annotation-schema.md`, `p2b.validate_*` | `tests/test_lab_p2b.py` |
| Blinding and adjudication workflow | `docs/p2b/blinding-and-adjudication.md`, `p2b.pool_regions`, `phase1_disputes`, `build_gt_p1`, `adjudicate_phase2`, `build_gt_adj`, locks | `tests/test_lab_p2b.py` |
| Matching and scoring, Holm and the no-winner rule (reusing `p2a` unchanged) | `p2b.region_statuses`, `p2b.score` | `tests/test_lab_p2b.py` |
| Synthetic world and demonstration | `second_sight_lab/p2b_synthetic.py`, `tools/p2b_demo.py`, `docs/p2b/demo/` | scorer recovers planted precision within ±0.04; PASS, FAIL and INCONCLUSIVE branches |
| Volunteer kit | `docs/p2b/volunteer-kit.md` | **Availability not verified** (owner action) |

**Execution guard.** `p2b.P2B_EXECUTION_APPROVED = False`, and
`require_execution()` refuses. The modules contain no network, download,
subprocess or model code (tested). No CLI command was added.

**Bug found and fixed during testing.** In the tool, a later tampered copy
of an already-verified image overwrote its verified status. A mismatching
file is now rejected without revoking verified bytes. Only verified bytes are
ever displayed.

## B.1.5 Final cost and calendar (unchanged design)

| Item | Estimate |
|---|---|
| Annotation | about 36–37 person-hours (A and B about 16 h each, J about 5 h) |
| Cost | **$0 with three volunteers** (A, B, J). No paid annotation approved; paid quotes not requested |
| Compute and downloads | under 10 min of CPU; about 17 MB of downloads (cap 50 MB); $0 |
| Calendar | about 2–4 weeks once volunteers are confirmed: 1 day for selection, 1–2 for the pilot, 1–2 weeks for Phase 1, about 1 week for adjudication, inference, Phase 2 and scoring |
| 60-image alternative | consequences in `docs/p2b/volunteer-kit.md`. Not recommended |


# Amendment P2-B.2 (2026-11-15): audit fixes D1–D7 (preparation only)

The audit of commit `5174350` found seven defects. This amendment fixes them
in code, documents and synthetic tests. **No gate value, threshold, sample
size or arm changes.** Nothing was decided from synthetic outcomes. P2-B
execution remains unapproved (`P2B_EXECUTION_APPROVED = False`).

## B.2.1 D1: the lock sequence is enforced, not documented only

- `p2b.LOCK_FILES` fixes the files of each stage:
  - L0 protocol;
  - L-sel manifest and participants;
  - L1 both Phase-1 exports;
  - L2 adjudication 1 and GT-P1;
  - L-inf review, key and proposals;
  - L3 both Phase-2 exports;
  - L4 adjudication 2 and GT-ADJ;
  - L5 result.
- `check_locks` requires each stage once, in order, with its required files.
  No file may be locked twice. Every locked file must be supplied, and its
  SHA-256 must equal the record; otherwise the stage is invalidated and
  execution stops.
- `pool_regions` (and any future inference entry point) requires L0 → L2.
  `score` requires L0 → L4.
- Inputs are parsed from the locked bytes. GT-P1, the review pool, the key
  and GT-ADJ are **recomputed** from the locked exports and decisions, and
  must equal the locked copies. A tampered file is caught even if its lock
  hash is rewritten.

## B.2.2 D2: below-top-10 union regions

- The union may take regions from ranks 11–50 of a candidate.
- `score` recomputes the pool and refuses any omitted, duplicated or
  wrongly-ranked key entry.
- `_score_core` checks that every union-added region traces to its exact
  source rank, and reports `union_added_traced`.
- Tests use 50-region arms, with over 100 below-top-10 additions.

## B.2.3 D3: malformed exports

- `validate_export` returns structured errors (`path`, `error`) and fails
  closed on:
  - non-JSON;
  - wrong top-level type;
  - wrong field types;
  - missing or unexpected fields;
  - malformed arrays;
  - non-finite or boolean coordinates;
  - any internal exception.
- Scoring accepts only validated documents.

## B.2.4 D4: the no-winner rule uses all three comparisons

- The Holm family is always the fixed pairs C1–C2, C1–C3 and C2–C3, for each
  of Y and E2, at two-sided α = 0.05 (levels α/3, α/2, α).
- The family does not shrink to the pairs involving one candidate.
- PB0–PB4 and their Holm-over-candidates rule are unchanged.

## B.2.5 D5: the precision measure

- "Resolvable precision" in §2, §3, §8, SAP §3–§4 and the checklist is
  **superseded**. Those passages are marked inline; the historical text is
  kept.
- The PB3 measure is the B.1.1 **conservative precision**: genuine ÷ all
  evaluated regions, per candidate, with Holm lower bound ≥ 0.40.

## B.2.6 D6 and D7

**D6: identities.**
- There is a pseudonymous participant registry at L-sel.
- A, B and J must be distinct, registered for their role, and consistent
  across phases.
- Missing, duplicated, malformed or placeholder IDs are refused, as are
  personal-data fields.
- The tool refuses to export without a valid ID.

**D7: empty cases.**
- Images with no objects or no proposals are scored. They add no regions
  and no recall credit.
- A zero denominator gives an undefined metric (`null`), never 0 or 1.
- A `NaN` bootstrap value is treated as −∞ for lower-bound gates, so an
  undefined metric can only fail a gate.
- An arm with no regions cannot pass PB1 or PB3.

**Browser e2e.** 17 checks now pass, up from 13. The new checks cover:
- participant-ID refusal;
- active fetch, XHR, WebSocket, image and beacon attempts, all blocked by
  CSP with no response.
