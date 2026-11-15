# SS-PERCEPTION-002 P2-B single-observer exploratory pilot (protocol v1)

**Amendment P2-B.3 (2026-11-15).** This is a **separate, separately versioned**
document. It adds an exploratory pilot and changes **nothing** in the formal
P2-B study:

- The formal protocol is `docs/SS-PERCEPTION-002-P2B.md` with amendments
  P2-B.1 and P2-B.2, plus `docs/p2b/`.
- Its scorer is `second_sight_lab/p2b.py` and its tool is
  `tools/p2b_annotator.html`.
- The formal study's gates (PB0–PB4), sample, roles and acceptance criteria
  remain exactly as approved at commits `5174350` and `08e10f2`. They are
  **not evaluated** by this pilot.

**Status.**
- Preparation: synthetic-only build and tests are approved and done.
- Real-data execution is **not approved**: `PILOT_EXECUTION_APPROVED = False`.
- Each of the following needs its own later approval:
  - downloading COCO test2017 metadata and images;
  - inference on real images;
  - annotation.

---

## 1. Purpose and what the pilot cannot establish

**Purpose.** Obtain preliminary, descriptive evidence on whether the extra
regions proposed by the discovery models correspond to genuine physical
objects, using one person's careful observations.

**This is not the formal P2-B study.** It must not be reported as:

- independent inter-annotator agreement (there is one observer);
- independent human-confirmed precision (no second annotator, no
  adjudicator);
- statistically validated superiority of any model (no test is run);
- real-world safety;
- performance on Second Sight's own camera (the images are COCO photographs);
- satisfaction of the P2-B acceptance gates.

Every result file and report carries the label: *"EXPLORATORY SINGLE-OBSERVER
PILOT – NOT THE P2-B STUDY. Formal P2-B gates were not evaluated."*

## 2. Roles

| Role | Who | Rules |
|---|---|---|
| **Observer (O)** | The project owner, under a pseudonymous ID (`P2B-` plus 6 characters) | Annotates Part 1 and Part 2 alone. Has not seen model outputs for the pilot images. Uses no AI tools while annotating |
| **Operator** | The assistant | Selects images, runs inference after the Phase-1 lock, pools and scores. **Never annotates or judges** |

The ID-to-person mapping is kept outside the repository. Registry:
`p2b-pilot-observer-v1`, with exactly one observer and role `O`.

## 3. Arms and settings (unchanged from P2-A and P2-B)

- B0: YOLO11n at the live setting.
- B1: YOLO11n at a low threshold, labels ignored.
- C1: FastSAM-s.
- C2: YOLOE-26S prompt-free.
- C3: YOLO26s Objects365.

The frozen P2-A configurations and proposal budgets apply: top 10 per arm,
plus union additions to B0 that can come from below the top 10. **Nothing is
tuned on the observer's annotations.**

## 4. Images

- **Selection.** A hash ordering of COCO test2017 with salt
  `ss-perception-002-p2b-pilot-v1`, **excluding all 95 images of the formal
  P2-B selection**. The formal rule is unchanged, and its images stay unseen.
  - 5 practice images (excluded from analysis), 80 study images and 10
    reserve images.
  - Function: `p2b_pilot.select_images`.
- **Independence.** The pilot images are checked against all 5,000 val2017
  ids and hashes, which covers every earlier experiment, and against the
  formal selection (`independence_problems`).
- **Downloads** (not yet approved): `image_info_test2017.zip` and about 95
  images, about 17 MB. Nothing else.

## 5. The two phases and how they are kept apart

### Part 1: independent observation (no model output exists yet)

- **What the observer receives:** only the offline tool
  (`tools/p2b_pilot_annotator.html`), the photos and the study file
  (manifest).
- **What the observer does, for every photo:**
  - draws a box around every visible physical object;
  - chooses its type: a common (COCO) object, a household item, something
    else by name, or "I can't tell what it is";
  - ticks *partly hidden*, *cut off*, *not sure it is a separate object*
    (ambiguous) or *a group*;
  - says where the photo was taken;
  - presses **"I have marked every object"** to confirm completion.
- **Hidden repeats.** 88 photos are shown: the 80 study images plus **8 hidden
  repeats**.
  - The repeats are chosen by hash from the first 60 and shown at least 20
    photos after the first viewing.
  - Only the first viewing counts. The repeats measure self-consistency.
  - Photo identity numbers are never displayed.
- **Lock P1.** The export and GT-O1 are hashed and committed. GT-O1 is the
  observer's own first-viewing marks on every image confirmed complete.
  - Inference is refused in code before P1: `pool_regions` requires P1.
  - From then on, any change to the export or to GT-O1 invalidates the
    stage. GT-O1 is recomputed from the locked export at scoring.

### Gap

**At least 48 hours** separate the Phase-1 lock from the start of Phase 2.
Enforcement:
- The box list carries `not_before` = P1 + 48 h, and the tool refuses to open
  it earlier.
- The Phase-2 export records `started_at`, and the scorer refuses a start
  earlier than P1 + 48 h or earlier than the release of the box list.
- These are self-reported clocks. The Git commit times of P1 and P-inf are
  the independent record.

### Part 2: blinded proposal assessment

- **Pooling.** Pooling is exactly as in the formal P2-B:
  - every top-10 region of B1 and C1–C3, every union-added region and every
    B0 claim;
  - regions matching a Phase-1 object at IoU ≥ 0.5 are credited by rule;
  - the rest are merged at IoU ≥ 0.9, given random IDs and shuffled across
    all images.
- **Hidden repeats.** 5% of items are repeated with fresh IDs, at least 50
  positions apart.
- **Blinding.**
  - Each item carries only a random ID, the image and a box: **no model name,
    confidence, score or rank.**
  - The tool refuses a box list containing any other field.
  - The key that links items to models is locked at P-inf **as a hash only**
    and is not given to the observer.
- **The observer's question:** what is inside the orange box?

  | Plain-language answer | Category |
  |---|---|
  | A real object I had not marked | `missed_object` (the box is the region's box unless the observer draws a tighter one) |
  | A real object, but the box fits it badly | `poor_fit` |
  | Only part of an object | `part` |
  | Several objects together | `group` |
  | Background or a surface | `background_stuff` |
  | A pattern or texture | `texture` |
  | A reflection or a shadow | `reflection_shadow` |
  | On a screen, poster or photo | `depicted` |
  | Could be an object or not | `ambiguous` |
  | I can't tell | `unresolvable` |

  "Duplicate" is decided by rule: a region on an object already claimed by a
  higher-ranked region of the same model. A region on a Phase-1 object is
  never shown, because it is credited automatically.
- **Lock P2.** The Phase-2 export and GT-O2 are hashed and committed.
  - GT-O2 is GT-O1, unchanged, plus the objects judged genuine in Phase 2.
  - The scorer refuses any GT-O2 that drops or edits a Phase-1 object, even
    if re-hashed. **Phase 2 can only add; it can never alter Phase 1.**

### Lock sequence

`P0` protocol and pre-registered analysis → `P-sel` manifest and observer
registry → `P1` Phase-1 export and GT-O1 → `P-inf` box list, sealed key and
proposals → `P2` Phase-2 export and GT-O2 → `P3` result.

The scorer refuses unless every condition holds:
- each stage appears once, in order, in non-decreasing time;
- each stage includes its required files;
- no file is locked twice;
- every locked file is supplied with bytes matching its SHA-256.

It also recomputes GT-O1, the pool (with repeats) and GT-O2 from the locked
files, and refuses any difference.

## 6. Pre-registered analysis (fixed at P0, before any image is downloaded)

All results are **descriptive** and use only completed images.

1. **Objects marked (GT-O1)** and **proposals judged genuine (Phase-2
   additions)** are reported **separately**, never as one ground truth.
2. **Region precision, per arm.** Conservative precision = genuine ÷ all
   evaluated regions. Sensitivities: (a) unresolvable excluded; (b)
   unresolvable counted as genuine.
   - Statuses use the frozen formal rules (`p2b.region_statuses`) against
     GT-O2.
   - Genuine regions are split into those matching a Phase-1-marked object
     and those genuine only by a Phase-2 judgement.
   - Unlabelled items stay in the denominator as unresolvable.
3. **Added-region yield, per candidate and B1:** new genuine objects ÷
   regions added to B0.
4. **Recall of Phase-1-marked objects:** by B0 and by each union U(X)+10.
   This is the primary recall measure, because it uses only objects marked
   before any proposal was seen.
5. **Uncertainty.**
   - 95% image-level percentile bootstrap intervals: 2,000 resamples, seed 0.
   - They describe sampling variation over these images **given one
     observer's judgements** and **exclude observer error**.
   - A zero denominator gives "undefined", never 0 or 1.
   - Differences between models are described, **not tested**: no
     p-values, no Holm correction, no winner.
6. **Self-consistency, reported separately and never as agreement.**
   - Phase 1: object F1 between the first and repeat viewing of the 8 repeat
     images.
   - Phase 2: the share of the same category, and of the same
     object-vs-not, between original and repeat judgements.
7. **Pre-registered warning signs.** These are **descriptive only, not
   gates**. Nothing passes or fails on them, and they do not decide anything.

   | Sign | Raised when |
   |---|---|
   | W1 | every candidate's conservative precision is below 0.25 |
   | W2 | no candidate union finds more Phase-1-marked objects than U(B1) |
   | W3 | no candidate's added-region yield exceeds B1's |
   | W4 | more than 25% of reviewed regions are ambiguous, unresolvable or unlabelled |
   | W5 | Phase-1 repeat F1 below 0.75, or Phase-2 repeat agreement below 70% |
   | W6 | fewer than 72 of 80 study images confirmed complete |

   Their use: to help decide whether running the formal two-annotator P2-B
   is worthwhile, together with everything else in the report.

No definition, threshold or analysis changes after any pilot image is
downloaded.

## 7. Limitations (to be repeated in the report)

- **One observer.** Misses and mistakes cannot be estimated.
  Self-consistency is not accuracy.
- **Owner bias.** The observer is the project owner, who knows the
  hypotheses. Blinding to model identity reduces this bias but does not
  remove it.
- **Prompted recognition.** Proposals can remind the observer of objects
  missed in Phase 1. This is why recall uses GT-O1 only.
- **Weak hidden repeats.**
  - A careful observer might recognise a repeated photo.
  - The study file lists the presentation order, and the observer agrees not
    to inspect it.
- **Self-reported clocks.** The 48-hour gap relies on clocks; Git commit
  times are the independent record.
- **Generalisation.** 80 COCO photographs are not Second Sight's camera,
  lighting or homes.

## 8. Time estimate for the observer (updated)

| Task | Estimate |
|---|---|
| Reading the guide, plus 5 practice photos | about 1–1.5 h |
| Part 1: 88 photos (80 plus 8 repeats) × about 9 min | **about 13 h (range 9–20 h)** |
| 48-hour pause | — |
| Part 2: about 1,260–1,680 boxes (15–20 per image, plus 5% repeats) × 5–10 s | **about 2–4.5 h** |
| **Total** | **about 16–19 h (range 12–26 h)** |

- The synthetic demonstration pooled 1,182 regions plus 60 repeats. The real
  count is known only after inference.
- Suggested pace: sessions of 60–90 minutes, about 8–10 photos each in Part 1.
  That is about 10–12 sessions, or 2–3 weeks.
- The tool saves automatically and can be closed at any time.

## 9. Built and tested (synthetic only)

| Deliverable | Where | Tested by |
|---|---|---|
| Pilot scorer: separate schemas (`p2b-pilot-*-v1`), locks with times, the 48-hour gap, pooling with hidden repeats, GT-O1/GT-O2, descriptive results, self-consistency, warning signs | `second_sight_lab/p2b_pilot.py` | `tests/test_lab_p2b_pilot.py` |
| Synthetic world and pipeline | `second_sight_lab/p2b_pilot_synthetic.py` | same |
| Offline observer tool: large text, zoom, step-by-step instructions, progress, plain-language categories, autosave and recovery | `tools/p2b_pilot_annotator.html` | Browser end-to-end test, `tests/e2e/run_p2b_pilot_e2e.py`, on synthetic images |
| Demonstration | `tools/p2b_pilot_demo.py` → `docs/p2b-pilot/demo/` | — |
| Observer guide | `docs/p2b-pilot/observer-guide.md` | — |

The formal P2-B module, tool, tests and documents are unchanged. Pilot and
formal files are mutually rejected by each other's validators (tested).

## 10. Next approvals required (none granted)

1. Download the COCO test2017 image list and about 95 pilot images (about
   17 MB), and lock P-sel.
2. Begin Part 1 (practice, then study).
3. Run inference after the P1 lock, then pool and lock P-inf.
4. Begin Part 2, no earlier than 48 h after P1.
5. Score and report: P3.
