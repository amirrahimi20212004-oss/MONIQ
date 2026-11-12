# SS-PERCEPTION-002: object discovery before identification (research plan)

Status: **research plan. Not approved to execute.**
- No model was downloaded, and no inference or annotation was run.
- The only executions were HEAD requests for asset sizes, reading the pinned
  Ultralytics source and docs, and metadata counts from LVIS ground truth.

**Preserved:**
- X4 stays NOT PROMISING, with its holdout sealed (`calibration-v1.json`
  refuses every holdout stage) and its thresholds, prompts and failed gates
  unchanged.
- X1, X2a, X3 and X4 evidence, and every research branch.
- E3's `LINUX_AMENDMENT_APPROVED = False`.
- No production runtime change.

The system is experimental and is not validated for navigation or mobility
safety. Nothing here changes that.

Evidence labels: [measured], [observed], [published], [unverified],
[hypothesis].

---

## 1. What our experiments have established (Stage 1)

Each claim is limited to what was measured, and on what data.

### 1.1 Missed physical objects

| Finding | Evidence | Limits |
|---|---|---|
| YOLO11n at the live setting misses most annotated objects | [measured] COCO val2017 recall 35.1% (small 9.1%) for the 27 indoor classes (X3 A0); LVIS-annotated familiar objects 22.8% detected (X2a); DEV 24.5% (X4) | Photographs, per frame, 80 classes; not the wearable camera |
| A larger closed-set detector recovers only part of this | [measured] YOLO11s / YOLO26s gain +5.0 / +6.0 recall points at matched precision; about 58% of objects are still missed (X3) | COCO only; the X3 caches beyond YOLO11n's live claims are lost |
| **Not measured** | Class-agnostic recall: how many physical objects *any* region proposer finds, regardless of label | — |

### 1.2 Unfamiliar objects

| Finding | Evidence | Limits |
|---|---|---|
| YOLO11n says nothing about almost all annotated household non-COCO objects | [measured] 96.4% of 1,955 silent; none confirmed wrongly named (X2a) | Only the 9 listed items; 76% small |
| Text-prompted YOLOE-26S can name some, but not reliably enough | [measured] DEV recall 13.1% at 0.25, with a verified-correct share of 20.1%; no threshold reached YOLO11n's 38.6% share with ≥ 30 resolved (X4: NOT PROMISING at DEV) | 96 fixed prompts, one model; X4 holdout not opened |
| **Not measured** | Whether unfamiliar objects are *located* by any model independent of naming. X4 scored named claims only, and X2a only YOLO11n's live claims | — |

### 1.3 Confidently incorrect categories

| Finding | Evidence | Limits |
|---|---|---|
| On Second Sight's own S1 recording, most announcements were wrong | [measured] 20 of 23 S1 announcements visually incorrect; 19 of the 20 had the same ≥ 3 strong (> 0.55) support as correct ones (SS-004 E1, SS-005) | **The verdicts were the assistant's own visual judgements, not independent annotation**; one recording |
| On COCO, confident confusions are a small share | [measured] the CONFUSION share is 1.4% of live claims (X1, X3) | COCO's own vocabulary only |
| More claims bring more absolute confident errors | [measured] at score ≥ 0.75, CONFUSION rose from 24 to 40–47 with the s models (X3 post hoc) | Post hoc; COCO |
| **Not established** | The real rate of confident wrong names on unfamiliar objects. X2a bounds it only between 0.06% and 1.55% of claims (INCONCLUSIVE) | — |

### 1.4 Incomplete ground truth (the dominant measurement problem)

| Finding | Evidence |
|---|---|
| COCO marks unannotated objects as background | [measured] COCO BACKGROUND false positives include objects LVIS identifies (X2a) |
| LVIS cannot confirm most errors | [measured] only 42.8% of COCO false positives resolvable (X2a); about 61% of named claims unresolved in both arms on X4 DEV |
| **Consequence** | **Precision and false-object rates cannot be measured on COCO or LVIS.** Recall of *annotated* objects can be measured, because annotated objects exist |

### 1.5 Tracking and physical identity

| Finding | Evidence | Limits |
|---|---|---|
| Geometry-only continuity can move a name between objects | [measured] SS-004 E2 B′ bt:116 carried an announced record from the toilet roll onto the phone, with no step below IoU 0.37 | One recording; the assistant's annotation |
| Admitting weak evidence destabilises labels | [measured] class flips on confirmed records rose from 1–3 (A) to 20–27 (B) (SS-004) | One recording |
| **Not measured** | IDF1, HOTA and ID switches against independent persistent-ID ground truth. No such video exists yet (SS-D1 is a draft) | — |

### 1.6 Detector confidence and correctness

| Finding | Evidence |
|---|---|
| Confidence separates right from wrong only moderately | [measured] AUROC 0.757, TP against CONFUSION (YOLO11n, X1). A CLIP verifier did worse (0.695; X1 NOT PROMISING) |
| Confidence does not protect speech on our own data | [measured] confident wrong announcements had the same support as correct ones (S1, as above) |
| Raising the threshold buys reliability with recall | [measured] X4 DEV: E1's familiar verified share rose from 28.7% (0.25) to 38.9% (0.79) while familiar recall fell from 33.4% to 15.1% |
| **Not established** | Calibration on the wearable camera; any verifier that is better than the detector's own score. E3 (VLM) is incomplete and blocked |

### 1.7 What this implies for the architecture

The evidence identifies **two separate bottlenecks**:
- **discovery:** objects are not located at all;
- **naming reliability:** located objects get wrong or unverifiable names.

Every experiment so far coupled them, because a detector must name an object
in order to report it. Lowering thresholds or widening the vocabulary
improves discovery only by emitting more names, which is exactly what
produced more confident errors (X3, SS-004 B, X4). **Decoupling them is a
reasonable hypothesis. It is not yet a finding.**

---

## 2. Object discovery candidates (Stage 2)

All facts come from the pinned `ultralytics==8.4.192` source, the Ultralytics
docs at `c0d37da`, and HEAD requests on 2026-11-12. The download sizes below
are exact; the speeds are from the docs, on unstated hardware.

| ID | Method | What it outputs | Asset (v8.4.0) | CPU speed | Licence | Fit |
|---|---|---|---|---|---|---|
| **B0** | YOLO11n live claims (current) | ≤ 10 named boxes, conf > 0.55 | archived (X1), no inference | — | AGPL-3.0 | baseline |
| **B1** | YOLO11n class-agnostic, low threshold | top-K boxes, labels ignored, class-agnostic NMS | `yolo11n.pt` 5,613,764 B (pinned in X3, `0ebbc80d…`) | about 60 ms per image [measured, X3 Codespace] | AGPL-3.0 | control: "is this just a lower threshold?" |
| **B2** | YOLOE-26S with the 96 X4 prompts, class-agnostic | top-K boxes from the **existing X4 DEV cache** | none (cache in `dev-v1`, hash-verified) | 0.223 s [measured, X4 DEV] | AGPL-3.0 | free; open-vocabulary objectness |
| **C1** | **FastSAM-s** "segment everything" | class-agnostic masks and boxes | `FastSAM-s.pt` 23,851,578 B | 58 ms per image [published] | AGPL-3.0 (Ultralytics distribution) [unverified for the original weights] | the cheapest true class-agnostic segmenter |
| **C2** | **YOLOE-26S-seg-pf** (prompt-free) | masks, with labels from a 4,585-name built-in vocabulary; labels **ignored** for discovery | `yoloe-26s-seg-pf.pt` 40,003,064 B, **replaced in place 2026-09-17** | +89% forward time at full vocabulary [published] | AGPL-3.0 | broad objectness from open-vocabulary training |
| **C3** | **YOLO26s-objv1-seg** (Objects365 v1, 365 classes) | masks, closed set but broad indoor vocabulary; labels ignored for discovery (recorded for later identity work) | `yolo26s-objv1-seg.pt` 24,002,461 B | similar to YOLO26s-seg [hypothesis] | AGPL-3.0 | exhaustively annotated training classes (Objects365) |
| (D) | MobileSAM / SAM 2.1-t "segment everything" | masks | 40.7 / 78.1 MB | **23.8 / 23.4 s per image** [published] | Apache-2.0 [unverified] | **too slow** for discovery on CPU (1,245 images ≈ 8 h). Possible later use: box-prompted mask refinement of a few proposals |
| (E) | SAM 3 concept segmentation | masks per text concept | not checked | — | [unverified] | prompted, so not class-agnostic; large; excluded |
| (F) | Classical proposals (Selective Search, EdgeBoxes) | boxes | needs `opencv-contrib` (not installed) | — | — | very low precision at small K [published widely]; excluded |
| (G) | Dedicated open-world proposers (OLN, GGN, CutLER) | boxes or masks | new frameworks (mmdet, detectron2) | — | various | a new dependency tree; excluded from the first experiment |

### 2.1 Expected problems (registered in advance) [hypothesis]

| Problem | B1 / B2 / C2 / C3 (YOLO-family heads) | C1 (FastSAM) |
|---|---|---|
| Small objects (58–61% of P2 objects are < 32² px) | Stride-8 minimum; poor below about 16 px | Masks at proto resolution; small parts merge into neighbours |
| Overlapping or occluded objects | NMS suppresses heavily overlapping instances | Adjacent objects merge into one region |
| Background regions | Few (trained on objects); prompt-free C2 may emit "wall" or "floor" | **Many:** walls, floors and table tops are segments. Proposal precision will suffer |
| Reflections, screens, pictures | Objects in mirrors, on TVs and on posters look physical | Same |
| Moving camera (later, video) | Per-frame jitter, motion blur, ID churn | Mask boundaries unstable between frames |
| Parts against wholes | A person and their jacket, a chair and its cushion | Over-segmentation into parts |

### 2.2 Integration without replacing the production detector

- **Shadow mode, lab only.** The proposer runs **beside** YOLO11n on recorded
  frames, and its regions go only to a lab log.
- **The union arm.** It keeps every YOLO11n live claim and adds up to K
  proposer regions that do not overlap any claim (IoU < 0.5). This measures
  what discovery **adds** to the current system.
- **The runtime detector, thresholds, tracker and speech stay exactly as they
  are** until a later, separately approved runtime proposal (SS-005 stage 6).

---

## 3. A pipeline that separates discovery from identity (Stage 3, design only)

```
frame ─► [1 Discover] region hypotheses (class-agnostic; never spoken)
           │  + YOLO11n named claims as before
           ▼
         [2 Object hypothesis] temporary ID per region (tracker on regions, not labels)
           │  state = PROPOSED → OBSERVED (seen on ≥ n frames)
           ▼
         [3 Recognise] candidate labels from one or more recognisers, kept as evidence
           ▼
         [4 Verify] a label is VERIFIED only by an evaluator whose error rate was
           │  measured on independent ground truth (none qualifies yet)
           ▼
         [5 Identity] VERIFIED(label) | GENERIC("an object") | UNKNOWN
           ▼
         [6 Memory] stores observations and evidence, never just a conclusion
           ▼
         [7 Speech gate] names only VERIFIED labels; generic wording only if separately approved
```

**Rules that answer the earlier failures.**
1. **Discovery output is never speech.** Region hypotheses carry no name.
2. **Temporary IDs are geometric hypotheses, not identities.** A track
   **never inherits a name** across a re-association. After a jump, a split
   or merge, or a gap, the label evidence resets (the bt:116 lesson).
3. **Labels are evidence lists with sources and scores**, not a single
   field. Several weak or concordant observations from the *same* model do
   **not** add up to VERIFIED: the S1 errors had 3 strong concordant
   observations.
4. **VERIFIED requires an independently evaluated verifier.** Today none
   qualifies: X1 OpenCLIP failed, and E3 is incomplete and blocked. So
   **the default outcome is GENERIC or UNKNOWN**, and the current production
   path stays as it is.
5. **Uncertainty is never silently upgraded.** Memory keeps per-observation
   evidence. A state can move to VERIFIED only through step 4, and any
   contradiction moves it back to GENERIC.
6. **The speech gate is the single exit.** It refuses any name not in
   VERIFIED state, and it is tested as its own unit.

Steps 3–7 are **not** part of the first experiment. They need the discovery
result and genuine ground truth first.

---

## 4. Genuine ground truth (Stage 4)

**The problem.** COCO and LVIS cannot measure precision or false object
claims, because unannotated is not empty (X2a, X4). Recall of annotated
objects **can** be measured on them. Precision needs exhaustive,
human-confirmed annotation.

**Proposed benchmark P2-GT: a human exhaustiveness audit of public images.**
- **Images.** About 80 images drawn by a fixed hash rule from the X4 DEV
  images that contain ≥ 1 LVIS household-unfamiliar object (126 qualify). Half
  come from P2-DEV, half from P2-TEST.
  - Public COCO images, already local and hash-verified.
  - No private recordings, and no X4 holdout image.
- **Pre-fill (independent of every candidate method).** The existing LVIS and
  COCO annotations only. **No model proposals are shown**, so the benchmark
  cannot be biased towards a method.
- **The annotator** is a human, other than the assistant, who:
  - adds every missing physical object (box, plus mask where practical);
  - gives each a name, or "unknown thing";
  - flags `part_of`, `on_screen_or_picture`, `reflection`, `stuff` (walls,
    floors) and `crowd`;
  - marks each image "exhaustive: yes or no".
- **Agreement check.** A second pass on 20% of the images, on DEV images
  only; box match ≥ 90%.
- **Tool.** A self-contained offline HTML annotator committed to the
  repository and run on the owner's machine. No install, no upload.
- **Effort.** About 5–8 min per image, so about **7–11 person-hours** for 80
  images [hypothesis].
- **Later (SS-D1).** The same protocol on Second Sight's own recordings,
  local to the Mac, for the decision-relevant test.

**Measured separately** (the P2-B metrics):

| Metric | Definition |
|---|---|
| Object-region recall | share of human-confirmed objects matched by a proposal (IoU ≥ 0.5) |
| Proposal precision | share of proposals matching a human-confirmed physical object; `stuff`, screen and reflection matches are counted separately |
| False object claims | proposals on no object, per image |
| Segmentation quality | mask IoU of matched objects |
| Exact-label accuracy | later stage |
| Abstention | later stage |

**Split protection.**
- **P2-TEST** (631 images: `7791344f…`) is not read by any P2 experiment
  until a committed decision record opens it once. This uses the X4
  `AccessLog` mechanism.
- **P2-A** runs on **P2-DEV only** (614 images: `ea0c91a5…`).

---

## 5. The smallest useful experiment: P2-A, discovery headroom on annotated objects (Stage 5)

**Question.** Do CPU-feasible class-agnostic proposers locate materially more
LVIS-annotated physical objects, especially objects outside COCO's
vocabulary, than YOLO11n's live claims and YOLO11n at a low threshold, at a
live-like per-image budget?

**Why this is the smallest useful step.**
- It needs **no new annotation**: recall of annotated objects is valid on
  LVIS.
- It needs only about 94 MB of models and minutes of CPU.
- It answers the decisive go/no-go: **if discovery headroom is not there,
  the discovery-first architecture has nothing to separate**, and P2-B, the
  human annotation, is not worth doing.
- It **cannot** show precision. That is P2-B's job, and no architecture
  decision may rest on P2-A alone.

**Data.** P2-DEV: 614 X4-DEV images. Their LVIS annotations:

| Group | Objects | Images |
|---|---|---|
| All annotated | 5,635 | 614 |
| Familiar (COCO ACCEPT, X2a taxonomy) | 2,301 | — |
| **Outside COCO's vocabulary (OOV)** | **3,334** | — |
| … of which household items | 220 | 58 |

**Arms.** B0, B1, B2 and C1–C3 (section 2), each with:
- fixed settings: `imgsz` 640, CPU, FP32, conf 0.001, class-agnostic NMS IoU
  0.7;
- the highest-scoring K regions per image;
- **no tuning**: settings are frozen before any output.

**Union arms.** U(C) = B0's live claims plus up to K non-overlapping C
regions, for K ∈ {10, 20}.

**Metrics.**
- **R@K:** an annotated object counts as found if any of the top-K regions has
  box IoU ≥ 0.5. One-to-one matching is a sensitivity analysis. K ∈ {10, 20,
  50}.
- Reported for OOV, familiar and household objects, and by COCO size bin.
- **Mask recall** (C1–C3): LVIS polygons rasterised, mask IoU ≥ 0.5.
- **Also reported, never called precision:** the share of regions overlapping
  any LVIS object (a lower bound only), duplicates per object, area > 50% of
  the image, and latency, RSS and disk.

**Statistics.** Paired image-level bootstrap over the 614 images (2,000
resamples, seed 0). Holm correction across C1–C3 for the primary gates.

**Hypotheses and pre-registered gates (per candidate C).**

| ID | Gate |
|---|---|
| **A1** | OOV discovery added: R_OOV@10 of U(C) minus B0's R_OOV, lower bound ≥ **+10 points** (Holm) |
| **A2** | Not just a lower threshold: R_OOV@10 of C minus R_OOV@10 of B1, lower bound > 0 (Holm) |
| **A3** | Familiar objects kept: R_F of U(C) ≥ R_F of B0. This holds by construction (B0's claims are kept); checked as a validity gate |
| **A4** | Cost: median latency ≤ 0.50 s per image on this CPU; peak RSS ≤ 3 GB |

**Decision.**
- **PROCEED to P2-B** (human audit, separate approval) if at least one
  candidate passes A1–A4.
- **STOP** the discovery-first route if none does. The report would then say
  that CPU-feasible class-agnostic proposers do not add enough OOV discovery
  at live-like budgets. Next steps would return to verification (E3, under
  its own gate) or SS-D1.

**Not claimed, whatever the outcome:** proposal precision, false object
rates, identity or naming accuracy, behaviour on Second Sight's camera, or
safety.

**Expected failure modes** [hypothesis]:
- FastSAM's top-K is dominated by large stuff regions;
- small objects are poorly covered by every arm at K = 10;
- B1 already captures most of the headroom, so A2 fails;
- C2 or C3 behave like their prompted siblings;
- the household subgroup (220 objects in 58 images) gives wide intervals,
  which is why it is reported, not gated.

**Resources** (estimates; nothing downloaded).

| Item | Estimate |
|---|---|
| Downloads | FastSAM-s 23.9 MB, YOLOE-26S-seg-pf 40.0 MB, YOLO26s-objv1-seg 24.0 MB, YOLO11n 5.6 MB = **93.5 MB**. No new packages (the pinned `.venv-x4` already has ultralytics 8.4.192, torch CPU and OpenCV) |
| CPU | 614 images × 4 inferred arms × about 0.06–0.3 s ≈ **5–15 min**, plus LVIS mask rasterisation of about 2 min. **Cap 60 min** |
| RAM | ≤ 3 GB (X4 peaked at 2.5 GB); 20% floor under the X4-style supervisor |
| Disk | under 0.3 GB (models plus box and score caches; masks are scored on the fly, not stored) |
| Money | $0 |

**Stopping rules.**
- Any SHA-256 mismatch, unexpected dependency or network attempt during
  inference.
- Any memory-floor, time-cap (60 min) or download-cap (150 MB) breach.
- Any read of P2-TEST.
- **One run; no setting changes after any output.**

**Integrity prerequisites before execution.**
1. Official SHA-256 digests for `FastSAM-s.pt`, `yoloe-26s-seg-pf.pt` (note
   the 2026-09-17 replacement) and `yolo26s-objv1-seg.pt`. As in X4, the
   GitHub release metadata is refused to this session, so the owner must
   supply them. `yolo11n.pt` is already pinned.
2. A frozen P2-A pre-registration and lab code with synthetic tests
   (including the A3 and D1 regression guards), committed before any output.
3. Approval of the downloads (cap 150 MB) and compute (cap 60 min).

---

## 6. Decisions for the owner

1. **Direction.** Accept the discovery-first hypothesis as the next line, with
   P2-A as its go/no-go test.
2. **P2-A candidates.** C1 FastSAM-s, C2 YOLOE-26S-seg-pf and C3
   YOLO26s-objv1-seg, against B0, B1 and B2; or a narrower set.
3. **Gate margins.** The A1 margin of +10 OOV recall points at K = 10, and
   the A4 cost limit.
4. **P2-B, later and only if P2-A proceeds.** The human exhaustiveness audit
   of about 80 public images: who annotates, and the offline tool.
