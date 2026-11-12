# SS-PERCEPTION-001 X4: open-vocabulary recognition of household objects (pilot proposal and pre-registration draft)

Status: **Stage 1 — research and pre-registration only. Not approved to execute.**
- No model weight, text encoder or COCO image was downloaded.
- No inference ran, and no runtime file was changed.
- The X1, X2a and X3 documents, code, archives and results are unchanged.
  X2a stays **INCONCLUSIVE** with its interpretation as written.
- E3's `LINUX_AMENDMENT_APPROVED = False` is untouched. X4 does not use or
  bypass E3.

The design data is frozen in `second_sight_lab/x4_design.py` and pinned by
`tests/test_lab_x4_design.py`.

The system is experimental and is not validated for navigation or mobility
safety. No X4 result is evidence about Second Sight's camera, homes, spoken
output or spoken safety. No runtime change is authorised by X4.

Evidence labels: [measured], [observed], [published], [unverified],
[hypothesis].

---

## 1. Starting point (what earlier work established)

| Source | Finding that shapes X4 |
|---|---|
| SS-003, X3 [measured] | YOLO11n live-setting recall is low: 35% on COCO. At matched precision, YOLO11s and YOLO26s gain only 5–6 points. More claims gave more confident wrong labels in absolute terms (X3 post hoc), so **a candidate must be judged on absolute wrong-name rates, not shares** |
| X1 [measured] | A zero-shot CLIP crop verifier separated right from wrong claims worse than YOLO's own score. Adding a second model does not by itself improve reliability |
| X2a [measured] | **96.4%** of 1,955 annotated household unfamiliar objects receive no live claim. The confident-mislabel rate could not be bounded (INCONCLUSIVE: Q2, Q3), because LVIS rarely verifies the absence of the claimed class |
| X2a [measured] | **LVIS v1 val ∩ COCO val2017 = 4,809 images.** This set is **identical** to YOLOE's LVIS-minival zero-shot evaluation list (`THU-MIG/yoloe` `tools/lvis/minival.txt`, 4,809 lines, SHA-256 `4d3489ae…05b0`). The archived YOLO11n claims cover it |

X4 therefore asks whether an open-vocabulary detector can **name** everyday
objects outside COCO's 80 classes:
- while being **no worse** than YOLO11n on familiar objects;
- while producing **no more** confidently wrong names;
- with every rate measured only where LVIS can confirm it.

---

## 2. Candidate evaluation (checked 2026-11-11)

### 2.1 Facts verified from primary sources

| Item | Verified fact | Source |
|---|---|---|
| Pinned ultralytics 8.4.192 | Ships YOLOE-v8, YOLOE-11 and YOLOE-26 (`-seg` text/visual prompt; `-seg-pf` prompt-free). Wheel SHA-256 `ebca6996…db4d`, uploaded 2026-10-28; AGPL-3.0 | wheel source and PyPI JSON [observed] |
| Text prompts | `set_classes(names)` → `get_text_pe` builds `mobileclip2:b` (YOLOE-26) or `mobileclip:blt` (YOLOE-11), a TorchScript text encoder loaded via `attempt_download_asset` | `nn/tasks.py`, `nn/text_model.py`, `cfg/models/26/yoloe-26-seg.yaml` [observed] |
| Frozen prompts | Embeddings can be saved (`save_prompt_embeddings`, NPZ) and reloaded. Inference then needs no text encoder | `models/yolo/model.py` [observed] |
| Tokenizer dependency | `import clip` falls back to an **unpinned** `pip install git+https://github.com/ultralytics/CLIP.git` | `nn/text_model.py` lines 15–19 [observed] |
| ultralytics/CLIP | AGPL-3.0; depends on ftfy, regex, tqdm, torch, torchvision; HEAD `7ffa84b` (2026-10-06); BPE vocabulary bundled | git metadata [observed] |
| YOLOE-26S weights | `yoloe-26s-seg.pt`, **31,072,171 B**, Last-Modified **2026-04-16**: replaced in place after the v8.4.0 release. No CDN MD5 | HEAD [observed] |
| YOLOE-26 text encoder | `mobileclip2_b.ts`, **253,794,476 B**, Last-Modified 2026-01-13 | HEAD [observed] |
| YOLOE-11S weights / encoder | `yoloe-11s-seg.pt` 27,803,986 B; `mobileclip_blt.ts` **599,764,649 B** | HEAD [observed] |
| Release digests | The GitHub API needs repository credentials in this session; the SHA-256 digests were **not** retrieved | [unverified] |
| Training data | Objects365v1 + GQA (`final_mixed_train_no_coco`) + Flickr30k, about 1.4 M samples | THU-MIG `train.py` (YOLOE-v8/11) [observed]; Ultralytics docs for the published checkpoints [published] |
| Zero-shot LVIS minival, text prompts | YOLOE-26S **30.8 AP** (AP_r 23.9); YOLOE-11S 27.5; YOLO-Worldv2-S 24.4; GDINO-T 27.4 (155–232 M parameters) | Ultralytics docs (YOLO26 paper) and THU-MIG README [published] |
| CPU cost of the vocabulary | On CPU with `yoloe-26s-seg.pt`, a forward pass grows about 19% from 80 to 1,203 classes | Ultralytics docs [published] |
| Network here | Reachable: `github.com` and its asset CDN, `s3.amazonaws.com` (COCO, ETag equals the Phase 1 value), PyPI. **Blocked:** `download.pytorch.org` (CPU-only torch index) | probes [observed] |

### 2.2 Comparison and choice

| Candidate | LVIS minival AP (T) | Extra download | CPU fit | Main issue | Decision |
|---|---|---|---|---|---|
| **YOLOE-26S-seg, text prompts** | **30.8** | 31 MB + 254 MB encoder (used once) | Similar in size to YOLO26s (154 ms/image on the Codespace in X3) [hypothesis] | Asset replaced in April 2026; tokenizer from git | **Chosen (E1)** |
| YOLOE-11S-seg, text prompts | 27.5 | 28 MB + **600 MB** encoder | Similar | Weaker and a larger download | Excluded |
| YOLOE-26N-seg | 24.7 | 12 MB + 254 MB | Faster | Weaker; X3 found the n scale gave no gain | Excluded from the pilot |
| YOLOE-26S-seg-pf (prompt-free, 4,585 names) | 21.4 / 22.6 | 40 MB | Docs: +89% forward time at full vocabulary | Generates many more labels; vocabulary not aligned with LVIS | Excluded (the opposite of the goal); possible later "unknown object" proposer |
| YOLO-Worldv2-S | 24.4 | CLIP package and weights | Fits | Weaker than YOLOE at equal size | Excluded |
| Grounding DINO-T, OWLv2, GLIP-T | 26–27 (GDINO, GLIP) [published]; OWLv2 [unverified] | Transformers stack, 0.6–1 GB | Seconds per image on CPU [hypothesis] | Cost; new dependency tree | Excluded |
| Hosted APIs, GPUs | — | — | — | Prohibited | Excluded |

**Why YOLOE-26S.**
- It is the strongest documented zero-shot model at the s scale.
- It runs in the already-pinned ultralytics.
- It has the smaller text encoder of the two YOLOE families.
- Its training data is documented to exclude COCO images from GQA, and the
  4,809 evaluation images are its own documented zero-shot evaluation set.
  This is documented, not independently verified (section 2.3).

### 2.3 Contamination and optimism (registered in advance)

- **Training data.** The published training data excludes COCO from GQA.
  This is documented, not independently verified: Flickr30k and COCO are both
  Flickr-sourced, and near-duplicates are possible [unverified].
- **Benchmark familiarity.** LVIS minival is YOLOE's headline benchmark, so
  checkpoint selection on it is possible. Results here may be optimistic for
  E1.
- **Baseline.** YOLO11n (B0) was trained on COCO train2017. These are
  val2017 images, held out from its training.

---

## 3. Data and sealed split

- **Images.** The 4,809 COCO val2017 images in LVIS v1 val, the same images
  as the archived B0 claims. Public, no private data.
- **Image files** (only needed at execution):
  - `val2017.zip` from the Phase 1 source
    (`s3.amazonaws.com/images.cocodataset.org`, 815,585,330 B,
    ETag `d366be60…-98`);
  - each image verified against the archived per-image SHA-256 list
    (coco-prepare `image_sha256.json` in the v1 evidence archive);
  - the zip is deleted after extraction.
- **Annotations.** LVIS v1 val, already local and hash-pinned in X2a
  (`2bf946b9…63f9`).

**Split** (`x4_design.split_of`). Each image goes to DEV if
SHA-256(`"ss-perception-001-x4-split-v1:<image_id>"`) mod 4 = 0, and to
HOLDOUT otherwise.

| Split | Images | Digest of sorted ids | Familiar annotations | Unfamiliar annotations (images) | B0 claims |
|---|---|---|---|---|---|
| DEV | 1,245 | `e104ad64…a5d3` | 5,337 | 482 (126) | 3,473 |
| HOLDOUT | 3,564 | `8847130f…5624` | 17,039 | 1,473 (422) | 9,937 |

These are annotation and claim counts only; no detector output was scored.

**Unfamiliar annotations in the holdout, by item:**

| Item | Annotations |
|---|---|
| shoes | 557 |
| glasses | 372 |
| plate | 255 |
| coat | 157 |
| toilet roll | 58 |
| pen | 36 |
| keys | 24 |
| wallet | 7 |
| medicine | 7 |

75% of them are small (< 32² px).

**Sealing.**
- The candidate never sees a HOLDOUT image until the DEV calibration result
  is committed.
- Holdout reads go through the existing `splits.AccessLog`, and exactly one
  scoring access is allowed.
- **The baseline's outcomes on these images were partly observed in X2a.**
  The baseline is frozen archived output with nothing to tune, so the holdout
  is untouched with respect to every tunable quantity (prompts, thresholds,
  abstention).

---

## 4. Categories (fixed from public annotation data)

| Set | Definition | Size |
|---|---|---|
| **Familiar F** | The 80 COCO classes; an LVIS object counts as class k when it is in ACCEPT(k), the frozen X2a taxonomy (official lvis-api COCO→synset map plus curated subtypes) | 208 LVIS categories |
| **Unfamiliar U** | The 9 measurable `coco.NOT_IN_COCO` items, written in SS-003 before X2a, resolved to 16 LVIS categories in X2a | 16 |
| **Ambiguous** | For COCO prompts: X2a AMBIGUOUS(k). For unfamiliar prompts: `x4_design.UNFAMILIAR_AMBIGUOUS` (e.g. pen ↔ pencil, marker; plate ↔ dish, saucer, tray, bowl; coat ↔ jacket, parka, person; medicine ↔ bottle, box, packet) | per prompt |
| Not measurable | door, stairs, charger/cable, light switch (no LVIS v1 category) | — |

**Prompts (frozen; 96 in total).**
- **The 80 COCO class names exactly as YOLO11n uses them.** The two arms then
  answer the familiar task with the same words.
- **16 unfamiliar prompts**, one per LVIS category, derived by a rule (drop
  any parenthetical qualifier, underscores to spaces): toilet tissue, key,
  wallet, spectacles, sunglasses, medicine, shoe, boot, sandal, slipper,
  flip-flop, coat, pen, plate, paper plate, salad plate.
- **No prompt engineering, no templates, no ensembles and no prompt changes
  after any output.**

**Synonym handling.**
- **Familiar:** a detection named k is correct on any ACCEPT(k) object.
- **Unfamiliar:** a detection with any prompt of an item is correct on any
  category of that item's group (e.g. "boot" on an annotated shoe).
- Each prompt also has one **exact** LVIS category, used for confirmation:
  - COCO prompts: the official synset category;
  - unfamiliar prompts: the category the prompt was derived from.

---

## 5. Operating points, confidence calibration and abstention

Both arms are scored at the live output budget: **at most 10 detections per
image**, single-label NMS.

**B0.**
- The archived claims: named at score > 0.55, `max_det` 10.
- B0 abstains on nothing.

**E1 inference.**
- One cache at conf 0.001, `max_det` 300, `imgsz` 640, FP32, CPU, the
  default head (recorded).
- Prompt embeddings come from the frozen NPZ.
- Inverted or non-finite boxes are dropped and counted, as in the X3
  YOLO26 caveat.

**E1 live emulation.**
- Keep detections with score ≥ 0.25 (`ABSTAIN_MIN_SCORE`, ByteTrack's
  new-track threshold), highest first, at most 10.
- A detection is **named** if its score ≥ its group's naming threshold:
  - `t_F` for COCO prompts;
  - `t_U` for unfamiliar prompts.
- Otherwise it is an **abstention**: "an object", with no name.

**Confidence calibration (DEV only, before any HOLDOUT image is processed).**
- **Target precision:** P* = B0's correct-label precision on DEV, using the
  scorer in section 6.
- **`t_F`:** the lowest grid threshold (0.05–0.95, step 0.01) at which E1's
  DEV precision on COCO-prompt named detections ≥ P*.
- **`t_U`:** the same for unfamiliar-prompt detections, counting only
  thresholds with ≥ 30 resolved DEV detections.
- **Reliability tables** (precision by score decile, both arms) are reported.
- **No other calibration**: no temperature, no isotonic remapping used for
  decisions.
- The calibration result (`t_F`, `t_U`, P*, counts) is committed **before**
  the holdout stage runs.

---

## 6. Matching and error classification (identical for both arms)

**Geometry.** Box IoU in original-image pixels; match means IoU ≥ 0.5; near
means IoU ≥ 0.1.

**Confirmed absent.** For a named detection ℓ with exact category e(ℓ),
"confirmed absent here" means:
- e(ℓ) is verified negative in the image, **or**
- e(ℓ) is annotated and not flagged not-exhaustive, with no ACCEPT(ℓ) box
  near.

This is the X2a primary rule.

**Status of each named detection (first rule that applies):**

| # | Condition | Status | Counts in precision? |
|---|---|---|---|
| 1 | an ACCEPT(ℓ) object matches | **CORRECT** | numerator and denominator |
| 2 | an AMBIGUOUS(ℓ) object matches | AMBIGUOUS | excluded |
| 3 | another LVIS object matches, and e(ℓ) is confirmed absent | **WRONG NAME (confirmed)** | denominator |
| 4 | no object matches, an ACCEPT(ℓ) box is near | LOCALISATION | denominator |
| 5 | no object matches, and e(ℓ) is confirmed absent | **FALSE PRESENCE (confirmed)** | denominator |
| 6 | otherwise | UNRESOLVED | excluded, counted |

**Incomplete annotations are never errors.** A detection is a definite
error only when LVIS verifies the named category is not there. Statuses 2 and
6 are reported with counts and never counted for or against an arm. This is
the LVIS federated-evaluation principle.

**Objects (recall).** Every LVIS annotation in the split is a real object.
- **A familiar object of class k is recalled** if a named detection of k
  matches it.
- **An unfamiliar object is recalled** if a named detection with any prompt of
  its item matches it.
- **Also reported:**
  - "located, unnamed": an abstention matches it;
  - "located, wrongly named": another named detection matches it;
  - "silent": nothing matches it.

---

## 7. Metrics and gates (HOLDOUT, one opening)

Statistics: a **paired** image-level bootstrap over the 3,564 holdout images
(2,000 resamples, seed 0), with 95% percentile intervals.

| ID | Metric | Gate |
|---|---|---|
| **H1** | **Unfamiliar-object recall** R_U(E1): recalled U objects ÷ 1,473 | lower bound ≥ **10.0%** |
| **H2** | **Known-object recall** R_F(E1) − R_F(B0), over 17,039 familiar objects | lower bound ≥ **−2.0 points** (non-inferiority) |
| **H3** | **Correct-label precision** P(E1, all named) − P(B0) | lower bound ≥ **−2.0 points** |
| **H3u** | Precision of unfamiliar-prompt named detections | point ≥ P(B0) − 5.0 points (interval reported) |
| **H4** | **Confidently wrong names**: (WRONG NAME + FALSE PRESENCE) named detections per 1,000 images, E1 ÷ B0 | upper bound ≤ **1.10** |
| **H5** | Resolvability: share of named detections resolved (statuses 1, 3, 4, 5) | ≥ 50% in each arm, and ≥ 100 resolved unfamiliar-prompt detections |
| **H0** | Validity: every hash (weights, encoder, prompt NPZ, images, LVIS, archive); both split digests; NPZ committed before image inference; no holdout access before the calibration commit; head type recorded | must pass |

**Reported, not gated:**
- recall and precision by size bin and by item;
- abstention outcomes (on U objects, on F objects, ambiguous, unresolved);
- the "unknown-object coverage" of U objects by named or abstained
  detections;
- the high-score subset (score ≥ 0.75) of confirmed errors in both arms;
- per-class tables;
- DEV reliability tables;
- latency (median and p95 per image), peak RSS, inverted-box counts.

**Decision.**

| Outcome | Condition |
|---|---|
| **INVALID** | H0 fails |
| **INCONCLUSIVE** | H5 fails, or `t_U` cannot be calibrated because DEV never has ≥ 30 resolved unfamiliar detections |
| **NOT PROMISING** | any of H1–H4 fails; no `t_F` exists; or a DEV futility stop (section 9) |
| **PROMISING** | H0–H5 all pass |

There is one candidate and the gates are co-primary (all must pass), so no
multiplicity correction applies.

**Why these margins.**
- **H1 (10%).** It asks for a real, not cosmetic, ability to name unfamiliar
  objects. B0 names none of them (X2a).
- **H2–H3 (−2 points).** They hold familiar recognition and naming
  reliability at YOLO11n's level.
- **H4 (1.10).** The non-inferiority margin SS-D1 uses for confidently wrong
  claims. It answers X3's warning that more labels bring more wrong labels
  per hour.

**Power** [hypothesis, from the counts in section 3].
- **H1.** 1,473 unfamiliar objects in 422 images. At a true recall of 20% and
  a design effect of 2–3 for clustering, the 95% half-width is about 3–4
  points, so a true recall ≥ 15% clears H1.
- **H2 and H3.** 17,039 familiar objects and about 10,000 claims per arm give
  half-widths near 1 point.
- **H4.** It rests on B0's confirmed errors on the holdout. From X2a's
  in-vocabulary confusion plus class-absent counts (about 280 on all images),
  that is roughly 200 events. A true ratio ≤ 0.9 is then likely to pass, and
  a ratio near 1.0 likely to fail.

The pilot is sized for these effects. It is not powered for per-item
statements.

---

## 8. Resources (estimates; none measured with X4 code)

| Item | Estimate | Basis |
|---|---|---|
| **Downloads** | About **1.5–1.7 GB** in total: COCO val2017 zip 815.6 MB; `mobileclip2_b.ts` 253.8 MB; `yoloe-26s-seg.pt` 31.1 MB; Python packages about 0.4–0.6 GB (torch 2.15.0+cpu, torchvision, opencv-python, matplotlib, polars, ultralytics 8.4.192, clip@7ffa84b, ftfy, regex, tqdm, wcwidth) | Sizes [observed] except packages [unverified: the CPU torch index is blocked here] |
| **Disk** | Peak about **3.5 GB** (venv about 1.3 GB, zip plus extracted images 1.6 GB, weights and encoder 0.3 GB, caches and results about 0.2 GB); steady about 2.7 GB after the zip is deleted. 30 GB free | [hypothesis] |
| **Peak RAM** | Embed stage: encoder about 1 GB. Inference: about 1–1.5 GB (YOLO26s used 0.96 GB in X3). Scoring: about 1.5 GB (LVIS JSON 1.2 GB measured in X2a). **Peak ≤ 3 GB** against a 13.7 GB cgroup limit | X3, X2a [measured]; the rest [hypothesis] |
| **CPU time** | E1 at about 0.15–0.35 s per image on 4 Xeon cores → DEV about 3–7 min, HOLDOUT about 9–21 min. Embedding about 1–3 min. Scoring about 2 min. Installs and downloads about 10 min. **About 30–45 min in total; hard cap 120 min** | X3's YOLO26s 154 ms per image on a different CPU [measured]; +19% vocabulary cost [published]; seg head [hypothesis] |
| **B0** | No inference (archived claims) | |
| **Money** | $0: Claude Cloud container, no paid API, no GPU | |

---

## 9. Procedure and stopping rules (execution only after approval)

**Stages.** Each runs under a supervisor (the X2a pattern) with `X4_RULE`:
the SS-CLOUD-002 Linux rule with a 20% free-memory floor, OOM and lost-metric
aborts, PSI and limit strikes.

1. **`x4-setup`.** Install the hash-pinned `requirements-x4.txt` into
   `.venv-x4`. Download and verify the weights, encoder and COCO archive;
   refuse on any mismatch.
2. **`x4-embed`.** Compute the 96 prompt embeddings, save the NPZ, record its
   SHA-256. Commit the hash (`x4-embed` record) **before any image
   inference**.
3. **`x4-infer dev`.** Cache inference on the 1,245 DEV images. Record
   latency, RSS and the head.
4. **`x4-calibrate`.** Thresholds `t_F` and `t_U` and the reliability
   tables. Commit the result.
5. **`x4-infer holdout`.** Cache inference on the 3,564 HOLDOUT images
   (AccessLog: one inference access).
6. **`x4-score`.** One scoring access to the holdout; gates H0–H5.

**Stop and report, without changing anything, if:**
- **Resources:**
  - any resource abort;
  - a hash mismatch;
  - total download > 2.0 GB;
  - disk use > 5 GB;
  - total execution > 120 min;
  - the DEV latency projection for the holdout exceeds the remaining budget.
- **Futility (DEV)**, which leaves the holdout sealed for a future candidate:
  - no `t_F` exists → NOT PROMISING;
  - E1's DEV unfamiliar recall at `t_U` is < 5.0% (point) → NOT PROMISING;
  - DEV never has ≥ 30 resolved unfamiliar detections → INCONCLUSIVE.
- **Scientific:**
  - one run per stage;
  - no prompt, threshold rule, gate, candidate or matching change after any
    output;
  - a crash is reported, and a re-run is allowed only with unchanged code and
    rules, and is logged (as in X2a).

---

## 10. Interpretation fixed in advance

- **PROMISING** means only that, on public photographs, E1 names a material
  share of the listed unfamiliar household objects while matching YOLO11n's
  familiar recall and naming precision, without more confirmed wrong names
  per image. It would justify testing E1 on SS-D1 development data and on the
  target device. It would **not** justify a runtime change, and it is not
  evidence about spoken safety.
- **NOT PROMISING or INCONCLUSIVE** means the production detector and the
  existing roadmap stay as they are. The holdout stays sealed whenever the
  DEV futility rules stop the run.
- **Not covered:** tracking, speech, the wearable camera, M2 latency, and
  objects with no LVIS category (door, stairs, charger, light switch).

---

## 11. Conditions for approving execution (a yes or no for each)

1. **Design.** Arms B0 and E1, the 96 prompts, the split, the statuses,
   calibration, abstention, H0–H5 and their margins, and the stopping rules.
   Change any value now; none changes after approval.
2. **Weights pinning.** Provide, or authorise me to read, the GitHub release
   digests for `yoloe-26s-seg.pt` and `mobileclip2_b.ts` (ultralytics/assets
   v8.4.0). They are frozen into `x4_design.py` before download. The weights
   file was replaced on 2026-04-16, so a recorded digest is required, not a
   trust-on-first-use hash.
3. **Downloads.** COCO val2017 zip (815.6 MB, Phase 1 source), the two model
   files (285 MB) and Python packages (cap 2.0 GB in total).
4. **Dependencies.** A new hash-pinned `requirements-x4.txt` in a separate
   `.venv-x4`:
   - torch and torchvision CPU builds at the pinned versions;
   - ultralytics 8.4.192;
   - opencv-python 5.0.0.93;
   - ultralytics/CLIP at commit `7ffa84b`, installed `--no-deps`;
   - ftfy, regex, tqdm, wcwidth.

   Resolved with releases at least two weeks old, as in X1. The production
   environment is untouched.
5. **Network.** Add `download.pytorch.org` (CPU-only torch wheels) to the
   "Second-Sight" environment allowlist. Without it, PyPI's torch pulls the
   multi-GB CUDA build.
6. **Licences.** AGPL-3.0 for ultralytics, YOLOE weights and ultralytics/CLIP:
   the same licence as the current runtime.
7. **Resource rule.** `X4_RULE` (20% floor) for X4 only, with the 120-min,
   2.0 GB and 5 GB caps.
8. **Lab code.** `second_sight_lab/x4.py` (the stages in section 9) and
   synthetic tests, committed before any output. No runtime file changes.

Until all eight are approved, X4 is a draft. Nothing in it has been
downloaded or run.

---

# Amendment A1 (2026-11-12): checks before execution (sections 1–11 above are unchanged)

Conditional approval of 2026-11-12 covered:
- **approved:** preparation, controlled dependency verification, lab
  implementation and synthetic tests;
- **not approved:** model or data downloads, the preflight, and the full run.

Nothing was downloaded except package metadata and the small public source
files listed below. No model weight, text encoder or COCO image was fetched,
and no inference ran. **Where A1 differs from sections 5–9, A1 governs.**

## A1.1 Prompts and taxonomy (check 1)

- **Audit file.** The full 96-row table is generated from code and the real
  LVIS category list: `docs/SS-PERCEPTION-001-X4-taxonomy-audit.md`. For
  every prompt it gives the kind, scoring group, exact LVIS category,
  ACCEPT set and AMBIGUOUS set.
- **The 16 unfamiliar prompts.**
  - SS-003's `coco.NOT_IN_COCO` lists 13 household objects; 9 are
    measurable.
  - X2a resolved those 9 to 16 LVIS categories.
  - X4 makes one prompt per category by a fixed rule.
  - Scoring is at the item level: "boot" on an annotated shoe is correct.
- **Item names are not used as prompts**, because "glasses" also means
  drinking glasses, and COCO already prompts "wine glass" and "cup".
- **Computed cross-checks:**
  - no unfamiliar category is ACCEPTed by a COCO class;
  - 8 unfamiliar-prompt ambiguities are COCO objects (coat→person,
    medicine→bottle, three plate prompts→bowl, wallet→handbag, clutch bag and
    wristlet). These are excluded, never counted as wrong;
  - X2a already makes coat AMBIGUOUS for person.

## A1.2 Integrity and pinning (check 2)

| Item | Pin | Status |
|---|---|---|
| ultralytics 8.4.192 and 38 other wheels | SHA-256 in `requirements-x4.txt`, from PyPI and the CPU index, cross-checked against PyPI's JSON API | **pinned** |
| CLIP tokenizer (ultralytics/CLIP) | commit `7ffa84b3bfa40c42ecc1c77147a855e69cb2dd40`; deterministic `git archive` tar, 5,488,640 B, SHA-256 `1cde5412…8ba2` (reproduced twice); AGPL-3.0; deps ftfy, regex, tqdm, wcwidth (pinned) | **pinned** |
| COCO val2017 zip | 815,585,330 B, SHA-256 `4f7e2ccb…2f05` (Phase 1 provenance); per-image SHA-256 from the v1 archive | **pinned** |
| LVIS v1 val | `2bf946b9…63f9` (X2a) | **pinned**, already local |
| `yoloe-26s-seg.pt` | 31,072,171 B, ETag `0x8DE9B8C79D1133D`, Last-Modified 2026-04-16 | **SHA-256 NOT PINNED** |
| `mobileclip2_b.ts` | 253,794,476 B, ETag `0x8DE52CF79D4424A`, Last-Modified 2026-01-13 | **SHA-256 NOT PINNED** |

**Why the two model digests are missing.**
- GitHub publishes release-asset SHA-256 digests on the release page and the
  API.
- In this session both return HTTP 403 for repositories not attached to the
  session.
- Attaching `ultralytics/assets` with credentials, only to read release
  metadata, was refused by the session's permission system. I did not work
  around that.
- The CDN gives no MD5 for these multi-block files, so nothing official
  verifies them yet.

**What the code does meanwhile.** `x4.require_approval`, `verify_file` and
`download` refuse to download or load either file while its SHA-256 is `None`.

**Hidden installs and downloads are prevented:**
- packages install only with `--require-hashes --no-deps --only-binary=:all:`;
- the child environment sets `YOLO_AUTOINSTALL=False`, `YOLO_OFFLINE=1` and
  `HF_HUB_OFFLINE=1`;
- after import, `ultralytics.utils.checks.check_requirements` and
  `downloads.safe_download` raise, and `downloads.attempt_download_asset`
  resolves only to the two verified local files;
- embedding and inference run inside `x4.no_network()`, which refuses every
  IP connection and DNS lookup in the process. This is tested.

## A1.3 Exact resource inventory (check 3)

**Python packages (`requirements-x4.txt`):**
- 39 wheels, **396,776,982 B**;
- torch 2.15.0+cpu (209,528,982 B) and torchvision 0.29.2+cpu
  (1,715,515 B) come from `download.pytorch.org`, with wheels served by
  `download-r2.pytorch.org`;
- every wheel was uploaded on or before 2026-10-29;
- no `nvidia-*`, `cuda-*`, `cudnn`, `nccl` or `triton` package.

**Packages deliberately excluded:**
- `nvidia-ml-py` (pure-Python NVML bindings, imported only inside try/except);
- `ultralytics-platform` (imported lazily), with its anyio, httpx, httpcore
  and h11.

Four transitive packages were pinned to older releases to keep the
two-week rule: filelock 4.2.4, python-dateutil 3.0.0, regex 2026.9.29,
ultralytics-thop 2.2.3.

| Item | Preflight | Full run (cumulative) |
|---|---|---|
| Wheels | 396,776,982 B | same (installed once) |
| CLIP source tar (git) | 5,488,640 B | same |
| `yoloe-26s-seg.pt` | 31,072,171 B | same |
| `mobileclip2_b.ts` | 253,794,476 B | same |
| COCO images | 20 DEV images, about 3.2 MB, fetched individually and checked against the archived hashes | + val2017 zip 815,585,330 B |
| LVIS | 0 (local) | 0 |
| **Total download** | **about 0.69 GB (cap 0.75 GB)** | **about 1.51 GB (cap 2.0 GB)** |
| **Disk, peak** | about 1.8 GB: venv about 1.4 GB [estimate, measured in preflight], models 0.29 GB, images and caches < 0.05 GB | about 3.7 GB: + zip and extracted images 1.6 GB, then 0.8 GB after the zip is deleted (cap 5 GB; 30 GB free) |
| **Peak RAM** | about 1–1.5 GB (TorchScript encoder 254 MB + model) | ≤ 3 GB (scoring loads the 1.2 GB LVIS JSON) |
| **Memory rule** | `X4_RULE`: ≥ 20% free of the 13.7 GB cgroup limit; OOM, lost metric, PSI and limit strikes abort | same |
| **Wall time** | ≤ 15 min expected; **cap 30 min** | 30–45 min expected; **cap 120 min** |
| **Money** | $0 | $0 |

**Network hosts:**
- setup only: `pypi.org`, `files.pythonhosted.org`, `download.pytorch.org`,
  `download-r2.pytorch.org` (both added to the "Second-Sight" environment
  2026-11-12), `github.com` (git and release assets) with
  `release-assets.githubusercontent.com`, and `s3.amazonaws.com` (COCO);
- **during embedding and inference: none** (blocked in-process).

## A1.4 Benchmark status (check 4)

- **What the benchmark is.** The 4,809 images are **LVIS minival**, a public,
  published benchmark: YOLOE's own documented zero-shot evaluation set, with
  results reported on it by the YOLOE and YOLO26 papers.
- **What "holdout" means here.** The X4 holdout (3,564 of those images) is
  **internally protected**: no X4 prompt, threshold or rule will have been
  chosen with access to candidate outputs on it.
- **What it is not.** It is not an independently unseen external benchmark.
- **Contamination possibilities, none of which can be ruled out from here:**
  1. **Model selection.** The authors chose checkpoints, architectures and
     training schedules while reporting minival results. Results may be
     optimistic.
  2. **Training overlap.** The training data is documented as Objects365v1 +
     GQA `no_coco` + Flickr30k; not independently verified. Flickr30k and
     COCO are both Flickr-sourced, so near-duplicate photographs are
     possible. The Ultralytics-trained YOLOE-26 recipe is documented in the
     Ultralytics docs and the YOLO26 paper; not independently verified.
  3. **The asset changed.** `yoloe-26s-seg.pt` was replaced on 2026-04-16.
     What changed, and on which data, is not documented in sources reachable
     here.
  4. **Baseline.** YOLO11n was trained on COCO train2017, and these are
     val2017 images. Its claims were already analysed on these images in
     X2a, as frozen output.
- Any PROMISING result is therefore development evidence on a familiar public
  benchmark, and needs SS-D1 before any wider claim.

## A1.5 Revised H3, H4 and H5 for incomplete annotations (check 5)

X2a showed that LVIS cannot confirm most wrong labels: only 42.8% of COCO
false positives were resolvable, and the confirmed-mislabel rate had a
1.49-point bound gap. A1 therefore brackets every reliability gate between
what is **verified** and what is merely **possible**. It never counts an
unverified detection as correct.

| Gate | A1 rule |
|---|---|
| **Calibration** (replaces section 5) | P* and the `t_F` / `t_U` search use the **verified-correct share** C ÷ (named − ambiguous). Unresolved detections count against the share, so thresholds cannot be bought with unverifiable outputs |
| **H3** (replaces) | Two paired differences against B0, both needing a lower bound ≥ −2.0 points: (a) the verified-correct share; (b) resolved precision C ÷ (C + W + F + L). Plus H3u: E1's unfamiliar-prompt verified-correct share ≥ B0's verified share − 5 points. **PASS** if (a), (b) and H3u hold; **FAIL** if (a) and (b) both fail; otherwise **INCONCLUSIVE** |
| **H4** (replaces) | Ratios E1 ÷ B0 per image: (a) **confirmed** wrong (W + F); (b) **possible** wrong (W + F + unresolved). **PASS** if both upper bounds ≤ 1.10; **FAIL** if (a) > 1.10; **INCONCLUSIVE** if (a) passes and (b) fails, meaning more wrong names cannot be ruled out |
| **H5** (replaces) | All of: resolved share of named detections ≥ 50% in each arm; resolved shares within **10 points** of each other (no differential verifiability); ≥ 100 resolved unfamiliar-prompt detections; ≥ **50** confirmed-wrong B0 events on the holdout. Otherwise the result is **INCONCLUSIVE** |

**Decision (replaces section 7):**

| Outcome | Condition |
|---|---|
| **INVALID** | H0 fails |
| **NOT PROMISING** | H1 or H2 fails. These recall gates need no negative evidence, so incompleteness cannot rescue them |
| **INCONCLUSIVE** | otherwise, H5 fails, or H3 or H4 is INCONCLUSIVE |
| **NOT PROMISING** | otherwise, H3 or H4 is FAIL |
| **PROMISING** | all pass |

Implemented in `x4.gates` and tested for every branch.

## A1.6 Sample size and intervals for clustered objects (check 6)

**Data** (LVIS ground truth only, `tools/x4_cluster_power.py`). The holdout
holds 1,473 unfamiliar objects in only 422 images:
- mean 3.5 objects per image, maximum **82** in one image;
- the top 10 images hold 280 objects (19%);
- the size-weighted mean cluster is 12.5, so the design effect is about 3.3
  at intra-image correlation 0.2, and 6.7 at 0.5. The original section 7
  assumed 2–3.

**Simulation** (Beta-binomial detectability per image, 300–400 simulations,
Monte Carlo SE about 1.1–1.3 points):
- **Two-sided coverage** of the pre-registered image-level percentile
  bootstrap was 91–96%. Two alternatives were tested: a cluster-robust
  linearised ratio interval with t(421) gave 91–97%, and BCa gave 91–95%.
  Neither is uniformly better.
- **The under-coverage is in the upper tail** (right skew from the large
  clusters). For the **one-sided lower bound** that H1 uses, the
  false-pass rate P(lower bound > true recall) was **≤ 1.5%** in every
  scenario (nominal 2.5%). The method is retained.
- **Robustness rule added to H1:** the point estimate must also be ≥ 10% with
  the 10 images holding the most unfamiliar objects removed.

**False-pass rate and power of H1** (lower bound ≥ 10% **and** the robustness
rule):

| True recall | ICC 0.2 | ICC 0.5 |
|---|---|---|
| 0.08 or 0.10 | 0–0.3% pass | 0–0.3% pass |
| 0.15 | 89% | 59% |
| 0.20 | about 100% | about 100% |

**Scope of the conclusion.**
- **Supported:** a statement about recall of the listed unfamiliar items
  pooled.
- **Not supported:** per-item statements (wallet 7, medicine 7, keys 24
  holdout objects) remain descriptive.
- **H2–H4** use the same paired percentile bootstrap. Familiar objects are far
  less clustered (17,039 in 3,037 images). H4's events are counted per image
  and paired, and its direction of interest is the upper bound, so the
  observed upper-tail under-coverage is a known risk. A1 accepts it only
  together with the H4 non-inferiority margin and the H5 event minimum. It is
  reported, not hidden.

## A1.7 Lab (check 7)

**Code.** `second_sight_lab/x4.py`, wired as `x4-setup`, `x4-run` and
`x4-preflight`:
- vocabulary and the six-status classifier, applied identically to both arms;
- live emulation (top 10, abstention between 0.25 and the naming threshold);
- calibration and DEV futility rules;
- per-image counts, the paired bootstrap, the A1 gates;
- pinned-file verification, a byte-capped verified downloader, the network
  block and the ultralytics patches;
- the environment audit, output-schema checks, a supervisor with the
  20% floor and hard wall-time limits, the setup and preflight stages.

**Tests.** `tests/test_lab_x4.py` (synthetic): 29 tests, together with the 6
design and 34 X2a tests (69 in total), all passing. The full repository suite
shows the same 49 missing-module errors as before (ultralytics, cv2, lap,
scipy and pycocotools are not installed outside `.venv-x4`).

**Refusals in place:**
- every stage refuses while `PREFLIGHT_APPROVED` / `FULL_RUN_APPROVED` is
  `False` or a model SHA-256 is unpinned;
- model stages refuse to run unsupervised.

**Not implemented yet** (full-run only; written and tested before any full
run): the `x4-embed` / `x4-infer` / `x4-calibrate` / `x4-score` stage
wrappers around the tested functions, including AccessLog sealing of the
holdout. The preflight does not need them.

**Preserved.** All X1, X2a and X3 files, archives and approvals are
unchanged. E3's flag is untouched.

## A1.8 Technical preflight (check 8)

**Scope.**
- **20 DEV images**, fixed by rule: the 20 DEV ids with the smallest
  SHA-256(`"ss-perception-001-x4-preflight-v1:<id>"`). No outcome is involved
  in choosing them.
- **No HOLDOUT image** is downloaded, read or inferred.

**Steps:**
1. `python3 -m second_sight_lab x4-setup preflight`:
   - create `.venv-x4` from `requirements-x4.txt` (hashes, no deps, wheels
     only, no cache);
   - rebuild the CLIP tar from the pinned commit, check its SHA-256 and
     install it `--no-deps`;
   - `pip check`, where only the two deliberately excluded packages may be
     reported;
   - download and verify the weights, encoder and 20 images against pinned
     or archived SHA-256;
   - environment audit inside the venv (no banned packages, every version
     pinned, `torch.version.cuda is None`);
   - record bytes downloaded and disk used against the 0.75 GB / 2.5 GB caps.
2. `python3 -m second_sight_lab x4-run preflight x4-preflight` (supervised,
   20% floor, 30 min cap):
   - re-audit the environment;
   - embed the 96 prompts under the network block, save the NPZ and record
     its SHA-256;
   - load the model with the NPZ and check the names equal the frozen 96;
   - cache inference on the 20 images (conf 0.001, `max_det` 300, `imgsz`
     640, CPU), network blocked;
   - schema checks;
   - record the head type, inverted or non-finite box drops, per-image
     latency (first, median, p95, max), torch threads, peak RSS and disk use;
   - project the full-run time.

**Reported:** pass or fail of each check, and the cost figures.

**Not reported or computed:**
- any match against LVIS;
- any precision, recall, label count or score distribution;
- any threshold.

The preflight cache is discarded. Its embedding NPZ hash is recorded, and the
full run recomputes it and must match it.

**Stop on:**
- any hash mismatch, network attempt, install attempt, schema failure or
  resource abort;
- download > 0.75 GB, disk > 2.5 GB or wall time > 30 min;
- a projected full-run inference time > 90 min.

## A1.9 Revised gates (summary)

| ID | Gate |
|---|---|
| H0 | Validity: all hashes (wheels, CLIP tar, weights, encoder, NPZ, images, LVIS, archive), split digests, NPZ hash committed before image inference, no holdout access before the calibration commit |
| H1 | Unfamiliar recall: lower bound ≥ 10% **and** ≥ 10% without the 10 most crowded images |
| H2 | Familiar recall difference: lower bound ≥ −2 points |
| H3 | Verified-correct share and resolved precision, both with lower bound ≥ −2 points; unfamiliar verified share ≥ B0 − 5 points; one-sided failure → INCONCLUSIVE |
| H4 | Confirmed-wrong and possible-wrong per-image ratios, upper bounds ≤ 1.10; confirmed > 1.10 → FAIL; possible > 1.10 → INCONCLUSIVE |
| H5 | Resolved share ≥ 50% per arm, within 10 points; ≥ 100 resolved unfamiliar detections; ≥ 50 confirmed-wrong B0 events; otherwise INCONCLUSIVE |

## A1.10 Approval requested now (preflight only)

1. **The two model digests** from the official release information, by
   either route:
   - (a) you copy the SHA-256 shown for `yoloe-26s-seg.pt` and
     `mobileclip2_b.ts` on the ultralytics/assets **v8.4.0** release page;
   - (b) you allow this session to read `ultralytics/assets` release metadata
     (a permission rule for `add_repo`).

   They are committed to `x4_design.py` before any download.
2. **Preflight downloads and installation**, per A1.3: about 0.69 GB, cap
   0.75 GB.
3. **Preflight execution**, per A1.8: 20 DEV images, 30 min cap, `X4_RULE`.

The full evaluation is **not** requested. It needs a separate approval after
the preflight report, together with the remaining stage wrappers.

---

# A2 (2026-11-12): limited preflight approval — halted at digest verification

**Approval received** (conditional): verify both model digests from read-only
public release metadata, with no additional repository access, and stop if
`yoloe-26s-seg.pt` cannot be independently verified. Then downloads ≤ 0.75 GB
from approved hosts only, and one 20-image DEV preflight (30 min, CPU, 20%
floor). The previously declined CDN host is not to be requested again.

**Outcome: STOPPED before any download.** Nothing was installed, downloaded,
loaded or inferred, and no holdout or DEV image was touched.
`PREFLIGHT_APPROVED` stays `False`.

**Digest checks:**

| Asset | Result |
|---|---|
| `mobileclip2_b.ts` | SHA-256 `35d7f213e4d75f38514e4656ad3cb91158bd33e3805d8ac349f23b186f66982f`, the official digest **as supplied by the owner**, pinned in `x4_design.TEXT_ENCODER`. Not re-read independently (same access limit as below). It will be checked against the file on download |
| `yoloe-26s-seg.pt` | **Could not be independently verified.** The SHA-256 stays unpinned, so every load and download still refuses |

**Official read-only channels tried for `yoloe-26s-seg.pt`:**

| Channel | Result |
|---|---|
| github.com release page `ultralytics/assets/releases/tag/v8.4.0` | HTTP 403 (session gateway: repository not attached) |
| `expanded_assets/v8.4.0` | HTTP 403 (as above) |
| `releases.atom` | HTTP 403 (as above) |
| api.github.com `releases/tags/v8.4.0` | HTTP 403 (as above) |
| Public git tree of `ultralytics/assets` (anonymous, `b64813c`; tag v8.4.0 → `dcececeb`) | 700 files, no checksum or manifest file; release digests are not stored in git |
| Ultralytics source and docs (`ultralytics/ultralytics` `c0d37da`): `utils/downloads.py`, `utils/checks.py`, `nn/text_model.py`, `docs/en/models/yoloe.md`, `docs/en/models/yolo26.md` | no published digest (no 64-hex values) |
| CDN headers (HEAD) | ETag `0x8DE9B8C79D1133D` and Last-Modified 2026-04-16 only; no Content-MD5 for this multi-block blob |
| docs.ultralytics.com | not reachable from this session |

Additional repository access was not requested, per the approval.

**Dependency host check (HEAD only).**
- `download.pytorch.org` serves the pinned CPU torch wheel directly
  (209,528,982 B).
- The preflight therefore needs no other PyTorch host; the declined CDN host
  was not requested.

**To resume the preflight** (owner's choice), either:
1. supply the official SHA-256 shown for `yoloe-26s-seg.pt` on the v8.4.0
   release page, as was done for the encoder; or
2. allow this session read access to `ultralytics/assets` release metadata.

The file's SHA-256 is then checked on download, and any mismatch stops the
run.

---

# A3 (2026-11-12): preflight unblocked; pins, retrieval change and an incident

**Approval.** The owner verified both model digests from the official release
metadata (`api.github.com/repos/ultralytics/assets/releases/tags/v8.4.0`) and
re-approved the preflight. Its terms are unchanged: 20 predetermined DEV
images, CPU only, 30 min, 20% memory floor, ≤ 0.75 GB downloaded. No holdout,
no threshold tuning, no vocabulary or gate change, no full run.

**Pins (from the owner-verified release metadata).**

| File | Bytes | SHA-256 |
|---|---|---|
| `yoloe-26s-seg.pt` | 31,072,171 | `48f24206bc8680d60cbbfa296b0140da849669b9515058b72f5a945142df0654` |
| `mobileclip2_b.ts` | 253,794,476 | `35d7f213e4d75f38514e4656ad3cb91158bd33e3805d8ac349f23b186f66982f` |

- The sizes equal the 2026-11-11 HEAD observations.
- The release endpoint is still refused to this session, so the digests rest
  on the owner's verification, and every file is re-hashed before use.
- Recorded in `x4_design.py` and in the `requirements-x4.txt` header.

**Retrieval change (no dependency change).**
- The CPU index links its wheels on `download-r2.pytorch.org`, which is not an
  approved host.
- `x4-setup` therefore fetches the two pinned wheels **directly** from
  `download.pytorch.org`: torch 209,528,982 B, torchvision 1,715,515 B; same
  files, same pinned SHA-256.
- It installs from a local wheelhouse with PyPI as the only index.
- The 39 pins and hashes are unchanged; a test checks that the derived
  requirements equal them.

**Incident: setup started unintentionally from the test suite.**
- `test_setup_refuses_without_approval` called the real `x4.stage_setup`, and
  relied on `PREFLIGHT_APPROVED = False`.
- After the flag was set in the working tree, the routine test run executed
  the real setup for about 2 minutes (04:54:30–04:56:30 UTC), before the run
  was stopped by hand. It:
  - downloaded both torch wheels from `download.pytorch.org`;
  - installed the pinned set into `.venv-x4`;
  - fetched and built the CLIP tar;
  - downloaded the weights and the encoder;
  - downloaded 3 of the 20 preflight DEV images.
- It used only approved hosts, through the hash-checking downloader.
  **Nothing was loaded or inferred.**

**Independent re-check** (system `sha256sum`, not the project code):

| Fetched | Result |
|---|---|
| weights | `48f24206…0654` (matches) |
| encoder | `35d7f213…982f` (matches) |
| torch | matches the pin |
| torchvision | matches the pin |
| CLIP tar | `1cde5412…8ba2` (matches) |
| 3 images | each equal to the archived Phase 1 hash |
| `.venv-x4` | exactly the 39 pinned distributions plus `clip` 1.0 and pip; no unpinned or CUDA package |

- **Network bytes:** about 682 MB, within the 0.75 GB cap. The preflight's
  remaining downloads are the 17 other DEV images (about 3 MB); verified files
  are reused, not re-fetched.
- **Fix:** the refusal tests now force both approval flags off and make any
  real download or subprocess fail the test.
- **Holdout:** untouched.

## A3 preflight run log (engineering feasibility only; not evidence about accuracy)

**Outcome: TECHNICAL PREFLIGHT PASSED.** Every check passed, and no stop
condition triggered.
- No output was matched against LVIS.
- No label count, score distribution, precision, recall or threshold was
  computed or looked at.
- The detection cache (SHA-256 `21b63c0e…`) was deleted unopened, per A1.8.

| Stage | Run | Result |
|---|---|---|
| `x4-setup preflight` (04:58:22–04:58:35 UTC) | (no run directory; output in this log) | Reused the verified files; fetched 17 more DEV images; `pip check` reports only the two deliberately excluded packages; environment audit clean; disk 2,109,327,014 B (cap 2.5 GB) |
| `x4-run preflight x4-preflight` | supervisor `20261112T045849634339Z-x4-supervisor-c8aa3150` → `20261112T045853690733Z-x4-preflight-d4ec4d6f` | exit 0, no abort, authoritative (commit `69c611b`, clean tree) |

**Measured** (this container: Intel Xeon 2.1 GHz, 4 vCPU, 13.7 GB cgroup
limit, no swap; not the target device).

| Item | Value |
|---|---|
| torch | 2.15.0+cpu, `torch.version.cuda = None`, 3 threads |
| Text encoder | `mobileclip2_b.ts` loaded offline (network blocked in-process); **96 prompts embedded**, NPZ SHA-256 `86b9364b716d77a6b0cf63fd0cc61d7828f5749a07185b2a160e9001ac4f415f` |
| Model | `yoloe-26s-seg.pt` loaded from the verified local file; prompt NPZ loaded; class names equal the frozen 96; head `YOLOESegment26` (default NMS path) |
| Inference latency (20 DEV images, conf 0.001, `max_det` 300, `imgsz` 640) | first image 0.403 s; then median **0.172 s**, p95 0.333 s, max 0.335 s |
| Output schema | 0 problems; 0 inverted or non-finite boxes |
| Peak RSS (child) | **2,268 MB**; minimum free memory 78% (floor 20%) |
| Wall time | setup 13 s; preflight 15 s supervised (cap 30 min) |
| Projected full-run inference | 4,809 × 0.172 s ≈ **827 s (13.8 min)**, under the 90 min stop rule |
| Network downloads (total, including the A3 incident) | about **0.685 GB**: wheels 396,776,982 B, weights 31,072,171 B, encoder 253,794,476 B, images 3,225,061 B, CLIP git fetch < 5.5 MB (cap 0.75 GB) |
| Disk | `.venv-x4` 1.51–1.60 GB, models 0.285 GB, lab cache 0.221 GB (mostly the wheelhouse), images 3.2 MB; about 2.1 GB at peak (cap 2.5 GB) |
| Network attempts during embedding or inference | none (any attempt would have raised `NetworkBlocked`) |
| Warnings | `torch.jit.load` FutureWarning (deprecation only) |

**Not measured:** CPU time separately from wall time; M2 or wearable
latency; anything about accuracy.

**Deviation from the A1 estimates.** Peak RSS of 2.27 GB is above the A1
preflight estimate of 1–1.5 GB. It is still within the ≤ 3 GB full-run
estimate and far from the memory floor.

**Evidence.** `research_evidence/ss-perception-001-x4/preflight-v1/`
(tar.xz SHA-256 `387d2d15…c53f`): both run directories and the
`.venv-x4` package list.

**Holdout:** untouched. **Full run:** not started; `FULL_RUN_APPROVED`
stays `False`.

---

# A4 (2026-11-12): full-evaluation procedure (written before any DEV or HOLDOUT output)

**Approval.** The owner approved finishing the lab and one controlled full
evaluation, with these limits:
- DEV first, then a single HOLDOUT evaluation, only if DEV qualifies;
- cumulative X4 downloads ≤ 2.0 GB, including what was already fetched;
- ≤ 120 min of execution;
- CPU only, 20% memory floor;
- no tuning on HOLDOUT, and no change to the model, prompts, thresholds,
  taxonomy, split or gates.

**Unchanged.**
- The rule code in `x4.py` (statuses through `gates`) is byte-identical to
  `dc55f8f`.
- The 96 prompts, the X2a taxonomy, the split (DEV `e104ad64…`, HOLDOUT
  `8847130f…`) and gates H0–H5 (A1.5, A1.6, A1.9) are unchanged.
- `x4_design.py` differs from `b94dc11` only by the two model digest pins
  (A3).

## A4.1 Procedural changes (no rule change)

**1. Images are fetched individually, DEV first.** This replaces the A1 plan
to download the 815.6 MB val2017 zip.
- Each image comes from the Phase 1 S3 source and is checked against the
  archived per-image SHA-256.
- Only the 4,809 covered images are needed. That is the minimum download, and
  it means HOLDOUT images are not even downloaded unless DEV qualifies.

**2. The prompt embeddings are reused, not regenerated.**
- `x4-embed` recomputes the 96 embeddings offline.
- They must equal the frozen A3 preflight NPZ (`86b9364b…`): byte-identical,
  or array-identical. Otherwise the run stops.
- The frozen NPZ is then the only one used.

**3. Inference is resumable and chunked.**
- Chunks of 100 images, each with its SHA-256 in a progress ledger.
- A rerun reuses only chunks whose image list and hash still match.
- Every scoring stage re-hashes every chunk, and checks that every image
  belongs to the stated split.

**4. Ledgers.**
- **Time:** the cumulative wall time of all full-kind supervised stages
  (fetch, embed, infer, calibrate, score) is capped at 7,200 s. Each stage's
  hard limit is the remaining time.
- **Downloads:** the cumulative cap of 2.0 GB counts everything X4 fetched
  before, at 690,357,330 B: wheels, model files, 20 images, and an upper bound
  for the CLIP git fetch.
- **Disk:** free disk is checked before each fetch.

**5. Holdout seal.**
- **The calibration record.** `x4-calibrate` writes its results, and the
  calibration record `research_evidence/ss-perception-001-x4/calibration-v1.json`
  (thresholds, target, futility, qualifies, run hash) must be **committed**
  before any HOLDOUT stage.
- **Refusals.** `x4-fetch holdout`, `x4-infer holdout` and `x4-score` refuse
  unless that file is tracked and unmodified in Git, matches its calibration
  run, and records `qualifies: true`.
- **Access log.** Every HOLDOUT read is logged (`AccessLog`, purpose
  `holdout_final`). The scoring access uses the fixed decision id
  `SS-PERCEPTION-001-X4-holdout-v1`, so scoring can happen **once**.
- **H0 additionally fails if** the HOLDOUT inference started before the
  calibration commit, or any HOLDOUT access predates it.

**6. A3 regression guard.**
- `x4-setup` runs only when the `x4-setup` command itself sets a confirmation
  variable.
- No test sets it. Tests replace every download, subprocess (other than
  read-only git), model load, embedding and inference call with a failing
  mock.
- A test shows the supervisor imports no model code.

**7. Calibration fast path.**
- The 91-threshold DEV sweep uses an exact equivalent of summing the frozen
  `x4.image_counts` over images at each threshold.
- A randomised synthetic test shows equality at every threshold tested.
- The thresholds, the DEV results and every HOLDOUT figure use the frozen
  functions directly.

## A4.2 Known limitations (restated before outputs)

- **The benchmark is not independent.** LVIS minival is a public benchmark on
  which YOLOE's authors published zero-shot results. Checkpoint selection on
  it is possible, so E1's results may be optimistic. The holdout is protected
  inside this study, not externally unseen (A1.4).
- **LVIS is incomplete.** Unannotated objects are never counted as errors.
  Unresolved detections are reported separately, count against the
  verified-correct share, and bound the "possible wrong" rate (A1.5).
- **Unknown objects are reported, not penalised.** Abstentions ("an object",
  no name) are not named and are never scored as wrong labels.
- **Scope.** COCO photographs, not the Second Sight camera. Per-frame, with no
  tracker or speech. No navigation or safety claim.

## A4.3 Lab and tests

- `second_sight_lab/x4_stages.py`: fetch, embed, infer, calibrate, score, the
  ledgers and the seal.
- CLI: `x4-run full <stage> [args]`.
- `tests/test_lab_x4_stages.py`: 14 synthetic tests.
- **X4 and X2a tests:** 86 pass under the system Python and under `.venv-x4`.
- **Full suite:** the same 49 missing-module errors as before, and no
  failures.

## A4 run log, part 1: deviation D1 (CLI fall-through into E3; E3 did not run)

**What happened.**
- The A4 CLI edit replaced, instead of preceding, the
  `elif args.command == "ss005-e3":` line. E3's stage call therefore became
  the tail of the X4 stage branch.
- The first full-run stage, `x4-fetch dev` (supervisor
  `20261112T131014799262Z-x4-supervisor-bb99df5d`, 58.1 s), completed and
  finalised its run (`20261112T131020866810Z-x4-fetch-a066580a`, verified,
  authoritative). The CLI then called `ss005_e3.stage_e3`.
- **E3's own gate refused immediately** ("has not been approved, so E3 will
  not run"), and the stage exited with code 1.

**E3 did not run.** It created no run directory, access-log entry or cache.
`LINUX_AMENDMENT_APPROVED` stays `False` and was not modified.

**Fix** (commit after this note).
- The `elif` line is restored.
- A new dispatch test checks that every X4 command calls exactly one stage
  and never E3, and that `ss005-e3` still reaches only its own gate.
- The fetch run is kept. It is complete and verified:
  - 1,225 images fetched, 199,483,346 B, each matching the archived hash;
  - all 1,245 DEV images present;
  - cumulative X4 downloads 889,840,676 B;
  - 58.1 s counted in the time ledger.

## A4 run log, part 2: STOPPED at the embedding integrity check (before any DEV inference)

**The run.** `x4-embed` (supervisor
`20261112T131240316211Z-x4-supervisor-83737f88`, 21.0 s, peak RSS 815 MB,
minimum free memory 91%) recomputed the 96 prompt embeddings offline. It
stopped with:

> recomputed prompt embeddings differ from the frozen preflight NPZ

This is the pre-registered A4.1 (2) stop. **No DEV inference ran.** No
detector output exists for DEV or HOLDOUT, the HOLDOUT is untouched, and the
frozen NPZ was not installed.

**Read-only diagnosis.** It compares the two embedding files only; they
contain no detector output.

| Field | Frozen (A3 preflight) | Recomputed | Result |
|---|---|---|---|
| `names` | the 96 prompts | the 96 prompts | identical |
| `model` | `yoloe-26s` | `yoloe-26s` | identical |
| `embeddings` | float32 (1, 96, 512) | float32 (1, 96, 512) | not bitwise equal: all 96 rows differ, max \|diff\| **8.94 × 10⁻⁸**, minimum cosine 0.99999994 |

**Interpretation.**
- The differences are at float32 rounding level: ordinary CPU floating-point
  non-determinism between processes (thread scheduling, math-kernel paths).
- They are not a change in prompts, encoder or model, and the encoder file
  hash was verified.
- Under the frozen rule this is nevertheless a stop. The tolerance is not
  relaxed after the result.

**Resources so far** (full-run ledgers):

| Item | Value |
|---|---|
| Time | 79.1 s of the 7,200 s cap |
| Downloads | 889,840,676 B of the 2.0 GB cap |
| Disk | about 2.3 GB |

**An owner decision is needed before X4 continues.** No option changes the
detector, prompts, thresholds or gates.
1. **Pre-specified tolerance.** Accept a recomputation that matches names and
   model exactly, with max \|diff\| ≤ 1 × 10⁻⁶. Inference would still use
   the frozen preflight NPZ (`86b9364b…`) as planned, so no output depends on
   the recomputed copy.
2. **Deterministic recomputation.** Retry once with a fixed thread count
   (`torch.set_num_threads(3)`, as in the preflight) and the deterministic
   flag, requiring bitwise identity. If it differs again, fall back to 1 or 3.
3. **Drop the recomputation.** Use the frozen NPZ, verified by its SHA-256
   alone.

---

# A5 (2026-11-12): embedding integrity gate tolerance (post-registration change to a technical gate)

**Status.** A **post-registration** change to one technical integrity gate.
- **When it was made:** after observing the A4 embedding difference
  (max |diff| 8.94 × 10⁻⁸), and **before any DEV inference or detection
  outcome existed**.
- **Who approved it:** the owner, choosing option 1 of the A4 stop.
- **What it does not change:** detection thresholds, prompts, datasets,
  taxonomy, split, scoring rules, H0–H5, DEV stopping rules and production
  behaviour are all untouched. It is not evidence about recognition accuracy.

**Old rule (A4.1 (2)).** The recomputed embeddings had to be byte- or
array-identical to the frozen preflight NPZ.

**New rule (`x4_stages.embedding_check`).** All of:
1. **Frozen NPZ:** it keeps its pinned SHA-256 `86b9364b…`.
2. **Assets:** the model (`48f24206…`) and text-encoder (`35d7f213…`)
   files match their pinned SHA-256.
3. **Prompts:** both files hold exactly the 96 frozen prompt names, in order,
   with model tag `yoloe-26s`.
4. **Arrays:** both are float32 with shape (1, 96, 512), and all values are
   finite.
5. **Tolerance:** elementwise max |diff| ≤ **1 × 10⁻⁶** absolute, rtol = 0.
6. **Record:** the actual max |diff| and minimum cosine are always recorded.

**Inference uses only the ORIGINAL frozen preflight NPZ.** It is copied to
`prompts-frozen.npz` and re-hashed. The recomputed embeddings are never
substituted. The recomputation is **not** described as bitwise reproducible;
`embed.json` records `bitwise_identical` and `byte_identical_file`
explicitly.

**Safety verification.**

| Check | Status |
|---|---|
| Synthetic tests | Accepted rounding difference; difference above tolerance; absolute rather than relative tolerance; altered prompt order; altered prompt text and model tag; altered asset hash; tampered frozen NPZ; NaN and Inf; shape and dtype mismatches; the stage installing the original NPZ |
| Routing test (end to end) | `x4-run full <stage>` builds a child command for exactly that X4 stage in `.venv-x4` with the remaining-time limit, and the child routes to exactly that stage. E3 and X2a are mocked to fail if reached |
| Tests in the pinned `.venv-x4` | X4 and X2a 100 tests pass; also under the system Python |
| Full repository suite | only the usual 49 missing-module errors |
| D1 record | preserved unchanged |

## A5 run log: DEV evaluation — STOPPED by the pre-registered DEV futility rule (HOLDOUT sealed)

**Outcome: NOT PROMISING at DEV.**
- Pre-registered futility rule 3 (section 9 and A1) applied: **no `t_U`**.
- The calibration record is committed with `qualifies: false`.
- Every HOLDOUT stage now refuses. No HOLDOUT image was downloaded, read or
  inferred, and the access log holds only the DEV tuning access.
- This is a DEV development result on public COCO photographs. It is not
  evidence about recognition in real use, and it is not a HOLDOUT result.

| Stage | Run | Time | Peak RSS | Min free | Result |
|---|---|---|---|---|---|
| x4-fetch dev | `…131020866810Z-x4-fetch-a066580a` | 58.1 s | 1,273 MB | 89% | 1,225 images, 199,483,346 B, hashes match (D1: exit 1 from the E3 fall-through after completion) |
| x4-embed (A4 rule) | `…131240436014Z-x4-embed-0db7d8e8` | 21.0 s | 815 MB | 91% | stopped: not bitwise equal (A4 run log part 2) |
| x4-embed (A5 rule) | `…133451763840Z-x4-embed-59662e6b` | 13.0 s | 815 MB | 91% | **pass**: max \|diff\| 8.94 × 10⁻⁸ ≤ 1 × 10⁻⁶; min cosine 0.99999999999997; not bitwise identical; original frozen NPZ `86b9364b…` installed |
| x4-infer dev | `…133526150774Z-x4-infer-31ea7eba` | 328.4 s | **2,524 MB** | **78%** | 1,245 images in 13 hash-ledgered chunks, head `YOLOESegment26`, median 0.223 s per image, 6 inverted or non-finite boxes dropped and counted |
| x4-calibrate | `…134057038376Z-x4-calibrate-a9b05134` | 8.0 s | 1,417 MB | 83% | `t_F` 0.79, **`t_U` none**, futility NOT PROMISING |

All runs are verified and authoritative, from commit `76b2386`.

**Totals.**

| Item | Used | Cap |
|---|---|---|
| Time (full-run ledger) | 428.5 s | 7,200 s |
| Downloads (cumulative X4) | 889,840,676 B | 2.0 GB |
| Disk | about 2.23 GB | — |
| Memory floor | never approached | 20% |

**Calibration** (DEV, the A1 verified-correct share).

- **Target P\*** = YOLO11n's DEV verified-correct share: **38.62%** (1,281
  verified correct of 3,317 non-ambiguous named claims).
- **`t_F` = 0.79**, the lowest threshold where E1's familiar-prompt verified
  share reaches P\* (38.88%).
- **`t_U`: none.** At no grid threshold with ≥ 30 resolved
  unfamiliar-prompt detections did E1's unfamiliar verified share reach
  38.62%.
  - Best eligible value: 26.5% at 0.67 (31 resolved).
  - At 0.79 it was 27/70 = 38.57% with only 27 resolved (below the 30
    minimum).
  - `u_calibratable` was true, so this is NOT PROMISING, not INCONCLUSIVE.

**DEV results** (descriptive; no HOLDOUT gate is evaluated).

| DEV, 1,245 images | YOLO11n (B0) | YOLOE-26S (E1) at `t_F` 0.79, `t_U` none |
|---|---|---|
| Named claims | 3,473 | 2,141 |
| Familiar-object recall (5,337 objects) | **24.5%** | **15.1%** |
| Unfamiliar-object recall (482 objects) | 0% (cannot name them) | **0%** (unfamiliar prompts never named: no `t_U`) |
| Verified-correct share | 38.6% | 38.9% |
| Resolved precision C ÷ (C + W + F + L) | 93.9% | 96.5% |
| Resolved share of named claims | 39.3% | 38.5% |
| Confirmed wrong (W + F) | 24 | 9 |
| Possible wrong (+ unresolved) | 1,976 | 1,230 |
| Unresolved (annotation incompleteness) | 1,952 | 1,221 |
| Ambiguous | 156 | 96 |

**E1 unfamiliar-prompt behaviour on DEV** (unscored descriptive curve; the
naming threshold applied to both kinds).

| Threshold | Unfamiliar verified share | Resolved | Unfamiliar recall |
|---|---|---|---|
| 0.25 | 20.1% | 65 | 13.1% |
| 0.45 | 22.5% | 45 | 9.3% |
| 0.55 | 23.0% | 37 | 7.7% |
| 0.79 | 38.6% | 27 | 5.6% |

**Reading** (development evidence only).
- **Unfamiliar items.** E1 does locate and name some of them (13% recall at
  0.25), but its unfamiliar names are verified correct far less often than
  YOLO11n's names. At YOLO11n's reliability level, they cannot be announced.
- **Familiar objects.** Matching YOLO11n's verified share needed a 0.79
  threshold, which lowered familiar recall from 24.5% to 15.1%. H2 was not
  evaluated, because DEV stopped first.
- **More correctly recognised objects, at equal reliability: not
  demonstrated on DEV.**
- **Annotation incompleteness dominates.** About 61% of named claims in both
  arms are unresolved, as X2a found.

**Seal check.**
- `calibration-v1.json` records the run hash
  `2bda18ce1de7974bb25e65bf9f2be7a901dea721c3312f5477ab640b1470323a`.
- After commit, `x4_stages.calibration_record()` refuses with "DEV did not
  qualify", so `x4-fetch holdout`, `x4-infer holdout` and `x4-score` cannot
  run.

**Evidence.** `research_evidence/ss-perception-001-x4/dev-v1/` (tar.xz
4,538,468 B, SHA-256 `470c6fe2ecad5568d30c3ed9cd9c4b14b6a657f2f42dc17089249cdb724b7b0f`,
41 files). It holds every full-run directory (including the failed embed and
the D1 fetch), the access log, the 13 DEV cache chunks, and the frozen and
recomputed embedding NPZ files.
