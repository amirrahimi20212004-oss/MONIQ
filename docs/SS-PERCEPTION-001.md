# SS-PERCEPTION-001: open-world object recognition (research plan)

Status: **plan, with X1 approved and pre-registered (section 8).**
Sections 1–7 were written before any X1 approval and are kept as written.
Section 8 records the approvals and freezes X1 before any output. No
runtime, threshold, tracker or memory change was made. No private recording is
present in, or was sent to, the Codespace. The E3 gate
(`LINUX_AMENDMENT_APPROVED = False`) is unchanged.

The system is experimental and is not validated for navigation or mobility
safety. Nothing in this plan changes that.

**Evidence labels** (as in SS-005):
- **[measured]**: our own authoritative runs.
- **[observed]**: read in this Codespace on 2026-11-10, no experiment.
- **[published]**: an author or vendor number, not reproduced by us.
- **[unverified]**: the assistant's background knowledge; must be checked
  against the primary source before any decision relies on it.
- **[hypothesis]**: not yet tested.

---

## 1. Starting point

### 1.1 The three problems, with the evidence behind each

| Problem | Evidence | What it rules out |
|---|---|---|
| **Confidently incorrect labels** | [measured] SS-004 E1 A: the visual check judged 20 of 23 S1 announcements incorrect, and 19 of those 20 had the same 3-strong (> 0.55) support as the correct ones. Bedding is "tie" above 0.55; the toilet roll is "toilet". On COCO, about 1 in 5 live-setting detections scoring 0.55–0.65 is wrong (SS-003 Phase 1) | Any rule built only on detector confidence or temporal agreement (SS-004 B, C; SS-005 §1) |
| **Missed objects** | [measured] COCO val2017 at the live setting: recall cell phone 24%, cup 26%, bottle 21%, chair 18%, book 1.6%. Small-object recall about 5%. "Low confidence" is the largest miss cause. On S1 the dark phone's best "cell phone" score is 0.08. Keys, wallets, glasses, doors, stairs and toilet paper have no COCO class at all | Lowering the threshold: SS-004 B raised phone coverage mostly under wrong labels ("tie", "remote", "skateboard") |
| **Unstable object identities** | [measured] SS-004 E2 B′ bt:116: weak outputs carried an announced record from the toilet roll onto the phone with no step below IoU 0.37. Class flips on confirmed records rose from 1–3 (A) to 20–27 (B) | Geometry-only continuity rules; label transfer through the tracker without new recognition evidence |

The SS-005 diagnosis stands: **the bottleneck is recognition, not tracking
policy.** This plan therefore puts verification and unknown handling first,
detector strength second and identity third, while designing all three
against the SS-005 §6 module architecture.

### 1.2 What exists and what is blocked

- **Lab** (`second_sight_lab/`): run directories with manifests and `verify`,
  a detection cache with posthoc filtering and ByteTrack replay, the COCO
  evaluation path (pycocotools cross-checked against the lab scorer),
  operating-point, miss-cause and calibration analysis, TrackEval-validated
  tracking metrics, sealed-holdout access logging, and the Linux resource
  monitor (`resources_linux.py`).
- **E3** (Moondream verifier on the 68 S1 claims) is **not completed**. Both
  Mac attempts hit the pre-registered memory abort. Running it in the cloud
  needs three separate decisions: amendment A1, transfer of private
  recordings, and installing Ollama with Moondream (`docs/SS-CLOUD-002.md`).
- **Codespace** [observed]:
  - The `.venv` interpreter (Python 3.13.5) has every pinned runtime and lab
    package, and `pip check` passes. torch is `2.15.0+cpu` with no CUDA.
  - The machine is 4 vCPU (2 physical cores, AMD EPYC 7763) with 16 GB of RAM
    and 25 GB of free disk.
  - The cgroup v2 memory limit is `max`: no container limit, so the VM's
    16 GB applies. Swap is 0 (`container_can_swap: false`). PSI is available.
  - At rest, about 11 GB is available. About 4.5 GB of cgroup usage is the
    editor and agent tooling.
  - `resources_linux.readiness()` reports `ready: True` with no problems.
    This was a read-only check. It does not approve A1.
  - Not present: model weights, COCO, `lab_results/`, `lab_cache/` and
    recordings.

**Consequence.** The only evidence the cloud can produce without a
private-data decision is evidence on **public** data. The Codespace CPU is also
not the target device. Every latency measured here is a relative cost, and the
M2 (or later wearable hardware) must be re-measured before any runtime claim.

### 1.3 Constraints carried forward

- **Runtime.** The live runtime (`second_sight.py`, `second_sight_v03.py`,
  `second_sight_core/`) is not modified by any stage before stage 6
  (section 6). All work is lab-only.
- **Evidence.** Historical docs, runs and caches are never edited or
  regenerated. New results go in new run directories and new documents.
- **Pre-registration.** Each experiment's procedure, decision rule and gates
  are committed before its first output, with no tuning after seeing results.
  COCO val2017 is an already-used public benchmark: it is development evidence
  and a sanity check, never a holdout.
- **Linux resources.** "No inference may run on Linux" until A1 or an
  equivalent rule is approved and committed (SS-CLOUD-002). This plan does not
  work around that gate. Every cloud experiment below assumes the approved
  Linux rule and runs under `LinuxResourceMonitor`.
- **Privacy.** Private recordings stay on the Mac unless you decide
  otherwise. No cloud API (hosted VLM, hosted detector) ever receives
  Second Sight imagery.

---

## 2. Candidate families compared

The SS-005 §3 table (YOLO11s/m, D-FINE / DEIM, RF-DETR, YOLOE, YOLO-World,
Grounding DINO, OWLv2, CLIP / SigLIP / MobileCLIP, DINOv2, Moondream) remains
the base. Newer candidates are added below, **all [unverified]**: their
existence, licence, size and support in the installed ultralytics 8.4.192 must
be checked against primary sources in stage 0 before any shortlist.

### 2.1 By role and by problem addressed

| Role (SS-005 §6 module) | Options | Confident wrong labels | Missed objects | Unstable identity | CPU fit | Main risk |
|---|---|---|---|---|---|---|
| **Stronger closed-set detector** (1) | YOLO11s/m; YOLO26n/s [unverified: NMS-free, in ultralytics 8.4]; D-FINE-N / DEIM-N / DEIMv2-N; RF-DETR-N/S | Partly: fewer COCO confusions | **Yes, within the 80 COCO classes**; small objects need a larger input size or tiling | Indirect: steadier scores mean fewer flips | Good for N/S sizes | Same taxonomy. Wrong-name behaviour on non-COCO objects persists |
| **Open-vocabulary detector** (1) | YOLOE-11/26 text-prompted and prompt-free; YOLO-World v2; offline only: OWLv2, Grounding DINO, SAM 3 concept prompts [unverified] | Can make it **worse**: a larger vocabulary gives more ways to be wrong | **Yes, for non-COCO classes** in principle; low zero-shot AP on rare classes [published, SS-005] | — | YOLOE fits; the others are offline only | Vocabulary presence is not reliability. Needs per-class measurement |
| **Segmentation** (1, 3, 4) | YOLO-seg heads (same cost as detection); box-prompted SAM 2-tiny / MobileSAM / EfficientSAM on candidates only [unverified sizes] | Indirect: background-masked crops make a cleaner verifier input [hypothesis] | No | **Yes** [hypothesis]: mask-appearance and mask-overlap gates are stricter than box IoU against the bt:116 transfer. Screen containment uses masks | YOLO-seg yes; SAM-family per candidate only | Extra latency. Masks of thin or transparent objects are unreliable |
| **Visual verifier** (2) | CLIP-family zero-shot: OpenCLIP, SigLIP 2, MobileCLIP 2 [unverified]; DINOv2/v3 kNN on exemplars; small local VLM (Moondream; others) | **Yes**, the most direct response, **if its errors are uncorrelated with the detector's** | No (it only filters); it can rename a proposal | Can re-confirm the label at each identity step | CLIP B-size: tens of ms per crop [hypothesis]; VLM: about 1.8 s per query [measured, M2 E3 partial] | Correlated errors; calibration of abstention; training-data overlap with benchmarks |
| **Unknown-object handling** (2, 6) | Explicit `unknown` outcome: verifier disagreement or abstention; low-margin or high-entropy class scores; class-agnostic objectness (prompt-free YOLOE or a detector's any-class score); "something on your right" wording | **Yes**: converts wrong names into honest "unknown" | Partly: reports an unnamed object instead of nothing | — | Cheap once a verifier exists | Over-abstention makes the device useless. Needs suppressed-correct accounting |
| **Identity and tracking** (3, 4) | ByteTrack (current); BoT-SORT with ReID (in ultralytics) [unverified for 8.4.192]; epoch splitting (B′ idea, without its weak admission); appearance-gated label transfer; enrolled-instance matching (DINO embeddings) | Prevents a wrong label moving between objects | — | **Yes** | ReID embedding per track | Needs video ground truth with IDs, which we do not have yet |

### 2.2 What each problem most needs

1. **Confidently incorrect labels → verifier + `unknown` (modules 2 and 6).**
   The one decisive unknown is **error independence**: does a differently
   trained model reject the detector's confident mistakes while keeping its
   correct claims? E3 asks this on our own claims; it is blocked. Section 4
   asks it on public data, with **independent** labels, which E3 never had.
2. **Missed objects → a stronger detector at the live operating point, and
   open-vocabulary detection only for named non-COCO targets.** Measure
   recall at the operating point we would actually ship, not AP. Small-object
   recall needs a larger input size or tiling, which costs latency.
3. **Unstable identities → appearance-gated identity hypotheses (module 4).**
   A label may move with a track only when new recognition evidence agrees.
   This needs video with persistent IDs, so it comes after SS-D1 or an
   approved public video set.

---

## 3. Evaluation design, shared by every stage

- **Operating point first.** The primary metrics are precision and recall at
  the live setting: conf > 0.55, `max_det` 10, single-label NMS, `imgsz` 640.
  AP is reported as a secondary sanity check against published numbers.
- **Claim-level verification metrics.** Each detection claim is classified,
  using ground truth, into exactly one of:
  - **TP:** IoU ≥ 0.5 with a same-class box.
  - **CONFUSION:** IoU ≥ 0.5 with a box of another class, and no same-class
    match. This is the "confident wrong label" case with an **independent**
    reference label.
  - **BACKGROUND:** no box at IoU ≥ 0.5. Reported separately, because COCO
    annotations are not exhaustive, so some of these are correct.
  - **IGNORED:** matches a crowd region.

  The verifier's output is SUPPORTED, REJECTED or UNCERTAIN.
- **Unknown handling.** Wrong-name rate on out-of-vocabulary objects, meaning
  objects whose category the detector cannot name; `unknown` recall; and
  suppressed-correct counts.
- **Identity.** IDF1, HOTA, ID switches, label flips per physical object, and
  **label-transfer events** (a label moving between ground-truth objects
  inside one track). All of these use the existing TrackEval-validated path.
- **Statistics.** Image-level or clip-level bootstrap, with Wilson intervals
  for rates. Frames are never treated as independent.
- **Cost.** Per-stage wall time, peak RSS and model size, on the Codespace
  CPU (relative) and later on the M2 (absolute).
- **Data ladder.**
  1. COCO val2017 (public, already used): mechanism and sanity evidence.
  2. LVIS annotations on the COCO val2017 images: out-of-vocabulary evidence.
  3. SS-D1 development part (private; SS-005 §5): our camera and failure
     cases.
  4. SS-D1 sealed holdout, used once.

  Only rungs 3 and 4 can support a runtime decision.

---

## 4. The smallest useful next experiment: X1

**SS-PERCEPTION-001 X1: crop-verifier error independence on COCO val2017
confusions, gated by a Linux reproduction of the Phase 1 detector path.**

### 4.1 Why X1, and why not something else

- It attacks the dominant failure, confident wrong labels, and asks the exact
  question E3 asks: does a second model disagree with YOLO on its confident
  mistakes?
- Unlike E3, it has **independent reference labels** (COCO ground truth for
  what the object really is) and enough confusion claims for useful
  intervals. E3 had 68 claims labelled by the assistant.
- It needs **no private data, no Ollama and no runtime change**, and it fits
  this Codespace with a wide memory margin.
- Stage A is needed for **every** later cloud experiment anyway: no Linux
  result may be pooled with Mac results until the detector path is shown to be
  equivalent.

Alternatives considered:
- **Re-running E3 on the Mac after freeing memory.** Free, and pre-registered
  already. But it is development-only, the labels are not independent, and it
  does not use the Codespace. It stays open as a parallel option (section 7).
- **A detector bake-off first.** This addresses missed objects but not the
  dominant failure, and several weights downloads would be needed. It is X3.
- **Stage A alone.** Smaller still, but it answers only a platform question.

### 4.2 Design (to be frozen in a pre-registration before any output)

**Stage A: Linux reproduction gate.**
- **Detector:** `yolo11n.pt`. Its SHA-256 must equal
  `0ebbc80d4a7680d14987a577cd21342b65ecfd94632bd9a8da63ae6417644ee1`.
- **Data:** COCO val2017 and `instances_val2017.json`. They must match the
  Phase 1 archive hashes and per-image manifest, stored outside Git.
- **Procedure:** the existing Phase 1 Second Sight detector path, unchanged.
- **Gate:** mAP@0.5:0.95 within ±0.3 of the Mac value, **38.68**. The
  live-setting per-class precision and recall for the 13 household classes
  are reported against the Mac values with their bootstrap intervals.
  Bitwise identity across CPU architectures is not expected; differences are
  reported, not tuned.
- **On failure:** stop, and report platform non-equivalence. Stage B does not
  run.

**Stage B: verifier.**
- **Sample:** every live-setting YOLO11n detection on val2017, classified as
  TP, CONFUSION, BACKGROUND or IGNORED (section 3).
- **Verifier:** one CLIP-family model, frozen in the pre-registration.
  - The default proposal is OpenCLIP ViT-B/32 (LAION-2B), because it is the
    smallest well-documented option on CPU [unverified size about 150 M
    parameters, about 600 MB in FP32].
  - SigLIP 2 B/16 is the alternative if its licence and size check out.
- **Crop:** the E3 rule, for comparability: 20% padding, minimum side 64 px,
  clipped to the frame, area-downscaled, no overlay.
- **Decision rule (fixed):**
  - Zero-shot over the 80 COCO class names, with the fixed template
    "a photo of a {label}."
  - **SUPPORTED** if the claimed label is the verifier's top 1.
  - **REJECTED** if the claimed label is outside the verifier's top 3.
  - **UNCERTAIN** otherwise.
  - The claimed label's softmax probability is also kept, for threshold-free
    analysis.
- **Primary measures:**
  - **Error independence:** the verifier's REJECTED rate among CONFUSION
    claims against its REJECTED rate among TP claims, overall and for
    detector scores of 0.75 or more (the confident-error regime).
  - **Separation against detector confidence:** the AUROC of the verifier's
    claimed-label probability for TP against CONFUSION, compared with the
    AUROC of the detector score on the same claims. Image-level bootstrap for
    the difference.
  - **S1-like confusion pairs**, reported individually: cell phone ↔ remote,
    cup ↔ bowl, chair ↔ couch, tv / book → laptop, bed ↔ couch.
- **Proposed gates.** These are yours to change before the freeze.

  | ID | Criterion |
  |---|---|
  | V1 | REJECTED ≥ 40% of CONFUSION claims, household classes pooled, lower 95% bound ≥ 30% |
  | V2 | REJECTED ≤ 10% of TP claims, household classes pooled |
  | V3 | Verifier AUROC minus detector-score AUROC > 0, with the 95% bootstrap interval excluding 0 |
  | V4 | Resource rule never triggered; latency and memory recorded |

- **Caveats, registered in advance:**
  - CLIP-family training data may include COCO or Flickr images. If so, the
    verifier result may be optimistic.
  - COCO photographs are not our camera.
  - A pass shows only that the **mechanism** works on public data. It
    justifies running the same frozen verifier on S1 claims (E3-style, on the
    Mac or after a transfer decision) and on SS-D1. It does not justify any
    runtime change.

### 4.3 Estimated requirements (this Codespace, 4 vCPU / 16 GB)

| Item | Estimate | Basis |
|---|---|---|
| **Peak RAM** | 2–4 GB for the lab process (COCO ground truth in pycocotools about 1–1.5 GB, YOLO11n under 0.5 GB, CLIP B/32 about 1 GB) | [hypothesis] from model sizes and the Phase 1 run. The monitor aborts on the approved Linux rule. About 11 GB is available, with no swap |
| **CPU** | All 4 vCPUs (torch uses 2 threads by default, matching the 2 physical cores). No GPU | [observed] `torch.get_num_threads() = 2` |
| **Disk** | About 3.5 GB: COCO archives 1.07 GB plus 1.3 GB extracted; weights about 0.6 GB; new Python packages about 0.1–0.3 GB | Archive sizes [measured, Phase 1]; the rest [hypothesis]. 25 GB is free |
| **Downloads** | COCO about 1.07 GB (public, previously used, hashes recorded); `yolo11n.pt` 5.6 MB; one verifier weight about 0.4–0.8 GB | |
| **Compute time** | Stage A about 10–20 min (5,000 images at about 60–120 ms each, at conf 0.001 and at the live check). Stage B about 5–15 min (about 7,000–15,000 crops at about 30–60 ms each) | [hypothesis]. CPU latency here is not M2 latency |
| **Wall time** | About 45–75 min unattended, including download and hashing. Plus about half a day of lab engineering (stage code, scorer, tests, pre-registration) | |
| **Money** | About $0.36/hour for this 4-core machine, so the run itself is about $0.30–0.50, and $0 if it is within the free monthly core-hours. Storage for 3.5 GB is pennies per month. No paid APIs. **No machine upgrade needed** | Rates from `docs/linux-codespaces.md`. Check current billing and allowance |

### 4.4 Approvals X1 needs (a yes or no for each)

1. **The Linux resource rule.** Approve A1 (with your choice on its point 5:
   a stricter free-memory threshold without swap; 20% was recommended), or
   approve an X1-specific rule. Commit it before any inference. X1 refuses to
   start without it, like E3.
2. **Download COCO val2017 and its annotations** (about 1.07 GB) into the
   Codespace, outside Git (proposed location: `/workspaces/Second-Sight-data/`).
   They are verified against the Phase 1 hashes and never redistributed.
3. **Download `yolo11n.pt`** (5.6 MB), verified against the recorded SHA-256.
4. **A new lab dependency.** `open_clip_torch` and its dependencies,
   hash-pinned in a new lab requirements file. Plus one verifier weight
   (about 0.4–0.8 GB), with its SHA-256 recorded.
5. **Lab-only code.** A new stage in `second_sight_lab/` with tests. No
   runtime file changes.
6. **The pre-registration.** This section, frozen with your gate values and
   committed before any output.

---

## 5. Later experiments (each needs its own approval)

| ID | Question | Data | New downloads | Rough cost here |
|---|---|---|---|---|
| **X2** | **Out-of-vocabulary wrong naming.** How often does YOLO11n name LVIS-only objects (toilet tissue, key, wallet, eyeglasses) as a COCO class at the live setting? Can the X1 verifier say `unknown` for them? | LVIS v1 annotations, restricted to the COCO **val2017** images. LVIS val also draws images from train2017, which YOLO was trained on [unverified] | LVIS val annotations, about 0.2 GB [unverified] | Under 1 h |
| **X3** | **Detector shortlist at the live operating point.** YOLO11s, YOLO26n/s, DEIM-N or D-FINE-N, RF-DETR-N; recall by size; `imgsz` 640 against 960 for small objects | COCO val2017 (sanity), then SS-D1 dev | 4–5 weights, about 10–130 MB each; possibly `rfdetr` (a new dependency) | 1–3 h |
| **X4** | **Open-vocabulary detection on a household vocabulary** (about 50–150 terms, not LVIS-1200). YOLOE text-prompted and prompt-free: per-class recall and wrong-name rate | LVIS∩val2017 (X2), then SS-D1 dev | YOLOE weights; possibly the MobileCLIP text encoder | 1–2 h |
| **X5** | **Identity:** ByteTrack against BoT-SORT-ReID against appearance-gated label transfer. Label-transfer events and IDF1 | Needs video with persistent IDs: SS-D1 (private, Mac or approved transfer), or MOT17 (non-commercial, pedestrians; needs approval) | ReID weights; dataset | Depends on data |
| **X6** | **Segmentation for identity and screen containment.** Mask-based gates against box IoU on the X5 data; masked against padded verifier crops on X1 claims | X1 claims; X5 video | YOLO-seg or a SAM-family tiny model | 1–2 h |

**Not proposed:** hosted VLM or detector APIs (privacy); GPU machines (not
needed at these sizes, and cost); Grounding DINO, OWLv2 or SAM 3 at runtime.
These may be used offline only as annotation pre-labellers, with human
correction, and only after approval.

---

## 6. Staged roadmap

| Stage | Work | Gate |
|---|---|---|
| 0 | This plan. Verify every [unverified] candidate fact (licence, size, ultralytics support) from primary sources | Your decision on section 4.4 |
| 1 | **X1** (cloud). In parallel and optionally, E3 re-run on the Mac after freeing memory, unchanged | X1 gates V1–V4 |
| 2 | X2 and X4 (cloud, public data) | Pre-registered per experiment |
| 3 | SS-D1 development recording and independent annotation (Mac; SS-005 §5) | Annotation agreement check |
| 4 | X3 shortlist and the frozen verifier on SS-D1 dev. M2 latency and RAM. Lab prototype of modules 2, 4 and 6: verification, `unknown`, screen containment, appearance-gated identity | Regression tests; S1 negative controls |
| 5 | SS-D1 holdout: one sealed comparison of A against the frozen pipeline | Pre-registered precision and suppressed-correct gates |
| 6 | Only then: a proposal for a runtime change, and a wearable-hardware assessment | Your approval |

---

## 7. Open decisions for you

1. **X1 approvals** (section 4.4), including the gate values in 4.2.
2. **E3.** Re-run it on the Mac after freeing memory, unchanged; or leave it
   until X1 reports. A cloud E3 needs A1, the private-data transfer and the
   Ollama install, and is not proposed here.
3. **Verifier choice.** OpenCLIP ViT-B/32 (smallest) or SigLIP 2 B/16 (likely
   stronger, larger); this is frozen in the pre-registration.
4. **Private data in the cloud.** It is not needed until X5 or SS-D1 work.
   The default remains Mac-only.

---

## 8. X1 pre-registration (frozen 2026-11-10, before any output)

This section, `second_sight_lab/x1.py` and `tests/test_lab_x1.py` are
committed **before** Stage A or Stage B produces any output. Stage A also
waits for this commit, because a run from a dirty Git tree is
non-authoritative.

Before this commit, the only executions were:
- the hash checks below;
- the unit tests;
- one load of the verifier on synthetic grey 100×80 images, to confirm it
  loads offline. Measured: 6.9 s to load, 64 ms per crop with 2 threads,
  peak RSS 1.5 GB.

No detector or verifier has seen any COCO image.

### 8.1 Approvals (2026-11-10)

- **All six items in section 4.4: approved as written** ("Approve X1").
- **Resource rule: "X1 only, 20% floor."**
  - X1 runs under the SS-CLOUD-002 Linux rule (`LINUX_RULE`), with the
    free-memory threshold raised from 10% to 20%.
  - All other clauses are unchanged:
    - swap rise above 1,024 MB;
    - 3 consecutive strikes;
    - immediate abort on an OOM kill or a lost metric;
    - a strike when the cgroup memory limit is hit;
    - a strike when PSI "full" avg10 is 10% or more.
  - Implemented as `x1.X1_RULE`, with `x1.X1_RULE_APPROVED = True`.
  - **A1 is not approved.** E3's `LINUX_AMENDMENT_APPROVED` stays `False`,
    and E3 still refuses to run on Linux.
- **Verifier:** the section 4.2 default, OpenCLIP ViT-B/32 LAION-2B. **Gates:**
  the section 4.2 values.

### 8.2 Provenance (verified 2026-11-10)

| Item | Value |
|---|---|
| COCO archives | `val2017.zip` 815,585,330 B, SHA-256 `4f7e2ccb…`; `annotations_trainval2017.zip` 252,907,541 B, SHA-256 `113a836d…`. Byte count, S3 ETag and zip CRC all match `coco.ARCHIVES`, the same files as Phase 1. Stored at `/workspaces/Second-Sight-data/coco/` (`~/Second-Sight-data` is a symlink to it), outside Git |
| Detector | `yolo11n.pt` from `github.com/ultralytics/assets/releases/download/v8.4.0/`, 5,613,764 B, SHA-256 `0ebbc80d…44ee1`, identical to Phase 1 |
| Verifier | `laion/CLIP-ViT-B-32-laion2B-s34B-b79K` at revision `1a25a446712ba5ee05982a381eed697ef9b435cf`, file `open_clip_model.safetensors`, 605,143,316 B. Its SHA-256 `ac4f8c4b…56e6` equals the Hugging Face LFS digest. MIT licence (model card). Stored at `/workspaces/Second-Sight-data/models/`. Checked again on every load |
| New packages | `requirements-x1.txt`: 13 hash-pinned wheels for Linux x86_64 / CPython 3.13, including open_clip_torch 3.3.0 and timm 1.0.30. Resolved with `--uploaded-prior-to 2026-10-27`, so every release is at least two weeks old. Each wheel's SHA-256 equals PyPI's JSON digest. Installed with `--require-hashes --no-deps`; `pip check` is clean. The runtime never imports them |

### 8.3 Procedure

Every stage that loads data or a model runs as a child of `x1-run`. That
supervisor samples memory once a second under `X1_RULE` and terminates the
child on an abort. `x1-verify` refuses to run without the supervisor.

Stage A uses the existing Phase 1 code, unchanged, and gates Stage B:

```bash
cd /workspaces/Second-Sight && source .venv/bin/activate
python -m second_sight_lab x1-run coco-prepare
python -m second_sight_lab x1-run coco-infer                 # conf 0.001 cache + direct live-setting check
python -m second_sight_lab x1-run coco-evaluate lab_results/<coco-infer run>
python -m second_sight_lab x1-gate lab_results/<infer supervisor run> lab_results/<evaluate supervisor run>
python -m second_sight_lab x1-run x1-verify lab_results/<x1-gate run>
```

**Stage A gate.**
- **Pass condition:** |mAP@0.5:0.95 (Linux) − 38.68| ≤ 0.3, where 38.68 is the
  Mac value from Phase 1 run `20261102T084412243896Z-coco-evaluate-bf0956fb`.
- `coco-evaluate` refuses unless the direct live-setting inference is bitwise
  identical to the cache rule on this machine.
- **Reported, not gated:** per-class live-setting TP, FP, precision and recall
  for the 13 requested household classes against the Mac counts.
- **On failure:** Stage B does not run, and the result is platform
  non-equivalence.

**Stage B claims.**
- Every live-setting YOLO11n detection on the 5,000 images. It uses the live
  cache of the gated infer run: conf > 0.55, `max_det` 10, single-label NMS.
- Each detection gets exactly one category, using Phase 1's own rules
  (`x1.classify_claims`):
  1. **TP:** matched one-to-one to same-class ground truth at IoU ≥ 0.5.
  2. **IGNORED:** inside a crowd region.
  3. Otherwise a false positive, labelled with the first cause that applies:
     - **DUPLICATE:** same-class IoU ≥ 0.5;
     - **CONFUSION:** another class's box at IoU ≥ 0.5; the true label is the
       highest-IoU other-class box;
     - **LOCALISATION:** same-class IoU ≥ 0.1;
     - **BACKGROUND:** anything else.
- **Guard:** for all 27 primary classes, the TP and FP-cause counts must equal
  the evaluate run's own counts, or the run fails.

**Stage B verifier.**
- **Crop:** the E3 rule (20% padding, 64 px minimum side, clipped, area
  downscale above 768 px). Then BGR to RGB.
- **Deviation from E3:** no JPEG re-encoding. E3 needed JPEG bytes for HTTP.
- **Preprocessing:** open_clip's own, with the pretrained configuration
  stated explicitly: shortest-side bicubic resize to 224, centre crop,
  OpenAI mean and std.
- **Prompts:** text features for the 80 COCO class names in model order,
  with the template `a photo of a {label}.` There is no prompt ensemble and no
  "other" prompt.
- **Scoring:** softmax of `logit_scale` × cosine similarity, FP32 on CPU, in
  batches of 64.
- **Decision** (by the claimed label's rank among the 80):
  - rank 1 → **SUPPORTED**;
  - rank 2–3 → **UNCERTAIN**;
  - rank ≥ 4 → **REJECTED**.
  - The claimed label's probability `p_claim` is kept for the AUROC.
- No retries, no prompt changes and no second verifier. A failure is
  reported, not rescued.

### 8.4 Gates

All gates are on the **27 primary classes**: Phase 1's 13 requested household
classes plus its 14 additional indoor classes (`coco.HOUSEHOLD +
coco.HOUSEHOLD_EXTRA`). These include remote, toilet and tv from the S1
failures. Section 4.2 left "household" undefined; this fixes it.

| ID | Criterion |
|---|---|
| V1 | REJECTED ≥ 40% of CONFUSION claims, and Wilson 95% lower bound ≥ 30% |
| V2 | REJECTED ≤ 10% of TP claims |
| V3 | AUROC(`p_claim`) − AUROC(detector score), TP against CONFUSION: the 95% interval excludes 0 from above. The interval is an image-level bootstrap with 2,000 resamples and seed 0, over the images holding at least one primary TP or CONFUSION claim |
| V4 | The X1 rule never triggered in any supervised stage, and latency and memory are recorded |

**Verdict.**
- **Promising** only if V1–V4 all pass.
- **Not promising** otherwise, with each failed gate named.

**Reported, not gated:**
- decisions by category, for all 80 classes and for the 27;
- rejection rates at detector score ≥ 0.75;
- how often the verifier's top 1 is the true label among CONFUSION claims;
- the S1-like pairs (cell phone ↔ remote, cup ↔ bowl, chair ↔ couch, tv or
  book called laptop, bed ↔ couch);
- per-class rates;
- per-crop latency and verifier load time.

### 8.5 Interpretation fixed in advance

- **What COCO measures here.** COCO val2017 is an already-used public
  benchmark, so this is development evidence about a **mechanism**: does a
  second model reject a detector's confident mistakes?
- **What it does not measure.** Second Sight's camera, homes or failure cases,
  and no runtime decision follows from it.
- **Possible optimism.** LAION-2B may contain COCO or Flickr images, which
  would make the verifier result optimistic.
- **What the categories mean.** CONFUSION is the only false-positive category
  with an independent true label. BACKGROUND false positives include objects
  COCO left unannotated, so they are reported but never gated.
- **If X1 is promising:** run the same frozen verifier on S1 claims (Mac, or
  after a transfer decision) and on SS-D1 development data.
- **If X1 is not promising:** a CLIP-family zero-shot verifier is not a cheap
  module 2, and the VLM route (E3) or a detector change comes first.

---

# X1 run log (added after the runs; sections 1–8 are unchanged)

**Outcome: X1 is not promising.** Stage A passed. Stage B failed V1, V2 and
V3. V4 passed. Under the pre-registered rule this is a negative result. It
gets no prompt change, no other verifier and no rescue.

## Runs (all authoritative, from commit `c557d00`; every manifest verified)

| Stage | Run | Supervisor | Wall time | Min free | Child peak RSS | Max PSI full avg10 |
|---|---|---|---|---|---|---|
| coco-prepare | `20261110T011247406833Z-coco-prepare-38cb5e63` | `…011247202485Z-x1-supervisor-377575b5` | 15 s | 67% | 296 MB | 0.08% |
| coco-infer | `20261110T011305915094Z-coco-infer-fefb26ad` | `…011305111666Z-x1-supervisor-621d404f` | 690 s | 65% | 763 MB | 7.82% |
| coco-evaluate | `20261110T012451872800Z-coco-evaluate-f9b6660b` | `…012450177319Z-x1-supervisor-ba07d2a2` | 144 s | 52% | 2,549 MB | 1.44% |
| x1-gate | `20261110T012722481598Z-x1-gate-f5b1cf6d` | not supervised (no data or model loaded) | <1 s | — | — | — |
| x1-verify | `20261110T012733557768Z-x1-verify-2e0b25c0` | `…012732253846Z-x1-supervisor-1851a4a9` | 894 s | 57% | 1,662 MB | 0.93% |

- **Provenance.** The image aggregate SHA-256 (`6f2a8142…dc5d`) and the
  annotation SHA-256 (`e8c7f790…`) equal Phase 1's.
- **Resources.** There were no OOM kills, no strikes and no aborts.
- **Near miss.** PSI "full" reached 7.8% during inference, close to the 10%
  strike threshold. Memory was 65% free at the time, so this is most likely
  I/O stall while reading images, not memory shortage [hypothesis].

## Stage A: PASS

- **mAP:** 38.68 on Linux against 38.68 on the Mac.
- **Live setting:** the direct live-setting inference was bitwise identical to
  the cache rule on 5,000 of 5,000 images.
- **Household classes:** for all 13 requested household classes, the
  live-setting TP and FP counts are **identical** to the Mac's.
- **Latency:** median 62.6 ms per image at the cache settings, on 2 torch
  threads. This is the Codespace CPU, not the M2.

On this evidence, the Linux and Mac detector paths are equivalent for COCO
val2017.

## Stage B: NOT PROMISING

**Claims.** 13,723 live-setting claims in all, 8,184 of them in the 27
primary classes. The primary claims break down as:

| Category | Claims |
|---|---|
| TP | 7,472 |
| CONFUSION | 115 |
| BACKGROUND | 271 |
| LOCALISATION | 204 |
| DUPLICATE | 30 |
| IGNORED | 92 |

The consistency guard passed: every category count equals the evaluate run's
own.

**Gates.**

| Gate | Result | Measured |
|---|---|---|
| V1 | **FAIL** | REJECTED 34.8% of CONFUSION claims (40/115; Wilson 26.7–43.9%). The threshold was ≥ 40%, with a lower bound ≥ 30% |
| V2 | **FAIL** | REJECTED 13.5% of TP claims (1,010/7,472; 12.8–14.3%). The threshold was ≤ 10% |
| V3 | **FAIL** | AUROC 0.695 for the verifier and 0.757 for the detector score, a difference of −0.062. Bootstrap 95% CI [−0.122, +0.003] over 3,165 images. The verifier separates correct from confused claims **worse** than the detector's own confidence |
| V4 | PASS | No abort in any supervised stage. Latency and memory are recorded above |

**Observations (reported, not gated).**
- **Confident regime.** At detector score ≥ 0.75, the verifier rejected 12.4% of TP claims
  and 33.3% of CONFUSION claims (8/24). That is no better than at lower
  scores.
- **Naming the true object.** Among CONFUSION claims, the verifier's top 1 was
  the true label in 46.1% of cases (53/115).
- **Where correct claims were rejected.** False rejections concentrate in
  person (15.7% of 5,049 TPs), dining table (43%) and remote (38%).
  Single-crop zero-shot classification of people and tables is poor at this
  crop rule [hypothesis: the crops are partial or contain several objects].
- **S1-like pairs.** Each pair has only 2–6 cases, so these are not
  interpretable. For example, cup claims that were really bowls were rejected
  0 of 6 times.
- **Cost.** 62 ms per crop on the Codespace CPU, 9.5 s to load the verifier,
  1.7 GB peak RSS.

## What this means (as fixed in section 8.5)

- **The finding.** On public data with independent labels, OpenCLIP ViT-B/32
  zero-shot, with this prompt and crop rule, is not a cheap module 2.
- **Why.** Its errors are not usefully independent of YOLO11n's. It rejects
  barely more confused claims than correct ones, at a ratio of 2.6 to 1, and
  it separates them less well than the detector's score.
- **What next.** As registered, the VLM verifier route (E3) or a detector
  change comes first.
- **Limits of this result.** It concerns this one model, prompt and crop rule
  on COCO. It is not evidence about S1 or SS-D1. The CONFUSION set (n = 115) is
  smaller than planned, so V1's interval is wide.

## Not done

- No other verifier, prompt or crop variant was tried. Any such variant would
  be a new pre-registered experiment, not a rescue of X1.
- No runtime change.
- No private data used.
- Nothing pushed.

---

## 9. X3 pre-registration: stronger closed-set detectors at the live operating point (frozen 2026-11-10, before any output)

This section, `second_sight_lab/x3.py` and `tests/test_lab_x3.py` are
committed before any X3 output.

**Not yet run.** X3 is **not approved to run**: `x3.X3_RULE_APPROVED = False`,
and both X3 stages refuse until you approve (section 9.6).

**Before this commit:**
- No candidate weight was downloaded.
- No X3 inference or evaluation ran on any image.
- The only executions were the unit tests. One of them is an end-to-end run
  of `x3-evaluate` on a synthetic 20-image COCO-format dataset with fake
  caches.

### 9.1 Question and motivation

> Does a stronger Ultralytics detector, at the same input size, find
> materially more of the objects YOLO11n misses at the live operating point,
> without more confident wrong labels and at an acceptable CPU cost?

- **Why this question.** SS-003 measured YOLO11n's live-setting recall at
  18–26% for chairs, cups, bottles and phones, and about 5% for small objects
  (SS-003 Phase 1). X1 then showed that a CLIP verifier separates
  correct claims from confused ones *worse* than YOLO's own score.
- **Why it matters now.** A stronger proposer is therefore the next lever for
  both missed objects and confidence quality.
- **What it does not test.** X3 addresses missed objects within the 80 COCO
  classes only. Non-COCO objects (keys, toilet roll) are X2 and X4.

### 9.2 Arms (all `imgsz` 640, FP32, CPU, single-label NMS default path, unchanged `coco.infer`)

| Arm | Weights (ultralytics/assets v8.4.0, published 2026-01-13) | Bytes | SHA-256 (GitHub release digest) | Published mAP@0.5:0.95 |
|---|---|---|---|---|
| A0 | `yolo11n.pt` (baseline, already local) | 5,613,764 | `0ebbc80d…44ee1` | 39.5 |
| A1 | `yolo11s.pt` | 19,313,732 | `85a76fe8…502d5` | 47.0 |
| A2 | `yolo26n.pt` | 5,544,453 | `9b09cc8b…d4fef` | 40.9 |
| A3 | `yolo26s.pt` | 20,422,725 | `646f8bc3…84a1b` | 48.6 |

**Facts behind the arms.**
- **Support.** The installed ultralytics 8.4.192 includes the YOLO26
  configurations and the asset names [observed].
- **Published values.** These are the Ultralytics documentation tables,
  fetched 2026-11-10 [published].
- **YOLO26 head.** The documentation says prediction "defaults to the
  one-to-many head", meaning NMS. The head actually used is recorded from the
  loaded model in each infer run.
- **Licence.** All four are AGPL-3.0 (the Ultralytics distribution), the same
  as the current runtime.

**Excluded, and why:**
- **YOLO11m and YOLO26m:** about 3–5 times the CPU cost of the s models
  [published CPU ONNX], beyond the cost gate on the M2.
- **RT-DETR-L:** 66 MB, and transformer CPU latency [hypothesis].
- **DEIM, D-FINE and RF-DETR:** each needs a new dependency. They become X3b
  if no arm here is shortlisted.
- **Larger input sizes:** COCO images are at most 640 px, so a larger
  `imgsz` here would measure upsampling, not the extra resolution a camera
  frame has.

### 9.3 Procedure

```bash
cd /workspaces/Second-Sight && source .venv/bin/activate
python -m second_sight_lab x1-run x3-infer A0 --reference-infer lab_results/20261110T011305915094Z-coco-infer-fefb26ad
python -m second_sight_lab x1-run x3-infer A1
python -m second_sight_lab x1-run x3-infer A2
python -m second_sight_lab x1-run x3-infer A3
python -m second_sight_lab x1-run x3-evaluate lab_results/<sup A0> lab_results/<sup A1> lab_results/<sup A2> lab_results/<sup A3>
```

**Supervision.**
- Every stage runs under the X1 supervisor and rule: 20% free-memory floor,
  OOM and lost-metric aborts, limit-hit and PSI strikes.
- `x3-evaluate` accepts only supervised, authoritative `x3-infer` runs.

**x3-infer, per arm.**
- It first checks the weight SHA-256.
- It then runs the unchanged Phase 1 detector path on all 5,000 val2017
  images:
  - a conf 0.001, `max_det` 300 cache;
  - direct live-setting inference (conf > 0.55, `max_det` 10), checked
    bitwise against the cache rule.
- **Recorded:** latency (cache and live settings), peak RSS and the head type.
- **A0 reproduction check:** A0 must reproduce the X1 Stage A cache and live
  rows bitwise.

**x3-evaluate.** The primary classes are the 27 X1 classes.
1. **mAP sanity.** pycocotools on each cache.
2. **Live setting, as shipped (all 5,000 images, direct live rows).**
   - pooled precision and recall;
   - recall by COCO size bin;
   - CONFUSION claims per 1,000 images, and the CONFUSION share of claims.

   These use the X1 claim categories.
3. **Matched precision.**
   - **Split.** The sorted image ids are split into halves A and B by a
     seed-0 permutation (2,500 each).
   - **Target.** A0's pooled precision at 0.55 on half A.
   - **Threshold.** For each candidate, the **lowest** grid threshold
     (0.05–0.95, step 0.01) whose half-A pooled precision reaches the target.
     Live equivalence is emulated by `posthoc_filter`: score > t, then the
     first 10.
   - **Measurement.** Recall, size-bin recall and CONFUSION share on
     **half B** at that threshold, against A0 at 0.55 on half B.
   - **Check.** The half-A precision is computed by a prefix method, one match
     per image. It is re-checked against direct scoring at the chosen
     threshold, and any difference fails the run.
4. **Paired image-level bootstrap on half B.** 2,000 resamples, seed 0, the
   same images for both arms. It covers the recall gain and the CONFUSION-share
   rise, in points.

### 9.4 Gates (per candidate; shortlisted only if G0–G3 all pass)

| ID | Criterion |
|---|---|
| G0 | Valid execution: the weight SHA-256 matches; live equivalence is EXACT; measured mAP lies within [published − 1.5, published + 0.5]; and A0 reproduces X1 Stage A bitwise. The window allows for the Second Sight path's known shortfall: YOLO11n measured 38.68 against a published 39.5, from single-label NMS and per-image letterbox |
| G1 | **Missed objects.** Matched-precision pooled recall gain on half B ≥ **+3.0 points**, with the paired 95% CI lower bound above 0 |
| G2 | **Confident wrong labels.** CONFUSION share at the matched threshold on half B: the paired 95% CI upper bound of the rise is ≤ **+0.5 points** (A0's share was 1.4% in X1) |
| G3 | **Cost.** Live-setting median latency ≤ **3.0 ×** A0's in the same X3 run (Codespace CPU, a relative measure), and peak RSS ≤ 3,000 MB |

**Reported, not gated:**
- the live-setting results as shipped at 0.55, since a different detector
  needs a different threshold for the same precision;
- the per-size recall;
- cache latency;
- the head type;
- `posthoc_filter` inexact counts.

### 9.5 Interpretation fixed in advance

- **Development evidence only.** COCO val2017 is already used. A shortlisted
  arm means it is worth testing on SS-D1 development data and on the M2. It
  does **not** mean "better for Second Sight".
- **No winner chosen here.** No single winner is picked on COCO, and no
  runtime change follows.
- **If no candidate is shortlisted:** report that no stronger Ultralytics
  detector of this size improves enough at acceptable cost. Then propose X3b
  (non-Ultralytics detectors, which need new dependencies).
- **Threshold choice.** Matching on half A and measuring on half B prevents
  the threshold choice from inflating the recall gain.

### 9.6 Approvals X3 needs (a yes or no for each)

1. **Resource rule.** Apply the X1 rule (20% floor, the other clauses
   unchanged) to X3. Recording this sets `x3.X3_RULE_APPROVED = True` in a
   separate commit. E3's flag stays `False`.
2. **Download three weights** from the ultralytics/assets v8.4.0 release:
   `yolo11s.pt`, `yolo26n.pt` and `yolo26s.pt`, 45.3 MB in total. Each is
   verified against the digest above. They are placed in the project root and
   git-ignored.
3. **Compute.** About 1.5–2 h on the existing 4-core Codespace:
   - A0 about 12 min (measured in X1);
   - A1 and A3 about 25–35 min each;
   - A2 about 12 min;
   - evaluation about 10 min.

   About **$0.55–0.75** at about $0.36/hour, or $0 within the free allowance.
   Peak RAM about 3 GB in evaluation; under 1 GB per inference arm (A0 used
   0.76 GB). Disk under 0.2 GB. No new packages. [hypothesis, except where
   measured]

### 9.7 X3 approval record (2026-11-10; sections 9.1–9.6 unchanged)

**Approved, with the following limits:**
1. **Memory.**
   - The 20% free-memory floor applies to X3 only.
   - All Linux monitoring, memory-pressure and abort safeguards stay as they
     are.
   - Abort if monitoring becomes unreliable or memory limits are approached.
     The existing immediate aborts on a lost metric and on an OOM kill, and
     the strikes on limit hits and PSI, implement this.
   - The E3 amendment A1 remains **unapproved**.
2. **Downloads.**
   - Only `yolo11s.pt`, `yolo26n.pt` and `yolo26s.pt`.
   - No other models, and no dependency changes.
   - Downloaded 2026-11-10 from the v8.4.0 release. Each matches its frozen
     size and SHA-256 (`x3.verify_weights`).
3. **Compute.**
   - At most **2 hours** of X3 execution on the existing 4-core / 16 GB
     Codespace.
   - Within the included allowance; no additional machines; no knowing paid
     overage.
   - Stop and report if the projected workload exceeds the limit.
   - **Allowance:** the Codespace token cannot read billing (HTTP 403), so the
     remaining included allowance was not verified from here.

**Before execution.**
- **Commits checked.** The X1 and X3 commits contain only docs, lab code,
  tests and `requirements-x1.txt`. No weights, images, caches, logs,
  credentials or personal paths.
- **Pushed.** The repository is confirmed private by the GitHub API. The
  branch `ss-perception-001-x1` was pushed at `0afcff9`, before this
  approval commit.

**Timing projection.**
- **Method.** 20 cache-plus-live predictions per arm on a synthetic noise
  image (no COCO data), scaled by X1's measured A0 duration of 690 s.
- **Result.** A0 about 11.5 min, A1 about 30 min, A2 about 10.5 min, A3 about
  31 min, plus about 10 min of evaluation. **About 93 min in total**, within
  the limit.
- **Enforcement.** Each stage starts only if the elapsed X3 time plus that
  stage's projection fits in 120 min. Each stage also runs under a hard
  timeout equal to the remaining budget.

**Head settings.** All four models load with the default `Detect` head and
`end2end = False`. YOLO26 therefore runs its one-to-many NMS head, as the
documentation states.

---

# X3 run log (added after the runs; section 9 is unchanged)

**Outcome: two candidates are shortlisted for SS-D1 development testing.**
YOLO11s (A1) and YOLO26s (A3) pass G0–G3. YOLO26n (A2) fails G1 and G2. The
pre-registered procedure, thresholds and gates were not changed.

## Runs (all authoritative, from commit `a346a2a`; every manifest verified)

| Stage | Run | Supervisor | Wall time | Min free | Child peak RSS |
|---|---|---|---|---|---|
| x3-infer A0 | `20261110T152834835966Z-x3-infer-A0-51c63567` | `…152832637135Z-x1-supervisor-2c373182` | 704 s | 80% | 760 MB |
| x3-infer A1 | `20261110T154021994518Z-x3-infer-A1-3aa48957` | `…154019704234Z-x1-supervisor-3e2836b3` | 1,599 s | 78% | 954 MB |
| x3-infer A2 | `20261110T160703704524Z-x3-infer-A2-4185f86a` | `…160701449829Z-x1-supervisor-59c08470` | 616 s | 79% | 769 MB |
| x3-infer A3 | `20261110T161722610067Z-x3-infer-A3-81ce68bd` | `…161720183938Z-x1-supervisor-a920dd44` | 1,589 s | 78% | 982 MB |
| x3-evaluate | `20261110T164353115107Z-x3-evaluate-9786ab9f` | `…164351838647Z-x1-supervisor-b5e8add6` | 223 s | 74% | 1,593 MB |

- **Compute.** 4,745 s (79 min) from the start of A0 to the end of the
  evaluation, against the approved 120 min. One existing 4-core / 16 GB
  Codespace; no other machine.
- **Resources.** No strikes, no aborts and no OOM kills. PSI "full" stayed
  at or below 0.4%.
- **Baseline.** A0 reproduced the X1 Stage A cache and live rows **bitwise**
  before any candidate ran.
- **Heads.** All four models ran the default `Detect` head with
  `end2end = False`, so YOLO26 used its one-to-many NMS head.
- **Live check.** The direct live-setting inference was bitwise identical to
  the cache rule on 5,000 of 5,000 images for every arm.

## Pre-registered results (27 primary classes)

**Validity (G0).** Measured mAP@0.5:0.95 against the published value:

| Arm | Model | Measured | Published | Difference | In window (−1.5 to +0.5) |
|---|---|---|---|---|---|
| A0 | YOLO11n | 38.68 | 39.5 | −0.82 | yes |
| A1 | YOLO11s | 45.66 | 47.0 | −1.34 | yes |
| A2 | YOLO26n | 40.17 | 40.9 | −0.73 | yes |
| A3 | YOLO26s | 47.47 | 48.6 | −1.13 | yes |

**As shipped: conf > 0.55, all 5,000 images.**

| Arm | Precision | Recall | Recall small / medium / large | CONFUSION claims | CONFUSION share | CONFUSION per 1,000 images |
|---|---|---|---|---|---|---|
| A0 | 92.3% | 35.1% | 9.1% / 42.1% / 69.4% | 115 | 1.42% | 23.0 |
| A1 | 91.5% | 42.4% | 15.4% / 50.8% / 75.9% | 112 | 1.14% | 22.4 |
| A2 | 93.6% | 34.3% | 7.6% / 40.1% / 71.2% | 103 | 1.32% | 20.6 |
| A3 | 91.3% | 44.1% | 16.7% / 53.0% / 77.8% | 149 | 1.45% | 29.8 |

**At matched precision.** The target is A0's half-A precision at 0.55, which
is 92.2%. Each candidate's threshold was chosen on half A, and everything
below is measured on half B (2,500 images, 10,387 objects).

| Arm | Threshold | Precision | Recall | Recall gain, points (paired 95% CI) | CONFUSION share | Share rise, points (paired 95% CI) | Recall small / medium / large |
|---|---|---|---|---|---|---|---|
| A0 | 0.55 | 92.5% | 35.6% | baseline | 1.20% | baseline | 9.4% / 42.5% / 70.5% |
| A1 | 0.59 | 93.1% | 40.7% | **+5.0** (+4.4, +5.7) | 0.90% | −0.30 (−0.66, +0.05) | 13.9% / 49.0% / 74.2% |
| A2 | 0.53 | 94.0% | 35.8% | +0.1 (−0.4, +0.7) | 1.34% | +0.14 (−0.21, +0.52) | 8.3% / 42.2% / 73.3% |
| A3 | 0.60 | 93.6% | 41.7% | **+6.0** (+5.3, +6.8) | 1.17% | −0.03 (−0.37, +0.31) | 15.0% / 49.7% / 75.6% |

**Cost (Codespace CPU, 2 torch threads; not the M2).**

| Arm | Live-setting median latency | Ratio to A0 | Peak RSS (inference) |
|---|---|---|---|
| A0 | 61.0 ms | 1.00 | 733 MB |
| A1 | 155.0 ms | 2.54 | 944 MB |
| A2 | 57.3 ms | 0.94 | 744 MB |
| A3 | 154.2 ms | 2.53 | 961 MB |

**Gates.**

| Arm | G0 valid | G1 recall gain ≥ +3.0, CI above 0 | G2 CONFUSION-share rise, CI upper ≤ +0.5 | G3 latency ≤ 3.0×, RSS ≤ 3,000 MB | Shortlisted |
|---|---|---|---|---|---|
| A1 YOLO11s | PASS | PASS (+5.0) | PASS (upper +0.05) | PASS (2.54×) | **yes** |
| A2 YOLO26n | PASS | **FAIL** (+0.1) | **FAIL** (upper +0.52) | PASS (0.94×) | no |
| A3 YOLO26s | PASS | PASS (+6.0) | PASS (upper +0.31) | PASS (2.53×) | **yes** |

## What this means (as fixed in section 9.5)

- **Shortlisted, not chosen.** YOLO11s and YOLO26s are worth testing on
  SS-D1 development data and on the M2. This is development evidence on an
  already-used public benchmark. It does not show either is better for
  Second Sight, and no runtime change follows.
- **The gain is real but modest.** At equal precision, the s models find 5–6
  more objects per 100. Recall moves from 35.6% to 40.7% (A1) and 41.7% (A3).
  **About 58–59% of annotated objects are still missed.** Small-object recall
  rises from 9.4% to 14–15% and stays low. A stronger detector of this size
  reduces missed objects; it does not fix them.
- **Wrong labels did not increase at matched precision.** The CONFUSION share
  is unchanged within its interval for A3, and lower with an interval that
  just includes zero for A1.
- **The threshold must move with the model.** At the unchanged 0.55, A3 makes
  more CONFUSION claims in absolute terms (149 against 115, or 29.8 against
  23.0 per 1,000 images), at slightly lower precision. Swapping weights
  without re-deriving the threshold would raise the number of wrong-label
  claims.
- **YOLO26n is not an improvement here.** Its matched-precision recall equals
  YOLO11n's within the interval, and its CONFUSION-share interval just exceeds
  the limit (+0.52 against +0.5). It is slightly faster.
- **Cost.** The s models are about 2.5× slower on this CPU. Whether that fits
  the M2's frame budget is unmeasured.

## Observations (reported, not gated)

- **Inverted boxes.** YOLO26 decodes box distances without the DFL step that
  keeps YOLO11's distances non-negative [observed in the installed source].
  - A read-only geometry check of the raw caches found 0 inverted boxes among
    A2's 592,976 rows.
  - It found **2** among A3's 522,470 rows.
  - Neither A3 row is in the live rows or in any image's top 10, so the lab
    scorer never handled them. They entered only the pycocotools mAP sanity
    check.
  - The check ran after each arm's inference and looked at geometry only.
  - A runtime that consumed YOLO26 boxes would need to handle this case.
- **`posthoc_filter`.** Inexact counts were 0 for every arm on both halves.
- **Precision on half B.** Every candidate's half-B precision at its matched
  threshold was at or above A0's, so the recall comparison is not helped by
  lower precision.

## Not done

- No runtime change, no private data, no additional models and no dependency
  changes.
- No candidate was tuned, and no threshold, gate or procedure was changed
  after the runs.
- Latency on the M2 is not measured.
- Non-COCO objects (keys, toilet roll) are untouched by X3.

---

# X3 post hoc analysis (NOT pre-registered; added after the X3 run log)

This breakdown was requested with the X3 execution approval, after section 9
was frozen. It is **descriptive only**. It computes no gate and changes no
pre-registered result. The stage (`second_sight_lab/x3_posthoc.py`) was
committed as `c1b42d4` before its first output, and it reads only the caches
of the supervised X3 runs.

**Run.**

| Item | Value |
|---|---|
| Run | `20261110T203242780803Z-x3-per-class-27fbf4bb` (authoritative, verified) |
| Supervisor | `…203241992620Z-x1-supervisor-20156ad6` |
| Wall time | 15 s |
| Child peak RSS | 431 MB |
| Min free memory | 87% |
| Aborts | none |

**Compute.** X3 used 4,763 s (79.4 min) in total, against the approved 120 min.

**Consistency.** The pooled CONFUSION counts at 0.55 equal the pre-registered
evaluation's for all four arms: 115, 112, 103 and 149. A0's per-class TP
counts equal Phase 1's.

## Per class at the unchanged 0.55 threshold (all 5,000 images)

Precision / recall, with TP over annotated objects in brackets.

| Class | A0 YOLO11n | A1 YOLO11s | A2 YOLO26n | A3 YOLO26s |
|---|---|---|---|---|
| cell phone | 81.8% / 24.0% (63/262) | 83.8% / 33.6% (88/262) | 83.8% / 21.8% (57/262) | 84.3% / 38.9% (102/262) |
| cup | 81.0% / 25.7% (230/895) | 82.9% / 35.2% (315/895) | 84.5% / 26.3% (235/895) | 84.0% / 38.2% (342/895) |
| chair | 84.6% / 18.0% (318/1,771) | 85.7% / 25.0% (442/1,771) | 88.7% / 17.2% (305/1,771) | 85.6% / 29.0% (513/1,771) |
| bottle | 90.7% / 21.2% (215/1,013) | 86.5% / 29.1% (295/1,013) | 91.4% / 17.8% (180/1,013) | 86.5% / 31.1% (315/1,013) |
| backpack | 68.4% / 3.5% (13/371) | 76.6% / 9.7% (36/371) | 83.3% / 2.7% (10/371) | 77.6% / 10.2% (38/371) |

## Per class at each arm's pre-registered matched threshold (half B)

Recall, with the gain against A0 in points and its paired image-level 95%
interval (2,000 resamples, seed 0, the same resampled images as the
pre-registered bootstrap).

| Class (objects in half B) | A0 at 0.55 | A1 at 0.59 | A2 at 0.53 | A3 at 0.60 |
|---|---|---|---|---|
| cell phone (119) | 23.5% | 31.9%; +8.4 (+1.1, +15.7) | 23.5%; +0.0 (−4.8, +4.7) | 34.5%; +10.9 (+3.6, +18.8) |
| cup (433) | 26.3% | 34.4%; +8.1 (+5.2, +11.1) | 26.8%; +0.5 (−2.0, +3.2) | 35.3%; +9.0 (+5.4, +12.8) |
| chair (801) | 16.9% | 22.2%; +5.4 (+2.9, +8.0) | 17.4%; +0.5 (−1.4, +2.5) | 26.0%; +9.1 (+6.4, +11.8) |
| bottle (516) | 17.6% | 21.9%; +4.3 (+1.7, +6.9) | 15.3%; −2.3 (−5.2, +0.4) | 23.1%; +5.4 (+2.0, +9.0) |
| backpack (205) | 4.9% | 6.3%; +1.5 (−1.6, +4.8) | 4.9%; +0.0 (−2.7, +2.8) | 6.8%; +2.0 (−1.4, +5.3) |

Precision at these thresholds on half B:

| Class | A0 | A1 | A2 | A3 |
|---|---|---|---|---|
| cell phone | 75.7% | 90.5% | 82.4% | 87.2% |
| cup | 80.3% | 87.1% | 85.9% | 87.4% |
| chair | 78.9% | 84.4% | 86.3% | 87.0% |
| bottle | 92.9% | 91.1% | 96.3% | 90.8% |
| backpack | 71.4% | 76.5% | 83.3% | 77.8% |

## Confident wrong labels (27 primary classes, 0.55 threshold, all 5,000 images)

Intervals are image-level bootstraps. Rises are paired against A0.

| Arm | Claims | CONFUSION | Share (95% CI) | Per 1,000 images (95% CI) | Rise per 1,000 images vs A0 (95% CI) |
|---|---|---|---|---|---|
| A0 | 8,092 | 115 | 1.42% (1.15–1.69) | 23.0 (18.6–27.2) | baseline |
| A1 | 9,840 | 112 | 1.14% (0.92–1.37) | 22.4 (18.0–27.0) | −5.0 to +4.0 |
| A2 | 7,790 | 103 | 1.32% (1.06–1.60) | 20.6 (16.6–24.8) | −6.6 to +2.0 |
| A3 | 10,283 | 149 | 1.45% (1.22–1.71) | 29.8 (25.2–35.2) | **+2.2 to +12.2** |

The same, restricted to detector score ≥ 0.75. These claims are identical at
every threshold below 0.75, so they also apply at the matched thresholds.

| Arm | Claims | CONFUSION | Share (95% CI) | Per 1,000 images (95% CI) | Rise per 1,000 images vs A0 (95% CI) | Share rise, points (95% CI) |
|---|---|---|---|---|---|---|
| A0 | 4,984 | 24 | 0.48% (0.29–0.70) | 4.8 (3.0–7.0) | baseline | baseline |
| A1 | 6,578 | 40 | 0.61% (0.41–0.82) | 8.0 (5.4–10.8) | **+0.6 to +5.6** | −0.08 to +0.33 |
| A2 | 4,681 | 24 | 0.51% (0.31–0.74) | 4.8 (3.0–7.0) | −2.0 to +2.2 | −0.18 to +0.26 |
| A3 | 6,920 | 47 | 0.68% (0.49–0.88) | 9.4 (6.8–12.2) | **+2.0 to +7.4** | −0.02 to +0.43 |

## Reading (post hoc; treat as hypotheses for SS-D1, not conclusions)

- **The gain is broad across the requested classes, except backpacks.**
  At matched precision, phones, cups, chairs and bottles each gain 4–11 points
  of recall with A1 and A3, with intervals above zero. Backpacks stay at 5–7%
  and their gain is not distinguishable from zero.
- **Every one of these classes is still missed most of the time.** The best
  matched-precision recall is 35% (cups and phones, A3). The phone interval is
  wide, because half B holds only 119 phones.
- **More claims bring more confident wrong labels in absolute terms.**
  - **Share: no evidence of a rise.** The pre-registered G2 result stands: the
    *share* of wrong-label claims did not rise.
  - **Count: a rise.** The s models make 32–39% more high-confidence claims.
    Their high-confidence CONFUSION counts rose from 24 to 40 (A1) and 47
    (A3), with intervals for the rise above zero.
  - **In use.** A user would therefore hear more confidently wrong labels per
    hour, even though each claim is no less reliable on average.
- **The 0.75 cut is not precision-matched.** The s models score higher overall:
  their matched thresholds are 0.59 and 0.60 against 0.55. Part of the
  high-confidence rise may be that shift. This was not analysed further, to
  avoid slicing the data after seeing it. SS-D1 should measure confident wrong
  labels with model-specific thresholds fixed in advance.
- **Counts are small.** Per-class CONFUSION counts are 0–18, so no per-class
  statement about wrong labels is supported.
