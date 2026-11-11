# SS-D1: real-world detector reliability on Second Sight indoor scenes (pre-registration draft)

Status: **DRAFT pre-registration. Not frozen, not approved, not run.**
- Nothing was recorded, annotated, transferred or downloaded for this
  document.
- No private recording was opened.
- No code was written, and no runtime file was changed.

The draft becomes the frozen pre-registration only through a commit that:
- records your approvals (section 11);
- fills in every value marked **[to freeze]**;
- comes after the development data is annotated and **before any holdout
  clip is recorded**.

The system is experimental and is not validated for navigation or mobility
safety. Nothing in SS-D1 changes that, and no result here enables navigation
guidance.

**Evidence labels** are as in SS-005 and SS-PERCEPTION-001: [measured],
[published], [unverified], [hypothesis].

---

## 1. Question and why now

> On Second Sight's own camera, in real indoor scenes, does replacing YOLO11n
> with YOLO11s or YOLO26s make the **spoken output** more reliable? That
> means more correct object identifications and fewer missed everyday
> objects, without more confidently wrong or false audible claims, more
> broken or switched object identities, or unacceptable latency on the
> wearable hardware.

X3 shortlisted YOLO11s and YOLO26s on COCO val2017. At matched precision they
gained 5.0 and 6.0 points of recall, with no rise in the share of confused
labels. But the evidence also showed limits:

- **Wrong labels in absolute terms.** Post hoc, the two models made
  32–39% more high-confidence claims. Their high-confidence confusion counts
  rose from 24 to 40 and 47, with intervals above zero [measured, X3 post hoc].
- **Not our data.** COCO photographs are not Second Sight's camera, viewpoint,
  homes or motion.
- **Not the spoken output.** COCO says nothing about what the user hears.
  Announcements pass through ByteTrack, V0.3 memory and the speech policy.
  SS-004 found that **20 of 23** YOLO11n announcements on S1 were visually
  incorrect [measured].

SS-D1 is therefore the decision-relevant test. Only it can support a
proposal to change the production detector, and that proposal would itself
need separate approval (SS-005 stage 6).

## 2. Arms

| Arm | Detector (weights as in X3, SHA-256 verified) | Primary threshold | Source of the threshold |
|---|---|---|---|
| **D0** | YOLO11n (production) | 0.55 | the live runtime |
| **D1** | YOLO11s | **0.59** | X3's pre-registered matched threshold (COCO half A). Fixed before SS-D1 exists |
| **D2** | YOLO26s | **0.60** | as D1 |

**Same for all arms.** Everything else is identical: `imgsz` 640, FP32,
`max_det` 10, single-label NMS, the default `Detect` head, unchanged
ByteTrack defaults (`bytetrack.yaml`: high 0.25, low 0.1, new track 0.25,
buffer 30, match 0.8), unchanged V0.3 `TrackMemory` and `EventDetector`
(`min_confirmations` 3), and unchanged `SpeechPolicy` (10 s repeat
suppression, `FORBIDDEN_TERMS`).

**What differs.** Only the weights and the confidence threshold handed to the
tracker.

**Secondary threshold set (reported, never used for the primary decision).**
For each arm:
- the lowest threshold whose **development-set** audible-claim precision
  reaches D0's development audible-claim precision at 0.55;
- frozen before the holdout exists;
- included because COCO-matched thresholds may not transfer to our camera.

**YOLO26 box geometry.** YOLO26 can emit rare inverted boxes [measured: 2 in
522,470 raw A3 rows, all at low scores]. The replay drops any inverted or
non-finite box before the tracker, counts the drops per arm, and reports
them. A non-zero count at or above the arm's threshold is reported
prominently, because a runtime would need the same guard.

**Excluded.**
- YOLO26n: not shortlisted by X3.
- Larger models, other families and verifiers: each needs its own approval.
- Any threshold tuned on the holdout.

## 3. Data: SS-D1 recordings

This follows SS-005 §5, with the sizes revised for the claims-per-minute
endpoints.

### 3.1 Capture (by you, on the Mac; never by the assistant)

- **Camera.** The physical camera is verified and recorded per clip. The
  preferred camera is the iPhone 15 Pro Max as a wearable proxy, if it
  becomes the chosen device; otherwise the current camera, index `1`.
  **[to freeze]**
- **Recording.** `tools/record_session.py` (H.264, 30 fps), handheld at chest
  height, scripted, **30 s per clip**.
- **People.** No people other than the user in view. The user's own hands and
  arms are allowed and are annotated.
- **Screens.** Screens may show only content the user owns.

### 3.2 Splits (by day and room, never by frame)

- **Development: 12 clips**, in at least 2 rooms. Used for pipeline checks,
  annotation-guideline checks, the secondary thresholds and the size bins.
- **Holdout: at least 36 clips (18 min)**, recorded on a different day after
  the freeze, including at least one room absent from development.
  - It is sealed with the existing `AccessLog` and opened **once**, for the
    pre-registered comparison.
  - **Size rule.** The final holdout size is set from the development data
    before recording. It is the smallest multiple of 12 clips at which the
    projected 95% interval half-width for the primary endpoint P1 (section 6)
    is ≤ 6 points, capped at 72 clips. Projection is by clip-level bootstrap
    on development. **[to freeze]**

### 3.3 Scene content (one scripted scene list, the same for both splits)

| Theme | What appears | Why |
|---|---|---|
| Everyday COCO objects | cell phone (screen off and on), cup or mug, bottle, chair, backpack, laptop, remote, book, bowl, keyboard, mouse | Missed everyday objects; the X3 per-class findings |
| Small objects | phone, remote, mouse, cup at desk distance (0.5–1 m) and across a room (3–4 m) | Small-object recall |
| Look-alikes and out-of-vocabulary | toilet roll, paper bag, keys, wallet, glasses, patterned bedding or fabric, a tie-like strap | Confidently wrong labels: the S1 failures were roll → "toilet" and bedding → "tie" |
| Screen content | a monitor or TV showing a person and an object; a phone wallpaper with a figure | Screen-versus-real false claims (the E2 bt:116 trigger) |
| Conditions | normal and low light, hand occlusion, a slow pan, a quick turn | Identity stability and fragmentation |

## 4. Annotation (independent of the assistant and the analyst)

- **Who.** A sighted person other than the assistant and the analyst. **[to
  freeze: who]**
- **What.** Boxes at **2 fps** keyframes for every target object, plus:
  - a **persistent physical-object ID** across keyframes;
  - a `displayed_on_screen` flag;
  - an `other_object` box with a free-text name for every salient object
    outside the target list.
- **Tool.** A local tool. CVAT or similar would be a new install and needs
  approval; a minimal local labelling page is the alternative. Nothing is
  uploaded. **[to freeze]**
- **Load.** 12 + 36 clips × 30 s × 2 fps = **2,880 keyframes**. At 1–2 min
  each, that is about **50–100 person-hours**.
- **Agreement gate (development).** A second annotator labels a random 10% of
  development keyframes. The guideline must reach:
  - box match (IoU ≥ 0.5) ≥ 90%;
  - label agreement ≥ 95% on matched boxes;
  - persistent-ID agreement ≥ 95%.

  If not, the guideline is revised on development only, and the check
  repeats.
- **Blindness.** Annotators never see any detector output.

## 5. Procedure (lab only; all code to be written and committed before the freeze)

1. **Cache stage per arm.** Detector inference on every frame of every clip,
   with the `ss004-cache` design: a full-recall cache (conf 0.001,
   `max_det` 300) and a direct live-setting check.
2. **Replay per arm and threshold.** Cache → posthoc filter at the arm's
   threshold and `max_det` 10 → drop inverted boxes → ByteTrack defaults →
   V0.3 `TrackMemory` → `EventDetector` → `SpeechPolicy`.
   - **Audible claim.** An emitted `SpeechRequest` is an *audible claim*: what
     the user would hear.
   - **Recorded per claim:** clip, timestamp, label, box, record ID and
     wording.
3. **Contamination guard.** The D0 replay must reproduce the live D0 pipeline:
   bitwise-equal tracker outputs on the direct live-setting check frames, as
   in SS-004. Arms differ only in detector rows.
4. **Scoring.** Against the independent annotations (section 6). The scorer
   is validated on hand-built fixtures first, as in SS-003A.
5. **Holdout.** Opened once, after the frozen pre-registration and the full
   development run, with every access logged.

## 6. Endpoints

**Matching rule.** A claim or detection at time t is scored against the
nearest keyframe within ±0.25 s. Where none exists, it is "unscorable" and
reported separately; it never counts for or against an arm. Box matching is
IoU ≥ 0.5 with one-to-one greedy assignment, as in the lab scorer.

### 6.1 Primary (holdout; each candidate against D0)

| ID | Endpoint | Definition |
|---|---|---|
| **P1** | **Everyday-object announcement recall** | The share of annotated physical-object appearances that receive a **correct** audible claim within 3 s of first becoming visible. An appearance is a target object visible on ≥ 2 consecutive keyframes. A correct claim has the right label on a box matching that object |
| **P2** | **False audible claims per minute** | Audible claims that are **wrong-label** (matched to an object of another class, an `other_object` or a screen-displayed item) or **nothing-there** (no box at IoU ≥ 0.5), per minute of recording |
| **P3** | **Confidently wrong audible claims per minute** | The subset of P2 whose triggering detection scored ≥ 0.75 |

### 6.2 Secondary (holdout; reported, gated only where stated in section 7)

1. **Correct identification.** Audible-claim precision (correct ÷ scorable).
   Keyframe detection precision and recall per class at the arm's threshold,
   with a per-class confusion matrix.
2. **Small-object recall.** Keyframe recall by **box-area tercile**, with the
   tercile edges fixed on the development annotations **[to freeze]**. Also by
   the absolute COCO bins after scaling to the 640 input.
3. **Missed everyday objects.**
   - the share of physical objects **never** correctly announced in a clip;
   - per-class P1 for phone, cup, bottle, chair, backpack, laptop and remote.
4. **Track fragmentation and identity switches.** From TrackEval on the
   keyframe IDs:
   - IDF1, HOTA, ID switches per 100 object-keyframes, fragmentations per
     physical object;
   - label flips per confirmed record;
   - **label-transfer events**: a memory record whose matched ground-truth
     object changes while its label stays (the E2 bt:116 failure).
5. **Repetition.** Audible claims per minute in total, and repeats per
   physical object.
6. **Screens.** False claims on `displayed_on_screen` items, per minute.
7. **Latency.** On the target hardware (section 8): per-frame detector and
   tracker latency (median, p95), sustained frames per second over a 10-min
   run, peak RAM, and throttling.

### 6.3 Statistics

- **Clip-level paired bootstrap.** 2,000 resamples, seed 0. Clips are
  resampled, never frames, and the arms are paired on the same clips.
- **Intervals.** Rates use 95% percentile intervals. Per-minute endpoints use
  the ratio and the difference against D0.
- **Multiplicity.** Two candidates against one control, so a Holm correction
  applies to the primary gates. Each candidate is judged at its adjusted
  level.
- **Interpretation.** Per-class results are descriptive. Per-class counts
  will be small, so no per-class decision is made.

## 7. Decision rule (holdout, primary thresholds only)

A candidate is a **promotion candidate** only if **all** of the following
hold against D0:

| Gate | Criterion |
|---|---|
| **R1 (missed objects)** | P1 gain ≥ +5 points, with the Holm-adjusted lower confidence bound above 0 |
| **R2 (false claims)** | P2 ratio to D0: upper confidence bound ≤ **1.10** (non-inferiority, a 10% margin) |
| **R3 (confidently wrong claims)** | P3 ratio to D0: upper confidence bound ≤ **1.10** |
| **R4 (identity)** | ID switches per 100 object-keyframes and label-transfer events per minute: each ratio's upper bound ≤ **1.20** |
| **R5 (latency)** | On the target hardware: p95 detector + tracker latency ≤ **100 ms**, sustained ≥ **10 fps** for 10 min, peak RAM within the device budget **[to freeze: device and budget]** |

**Outcomes.**
- **Promotion candidate.** It qualifies for a *separate* proposal to change
  the production detector (SS-005 stage 6).
- **No candidate.** The production detector stays. The result is reported as
  "no shortlisted detector improves real-world reliability enough", and the
  next step returns to verification and unknown-object handling.
- **Mixed result.** For example, R1 passes but R2 or R3 fails: no promotion.
  This is the X3 warning case of more claims bringing more wrong claims.

**Never.** No threshold, gate or arm is changed after the holdout is opened.
A failed candidate is not rescued with the secondary thresholds. The
secondary-threshold results are reported alongside, but they are a
hypothesis for a future experiment, never a promotion basis.

## 8. Wearable hardware and latency

- **The device is not chosen.** The eventual wearable hardware has not been
  chosen. R5 is therefore evaluated in **two steps**:
  1. **Now:** latency on the M2 MacBook CPU, as a proxy reported alongside the
     holdout results. This is not a gate.
  2. **When a device is chosen:** a separate, pre-registered latency run on
     that device with the frozen detectors. R5 is decided there, and the
     candidate stays "pending R5" until then.
- **Prior evidence.** The Codespace CPU latencies (D0 61 ms, D1 155 ms,
  D2 154 ms) [measured, X3] are relative evidence only.
- **Benchmark protocol (frozen with the device).**
  - 10-min sustained run on the device's real camera path;
  - per-frame latency distribution;
  - fps;
  - peak RAM;
  - temperature or throttling flags;
  - for an accelerator path (Core ML, Neural Engine, GPU), numerical
    equivalence against the CPU cache on development frames before any
    timing is trusted.

## 9. Resources (estimates)

| Item | Estimate |
|---|---|
| Recording | 48 clips × 30 s, plus setup: about 2–3 h of your time over two days |
| Annotation | about 50–100 person-hours by an independent annotator (section 4) |
| Lab engineering | SS-D1 cache, replay, claim scorer, TrackEval wiring, fixtures and tests: about 2–3 days |
| Compute | 48 clips × 900 frames = 43,200 frames per arm, cache plus live check. Codespace CPU about 1 h (D0) + 2 × 2.5 h (D1, D2), about 6 h, about $2.20 at about $0.36/h. M2 roughly half that [hypothesis]. RAM under 2 GB per stage [measured, X3] |
| Downloads | none: the weights are already verified locally |
| Money | Codespace hours only (in the allowance if available). An annotation tool or annotator payment would need separate approval |

## 10. Privacy

- **Where data lives.** Recordings show your home. By default they stay on
  the Mac (`recordings/`, git-ignored) and SS-D1 runs there.
- **The Codespace.** It is used only if you separately approve a transfer,
  with the transfer method and the deletion afterwards stated in that
  approval.
- **Never.** No imagery or derived frames are committed, uploaded or sent to
  any cloud model or API.
- **What may be committed.** Annotation files, claim logs and results are
  private but contain no imagery. They are committed only with your approval,
  and like the X1/X3 evidence only after an audit for imagery and personal
  data.

## 11. Approvals needed before anything is recorded or built (a yes or no for each)

1. **This design.** The arms, thresholds, endpoints and gates R1–R5. Change
   any value now, before the freeze; nothing changes after it.
2. **Recording.** The development clips now, and the holdout later, after the
   freeze. Also the camera choice (section 3.1).
3. **Annotation.** The annotator, the tool (any install), and the
   agreement-check procedure.
4. **Lab code.** SS-D1 stages in `second_sight_lab/` with fixtures and tests.
   No runtime change.
5. **Where it runs.** On the Mac (default), or in the Codespace after a
   private-data transfer decision.
6. **Resource rule for the chosen platform.** On macOS, the pre-registered E3
   rule. On Linux, the X1/X3 rule (20% floor), applied to SS-D1 only if you
   approve it.
7. **Latency.** M2 proxy now. A device-specific R5 run later, when the
   wearable hardware is chosen.

Until then, SS-D1 is a draft. Nothing in it has been run, and no detector is
promoted.
