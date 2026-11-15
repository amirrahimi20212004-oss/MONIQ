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
| **PB3 acceptable precision** | Resolvable region precision of C@10: Holm lower bound ≥ **0.40** | At most 6 in 10 regions handed to a later identity stage may be non-objects. The P2-A proxy lower bound is 0.19–0.31 (SAP §6), so this is a real test, not a formality |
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
  Holm-adjusted paired intervals excluding 0. Otherwise the passing set is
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
- has resolvable region precision whose lower bound is at least 40%.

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
