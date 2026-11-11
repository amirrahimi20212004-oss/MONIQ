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
