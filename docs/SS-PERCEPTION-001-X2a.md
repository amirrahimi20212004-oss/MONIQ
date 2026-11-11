# SS-PERCEPTION-001 X2a: unfamiliar-object mislabelling and missed objects from archived claims (pre-registration)

Status: **frozen pre-registration (2026-11-11), committed before any real-data scoring.**
`docs/SS-PERCEPTION-001.md`, its run logs, the X1/X3 evidence archive and the
SS-D1 draft are unchanged. No runtime file is changed. The E3 flag
`LINUX_AMENDMENT_APPROVED` stays `False`; `X1_RULE_APPROVED` and the X3 approval
are untouched and do not cover X2a.

The system is experimental and is not validated for navigation or mobility
safety. **No result in this document is evidence about real-world spoken
output or spoken safety, and no runtime change is authorised by it.**

Evidence labels as in SS-PERCEPTION-001: [measured], [observed], [published],
[unverified], [hypothesis].

**Before this commit, the only executions were:**
- HEAD requests and one download of the LVIS v1 val annotation zip (64.0 MB);
- re-hashing the committed evidence archive and recounting its claims;
- metadata-only reads of LVIS: image ids, category names, synsets, synonyms,
  definitions, and per-image negative / not-exhaustive lists;
- the unit tests on synthetic data (`tests/test_lab_x2a.py`).

No archived claim was matched against any LVIS annotation, and no LVIS box was
looked at for any claim, before this commit.

---

## 1. Approval (2026-11-11) and how it is applied

Decision 1 (conditional approval): design and feasibility first; the
annotation download and the analysis only if the feasibility checks pass, this
pre-registration is committed, and all resource limits hold.

| Restriction | How X2a satisfies it |
|---|---|
| No paid APIs, upgrades or new Codespaces | Runs in the existing Claude cloud container; CPU only; no API calls |
| No model downloads or inference | No model is loaded; the stage imports no model code |
| No private recordings or personal imagery | No image of any kind is read; COCO images are never downloaded |
| Only archived detections and minimum public annotations | The 13,723 archived X1 claims (in Git) and one LVIS file, `lvis_v1_val.json` |
| ≤ 250 MB compressed download | 64,026,968 B downloaded (the train file, 350 MB, is not needed and was not fetched) |
| ≤ 2 GB extra disk | 265 MB on disk (zip + JSON), plus run outputs (tens of MB) |
| ≤ 60 min execution | Enforced: the supervisor terminates the stage at 3,600 s (`x2a.TIME_LIMIT_S`) |
| ≥ 20% available memory | Enforced: `x2a.X2A_RULE` is the SS-CLOUD-002 Linux rule with the free-memory floor at 20% |
| No runtime change | Lab-only files: `second_sight_lab/x2a.py`, `x2a_taxonomy.py`, two CLI commands, tests, this document |

**Network change.** The official LVIS host was denied by the session's default
network policy. A personal environment ("Second-Sight") was created, with the
user's approval in the app, that allows exactly `dl.fbaipublicfiles.com` (the
annotation file) and `www.lvisdataset.org` (the licence text). Nothing else
was added.

**Ordering note.** The approval asked for the image overlap to be verified
before downloading. No public list of LVIS val image ids exists outside the
annotation file itself, so the overlap could only be verified by reading that
file. The download was therefore made after checks 2 (size, licence, free
access) passed, and before this freeze only the file's metadata was read
(section 3).

---

## 2. Question, and what the archived claims can and cannot establish

> Among the confident detections YOLO11n actually emits at the live setting
> on COCO val2017, how many are confident COCO names given to objects
> outside COCO's 80-class vocabulary, as identified by independent LVIS
> annotations? And how many annotated everyday unfamiliar objects receive a
> wrong name, or no announcement at all?

COCO scoring cannot see this. An unfamiliar object called "toilet" is a
BACKGROUND false positive in X1/X3, and BACKGROUND was never gated, because
COCO's annotations are not exhaustive.

**What `claims.json` holds** [observed]: for each of 13,723 live-setting claims
(conf > 0.55, `max_det` 10, single-label NMS, YOLO11n, `imgsz` 640) the image
id, box (x1, y1, x2, y2 in original-image pixels), label, score, and its X1
COCO category (TP / CONFUSION / BACKGROUND / LOCALISATION / DUPLICATE /
IGNORED). It is the X1 run `20261110T012733557768Z-x1-verify-2e0b25c0`, read
from the committed archive and checked against `FILES.sha256`.

**It can establish:**
- the LVIS identity of the object under each claim, wherever LVIS annotated
  one;
- whether the claimed class is verified absent at that location;
- for every LVIS-annotated object, whether any live claim landed on it.

**It cannot establish:**
- **Anything below the live threshold.** Scores ≤ 0.55 were never archived,
  so no recall-versus-threshold curve, AP or threshold change can be studied.
  The full-recall cache (conf 0.001) is not in Git (section 9).
- **Anything about other detectors.** YOLO11s / YOLO26s claims were not
  archived. X2a says nothing about whether the X3-shortlisted models make
  more or fewer unfamiliar-object mislabels (section 9).
- **Anything needing pixels.** There are no images, so no visual check of a
  case, no crop-based method and no re-inference.
- **Tracking or speech.** These are per-frame detections on photographs. The
  tracker, V0.3 memory, the 3-confirmation rule and the speech policy are not
  applied, so this is not what a user would hear.
- **Second Sight conditions.** COCO photographs are not the wearable camera,
  the user's homes or motion. YOLO11n was trained on COCO train2017; the
  val2017 images are held out from training but are a heavily used benchmark.

---

## 3. Feasibility results (checks 1–2)

### 3.1 Source, licence and size [observed 2026-11-11]

| Item | Value |
|---|---|
| File | `https://dl.fbaipublicfiles.com/LVIS/lvis_v1_val.json.zip`, the link on `www.lvisdataset.org` |
| Licence | "The LVIS annotations along with this website are licensed under a Creative Commons Attribution 4.0 License. All LVIS dataset images come from the COCO dataset" (site text). Free, no account, no payment |
| Zip | 64,026,968 B (= `Content-Length`), Last-Modified 2020-06-17, SHA-256 `5cae9a3c79aadb667550c2b5dcf7f4d86e059a41ec91ef690225b667e28e9ba5`. The ETag is multipart, so no vendor MD5 is available to compare |
| JSON | `lvis_v1_val.json`, 201,235,232 B, zip CRC verified, SHA-256 `2bf946b92c3037f53c172d80017f5b74ea035f00a21b20e0766b3b638b2363f9` |
| Stored at | `~/Second-Sight-data/lvis/`, outside Git. Not committed and not redistributed |
| Contents | 19,809 images, 244,707 annotations, 1,203 categories (405 frequent, 461 common, 337 rare) |
| Memory | Loading the JSON in Python: 1.2 GB peak RSS [measured] |

### 3.2 Image overlap (exact, not assumed) [measured]

| Set | Images |
|---|---|
| COCO val2017 (Phase 1 / X1 image list) | 5,000 |
| LVIS v1 val | 19,809 (4,809 from val2017, 15,000 from train2017) |
| **val2017 ∩ LVIS v1 val (covered)** | **4,809** (191 val2017 images are absent from LVIS) |
| Covered images with ≥ 1 LVIS annotation | 4,752 |
| val2017 images holding ≥ 1 archived claim | 4,649 |
| … of which covered | 4,493 |

- The 15,000 train2017 images in LVIS val are **excluded**: YOLO11n was trained
  on them, and no claims exist for them.
- Claims on the 191 uncovered images are excluded and counted.
- Covered images carry on average 8.9 verified-negative and 0.25
  not-exhaustive categories.

These coverage counts are frozen (`x2a.EXPECTED_COVERAGE`). Any difference in
the run fails gate Q0.

---

## 4. Taxonomy (check 3): `second_sight_lab/x2a_taxonomy.py`

Each LVIS category c relates to each COCO class k in one of four ways:

| Relation | Rule | Source |
|---|---|---|
| **EXACT** | The official COCO→synset map | `lvis-dataset/lvis-api` `data/coco_to_synset.json` at commit `7d7f07d`, SHA-256 `e6d4a9ae…9b40` (BSD-2), copied verbatim. 79 of 80 resolve in LVIS v1 |
| **SUBTYPE** | c is a kind of k, so calling it k is correct (mug → cup; armchair → chair; puppy → dog; pickup truck → truck) | Curated; listed in full in the module |
| **AMBIGUOUS** | c is a superclass of k or overlaps k's COCO usage (table / dining table, monitor / tv, telephone / cell phone, stool / chair), or is a part, contents or worn item that usually shares k's box (garments / person, drinks / cup, soup / bowl, cushion / couch) | Curated; listed in full |
| **OOV** | c is EXACT, SUBTYPE or AMBIGUOUS for no COCO class | Derived |

- **ACCEPT(k)** = EXACT ∪ SUBTYPE. No category is ACCEPTed by two COCO classes
  (enforced at load).
- **Hot dog.** Its synset `frank.n.02` has no LVIS v1 category, so hot dog
  claims are UNMAPPED (unresolvable). `sausage` is AMBIGUOUS for hot dog.
- **Counts** [measured on the real category list]: 1,203 categories; 208 in
  some ACCEPT set; 254 AMBIGUOUS links; **810 OOV**.
- **Superclass and ambiguity policy.** Whenever correctness depends on a naming
  convention, the case is made AMBIGUOUS, never OOV. This makes the
  confirmed-mislabel count a lower bound by design.
- **Household unfamiliar objects** = `coco.NOT_IN_COCO`, written in SS-003
  before X2a, resolved to LVIS names:

  | Item | LVIS categories |
  |---|---|
  | toilet roll | toilet_tissue |
  | keys | key |
  | wallet | wallet |
  | glasses | spectacles, sunglasses |
  | medicine packaging | medicine |
  | shoes | shoe, boot, sandal, slipper, flip-flop |
  | coat | coat |
  | pen | pen |
  | plate | plate, paper_plate, salad_plate |

  - **Not measurable** (no LVIS v1 category): door, stairs, charger / cable,
    light switch.
  - **Coat** is also AMBIGUOUS for person claims, because a worn coat shares
    the person's box. It still counts as a household object for the object
    analysis.
- The taxonomy is frozen with this commit. A wrong entry discovered later is
  reported, never fixed in this experiment.

---

## 5. LVIS incompleteness (check 4)

LVIS is federated. Per image, a category is:
- **positive** (it has annotations; all its instances are marked unless it is
  listed in `not_exhaustive_category_ids`);
- **verified negative** (`neg_category_ids`);
- or **unknown**: not evaluated, and its absence says nothing.

X2a never treats an unannotated region or an unevaluated category as
background truth:
- **"Claimed class confirmed absent here"** requires that k's EXACT category is
  verified negative in the image, or is positive and exhaustively annotated,
  with no ACCEPT(k) box at IoU ≥ 0.1 to the claim.
- **Strict sensitivity:** the same condition for **every** ACCEPT(k) category.
  It is reported, not gated.
- **A claim on no LVIS box** is never called a mislabel of an unfamiliar
  object. At most it is "claimed class absent, object unknown", or else
  unresolvable.
- **Objects:** an existing LVIS annotation is real even if its category is
  not-exhaustive, so object-level misses use annotations only and need no
  negative information.

---

## 6. Rules (check 5): matching, statuses, denominators

**Geometry.**
- LVIS `bbox` [x, y, w, h] is converted to [x1, y1, x2, y2].
- IoU is box IoU in original-image pixels (the claims' frame).
- **Match** means IoU ≥ 0.5; **near** means IoU ≥ 0.1.
- Matching is claim-centric (several claims may match one object). X1's
  DUPLICATE category is carried along for reference.

**Thresholds.**
- All archived claims have score > 0.55 (the live setting); no other threshold
  is applied.
- **Confident regime:** score ≥ 0.75, as in X1/X3.

### 6.1 Claim status (exactly one; the order is fixed; check 6)

For a claim of class k in a covered image:

| # | Condition | Status | Resolved? |
|---|---|---|---|
| 0 | k = hot dog | `unmapped_class` | no |
| 1 | an ACCEPT(k) box matches | `lvis_correct` | yes |
| 2 | some box matches, and any matching box is AMBIGUOUS for k | `ambiguous_relation` | no |
| 3 | the highest-IoU matching box (ties: lowest annotation id) is ACCEPTed by another class j | `in_vocab_confusion` (true class j) | yes |
| 4 | … it is AMBIGUOUS only for other classes | `in_vocab_related` | yes |
| 5 | … it is OOV, and an ACCEPT(k) box is near | `oov_near_claimed_class` | no |
| 6 | … it is OOV, and k is confirmed absent (section 5) | **`oov_mislabel_confirmed`** | yes |
| 7 | … it is OOV, otherwise | `oov_mislabel_unconfirmed` | no |
| 8 | no box matches; an ACCEPT(k) box is near | `localisation` | yes |
| 9 | no box matches; k is confirmed absent | `class_absent_no_lvis_object` | yes |
| 10 | otherwise | `no_lvis_evidence` | no |

- **Confirmed unfamiliar-object mislabel:** status 6.
- **Upper bound:** statuses 5 + 6 + 7, every claim on an LVIS-identified OOV
  object.
- **Unresolvable:** statuses 0, 2, 5, 7 and 10, always reported with counts.

### 6.2 Object status (every LVIS annotation in a covered image)

**Household unfamiliar objects** (section 4 list):

| Status | Condition |
|---|---|
| `silent` (confirmed miss: no announcement) | no claim matches it |
| `named_wrong_confirmed` | a claim matches it with status 6 and this annotation as its match |
| `covered_by_correct_claim` | every matching claim is `lvis_correct` for another, co-located object (e.g. a worn coat under a correct "person") |
| `unresolved` | otherwise |

**In-vocabulary objects** (in some ACCEPT(k)):

| Status | Condition |
|---|---|
| `detected` | a claim of class k matches it |
| `silent` (confirmed miss) | no claim matches it |
| `named_wrong` | a claim of another class has it as its `in_vocab_confusion` match |
| `unresolved` | otherwise |

- Objects in AMBIGUOUS-only or other OOV categories are not scored as objects.
- Size bins use LVIS mask `area` with the COCO bins: small < 32², medium
  < 96², large.

### 6.3 Denominators and intervals

- **Shares of claims:**
  - denominator: all covered claims (80 classes), and the 27 primary classes
    (`coco.HOUSEHOLD + HOUSEHOLD_EXTRA`, as in X1/X3);
  - also within the confident regime;
  - **per 1,000 covered images:** the denominator is all 4,809 covered images,
    including images without claims.
- **Object shares:** the denominator is the objects in the group.
- **Intervals:**
  - Wilson 95%, which assumes independence and is shown for reference only;
  - **image-level percentile bootstrap**, primary: 2,000 resamples, seed 0,
    over the 4,809 covered images.
- **Score separation** (descriptive): AUROC of the detector score,
  `lvis_correct` against `oov_mislabel_confirmed`, with the same image
  bootstrap. To be compared with X1's 0.757 for TP against CONFUSION, which
  used a different reference.

---

## 7. Gates and decision

| ID | Criterion | Outcome |
|---|---|---|
| **Q0** | Execution validity: archive, claims, image list and LVIS hashes; 13,723 claims; X1 category counts (all and primary); coverage counts (section 3.2) all equal their frozen values | fail → FAIL |
| **Q1a** | Mapping validity: Wilson 95% upper bound of `oov_mislabel_confirmed` among X1-TP claims ≤ 1.0%. A claim COCO calls correct and LVIS calls a confirmed OOV mislabel indicates a taxonomy gap | fail → FAIL |
| **Q1b** | Mapping validity: `lvis_correct` ≥ 90% of X1-TP claims whose EXACT LVIS category is annotated in the image | fail → FAIL |
| **Q2** | Resolvability: resolved share of X1 non-TP, non-IGNORED claims (80 classes) | ≥ 50% PASS; 25–50% INCONCLUSIVE; < 25% FAIL |
| **Q3** | Bound width: upper-bound share minus confirmed share, over all covered claims | ≤ 1.0 point PASS; else INCONCLUSIVE |
| **Q4** | Sample: pooled annotated household objects in covered images | ≥ 100 PASS; 30–99 INCONCLUSIVE; < 30 FAIL |

**Decision.**
- **FAIL** if Q0, Q1a or Q1b fails, or Q2 or Q4 is FAIL.
- Otherwise **INCONCLUSIVE** if Q2, Q3 or Q4 is INCONCLUSIVE.
- Otherwise **PASS**.

**What the decision means.** It is about the objective approved in Decision 1:
whether archived YOLO11n claims plus LVIS v1 can **quantify**
unfamiliar-object mislabelling and missed annotated objects with useful
precision.
- **PASS:** the quantities are measurable.
- It does **not** mean YOLO11n behaves well, and it is not a
  detector-improvement result.

**Reported, not gated:**
- every status count;
- the X1-category × status cross-table;
- the confirmed share and per 1,000 images, overall and confident;
- the strict-sensitivity count;
- the top 40 (claimed label → LVIS category) pairs among confirmed mislabels;
- confirmed mislabels by claimed label;
- household objects by item and size;
- in-vocabulary objects by primary class and size;
- the score AUROC;
- resources.

---

## 8. Validation before real data (check 8)

`tests/test_lab_x2a.py`: 34 synthetic tests, all passing at this commit.

- **Taxonomy:**
  - relations;
  - household items never ACCEPTed;
  - refuses unknown names, a mapped hot dog and a wrong class list.
- **Every claim status**, including:
  - IoU exactly 0.5;
  - near-threshold boundaries (0.087 vs 0.1);
  - AMBIGUOUS taking precedence over a better OOV match;
  - the highest-IoU tie rule;
  - confirmation by a verified negative, and by an exhaustive positive;
  - the not-exhaustive flag blocking confirmation;
  - strict versus primary confirmation.
- **Every object status**, including a worn coat under a correct person.
- **Statistics:**
  - Wilson values;
  - weighted AUROC against brute force;
  - bootstrap reproducibility.
- **End to end:** a 4-image synthetic dataset with known answers, including an
  uncovered image.
- **Decision logic** for every gate boundary.
- **Inputs:**
  - the committed archive verifies;
  - a tampered archive and a wrong LVIS file are refused.
- **Supervisor:**
  - a clean child;
  - abort at the 20% floor;
  - abort at the time limit;
  - the stage refuses to run unsupervised.

The full repository suite was also run in this container. Its 49 errors are
all missing modules (ultralytics, cv2, lap, scipy, pycocotools, absent here).
They are identical with and without the X2a changes, and there are no
assertion failures.

---

## 9. Missing stronger-detector outputs and what GitHub preserves (Decision 2)

The old Codespace is treated as possibly inaccessible. Nothing was attempted
against it.

**Missing (only in the Codespace's git-ignored `lab_cache/`; SHA-256 values are
in the archived `inference.json` files):**

| Run | Full-recall cache (conf 0.001, `max_det` 300) | Live rows (conf > 0.55, `max_det` 10) |
|---|---|---|
| X1 coco-infer, YOLO11n | `…coco-infer-fefb26ad.npz` `178b63ae…bbbfc` | `…-live.npz` `7189fd0b…18315` |
| X3 A0 YOLO11n | `…x3-infer-A0-51c63567.npz` `38a17ba4…32951` | `…-live.npz` `59086673…e7bae` |
| X3 A1 YOLO11s | `…x3-infer-A1-3aa48957.npz` `fd24378b…e8c76` | `…-live.npz` `c9259dba…bfd02` |
| X3 A2 YOLO26n | `…x3-infer-A2-4185f86a.npz` `98230b49…19da` | `…-live.npz` `a733aba3…326d` |
| X3 A3 YOLO26s | `…x3-infer-A3-81ce68bd.npz` `61fd8448…e948` | `…-live.npz` `97d65bf1…13fd` |

**What is lost with them:**
- per-detection rows for YOLO11s, YOLO26n and YOLO26s;
- every sub-threshold row, for every model.

So the X3 matched-threshold analyses, the post hoc per-class tables and any
X2a-style scoring of the stronger detectors cannot be recomputed from GitHub.

**Reproducible from GitHub alone:**
- every reported X1 and X3 number, as recorded result files (`metrics.json`,
  reports and supervisor samples in the v1 archive);
- the 13,723 YOLO11n live-setting claims with boxes, scores and X1 categories;
- the image list and its hashes;
- all code, the pre-registrations and the approvals.

From public sources plus approved compute (weights and COCO download, then
inference), the X3 caches can be regenerated. The arms are hash-pinned, and A0
was shown to be bitwise reproducible on Linux. That needs renewed approval:
model downloads and inference are not authorised now.

**Proposed free recovery (not acted on; for your decision):**
1. **You check** github.com/codespaces for the old Codespace. Starting a
   stopped Codespace is free within the included allowance; I have no access
   to it.
2. **If it exists**, you run, inside it, one `tar` of
   `lab_cache/x3/*.npz` and `lab_cache/coco_val2017/*-fefb26ad*.npz`, and
   verify the 10 SHA-256 values above.
   - The files hold detection boxes, scores and class ids only: no imagery
     and no personal data. Their size should be checked first.
   - They are then committed as an evidence archive `v2` on this research
     branch, as was done for v1, if they are under GitHub's 100 MB per-file
     limit.
3. **If it does not exist**, nothing is recoverable for free. Regeneration
   needs approval of downloads and about 1–1.5 h of CPU inference.

---

## 10. Procedure

```bash
cd /home/user/Second-Sight            # Claude cloud container; system Python 3.13 with numpy
python3 -m unittest tests.test_lab_x2a
python3 -m second_sight_lab x2a-run x2a-score
```

- `x2a-run` checks Linux monitoring readiness and the X2a rule. It then runs
  `x2a-score` as a child, sampling memory each second.
- It aborts on:
  - < 20% free (3 strikes);
  - an OOM kill;
  - a lost metric;
  - a limit hit or a PSI strike;
  - 3,600 s of wall time.
- `x2a-score` refuses to run unsupervised. It writes `metrics.json`,
  `claims_lvis.json` (per-claim status), `objects_lvis.json` and `report.md`
  into a new `lab_results/` run directory with a manifest. The run is
  authoritative only from a clean Git tree.
- One run only. No retries with changed rules; a crash is reported as such.

## 11. Interpretation fixed in advance

- **Development evidence.** It is about one detector's live-setting behaviour
  on public photographs. It is not evidence of improved real-world spoken
  output or safety.
- **A confirmed mislabel rate is a lower bound.** It counts only cases LVIS
  can confirm. The upper bound adds every claim on an LVIS-identified OOV
  object.
- **If the rate is material**, compared with X1's in-vocabulary CONFUSION
  count on the same images, then the COCO-based X1/X3 confusion gates
  understated confident wrong naming. Any later detector or verifier
  comparison should then include an LVIS-based unfamiliar-object endpoint.
- **Comparing YOLO11s / YOLO26s on this endpoint** needs their claims, which
  are missing (section 9).
- **No decision about thresholds, verifiers, "unknown" outputs or the
  production detector follows from X2a.**

---

# X2a run log (added after the run; sections 1–11 are unchanged)

**Outcome: INCONCLUSIVE.**
- **Passed:** validity and mapping (Q0, Q1a, Q1b) and the household sample
  (Q4).
- **Inconclusive:** resolvability (Q2: 42.8% < 50%) and bound width (Q3:
  1.49 points > 1.0).
- **Nothing was changed after seeing results:** no rule, threshold, taxonomy
  entry or gate.

## Runs (commit `a472cc6`, clean tree, every manifest verified)

| Attempt | Run | Result |
|---|---|---|
| 1 | supervisor `20261111T174124863169Z-x2a-supervisor-6ca084b8` | **Failed before scoring** (exit 1, 1.0 s) |
| 2 | supervisor `20261111T174137554260Z-x2a-supervisor-6ca084b8` → `20261111T174142277970Z-x2a-score-5f38dd02` | **Completed** (exit 0), authoritative |

**Attempt 1.** In this container `~` is `/root`, so the stage looked for LVIS
at `/root/Second-Sight-data/lvis/` and raised `FileNotFoundError`.
- It had verified the archive and claim counts.
- It had matched nothing.

**The fix.** A symlink `/root/Second-Sight-data → /home/user/Second-Sight-data`,
the same arrangement as the Codespace's `~/Second-Sight-data`. Code, rules and
command were unchanged, and the identical command was re-run once.

**Resources (attempt 2).**

| Item | Value |
|---|---|
| Supervised wall time | 8.0 s (scoring 2.2 s) |
| Child peak RSS | 1,411 MB |
| Minimum free memory | 88% (floor 20%), 13.7 GB cgroup limit, no swap |
| Strikes, aborts, OOM kills | none |
| Download | 64.0 MB, once |
| Disk | 253 MB of data outside Git, plus 5.8 MB of run outputs |

The whole session stayed far inside the 60 min, 250 MB, 2 GB and 20% limits.

**Evidence archive.** `research_evidence/ss-perception-001-x2a/v1/`: both
supervisor runs and the score run, 11 files, tar.xz 328,172 B, SHA-256
`17c8c206…a5b1a4`.

## Coverage

- **Images:** 4,809 of 5,000 val2017 images are covered by LVIS v1 val (191
  are not).
- **Claims:** 13,410 of 13,723 claims are on covered images; 313 are excluded.
- **By class:** 8,034 of the covered claims are in the 27 primary classes.

## Gates

| Gate | Measured | Result |
|---|---|---|
| Q0 validity | all hashes, 13,723 claims, X1 category counts, coverage 4,809 / 4,649 / 4,493 | PASS |
| Q1a TP claims that LVIS calls confirmed OOV | 1 of 12,097 (Wilson upper 0.047%). The case: COCO "bowl" TP, LVIS "pot" | PASS |
| Q1b TP claims LVIS-correct where the exact category is annotated | 96.1% (4,375 of 4,553) | PASS |
| Q2 resolved share of X1 non-TP, non-ignored claims | **42.8%** (509 of 1,189; Wilson 40.0–45.6%). Primary classes only: 26.5% (161 of 607) | **INCONCLUSIVE** |
| Q3 upper minus confirmed OOV share | **1.49 points** (1.55% − 0.06%) | **INCONCLUSIVE** |
| Q4 household objects | 1,955 | PASS |

## Claims: confident COCO names on unfamiliar (OOV) objects

Intervals are image-level bootstrap 95%.

| Scope | Confirmed OOV mislabels | Upper bound (all claims on an LVIS-identified OOV object) | X1 in-vocabulary CONFUSION, same images |
|---|---|---|---|
| All 80 classes, all claims (13,410) | **8 (0.06%; 0.02–0.10%)**, 1.66 per 1,000 images (0.62–2.91) | **208 (1.55%; 1.29–1.83%)** | 284 (2.12%) |
| 27 primary classes (8,034) | 5 (0.06%; 0.01–0.12%) | 124 (1.54%; 1.25–1.85%) | — |
| Score ≥ 0.75, all classes (8,205) | 1 (0.01%; 0.00–0.04%) | 82 (1.00%; 0.76–1.27%) | 73 |
| Score ≥ 0.75, primary (4,918) | 1 (0.02%; 0.00–0.06%) | 41 (0.83%; 0.58–1.09%) | 23 |

**The 8 confirmed cases.** Strict confirmation also holds for 5 of them.

| Claimed | LVIS object | Score |
|---|---|---|
| car | trash can | 0.65 |
| bowl | cooking pot | 0.71 |
| vase | saltshaker | 0.57 |
| spoon | spatula | 0.63 |
| cell phone | camera | 0.70 |
| cell phone | iPod | 0.57 |
| skateboard | camera | 0.64 |
| vase | sculpture | 0.75 |

**Most frequent unconfirmed or near cases (200).** These are not counted as
mislabels:
- bottle on soap (12);
- horse on donkey (8);
- sheep on goat (7);
- person on statue (5);
- dining table on tray (5);
- sports ball on lemon (5);
- cup on candle (4).

**Status counts, all classes.**

| Status | Claims | Resolved? |
|---|---|---|
| lvis_correct | 4,984 | resolved |
| in_vocab_confusion | 207 | resolved |
| in_vocab_related | 55 | resolved |
| oov_mislabel_confirmed | 8 | resolved |
| localisation | 222 | resolved |
| class_absent_no_lvis_object | 73 | resolved |
| no_lvis_evidence | **6,924** | unresolvable |
| ambiguous_relation | 698 | unresolvable |
| oov_mislabel_unconfirmed | 194 | unresolvable |
| oov_near_claimed_class | 6 | unresolvable |
| unmapped_class (hot dog) | 39 | unresolvable |

- **No LVIS evidence:** 4,531 of the 6,924 are "person" claims.
- **Ambiguous relation:** 397 of the 698 are "person" claims, mostly on
  garments.

**Score separation** (descriptive). The AUROC of the detector score,
LVIS-correct against confirmed OOV, is 0.835 (0.753–0.910). It rests on only
8 positives, so it does not support any statement about how well confidence
flags unfamiliar objects.

## Objects: missed and wrongly named

**Household unfamiliar objects (1,955 annotated; 76% small).**

| Status | Objects | Share (95% interval) |
|---|---|---|
| Silent: no live claim on the object | 1,884 | **96.4% (95.1–97.6%)** |
| Named wrong (confirmed) | 0 | 0 |
| Covered by a correct claim on another object (e.g. a person) | 16 | 0.8% |
| Unresolved | 55 | 2.8% |

Silent by item:

| Item | Silent / annotated |
|---|---|
| toilet roll | 72 / 72 |
| keys | 33 / 33 |
| wallet | 7 / 8 |
| glasses | 507 / 507 |
| medicine | 20 / 21 |
| shoes | 743 / 745 |
| coat | 131 / 175 |
| pen | 51 / 51 |
| plate | 320 / 343 |

**In-vocabulary objects (22,376 LVIS annotations ACCEPTed by a COCO class).**

| Status | Share |
|---|---|
| Detected | 22.8% (21.1–24.6%) |
| Silent | 76.2% |
| Named as another COCO class | 0.8% |
| Unresolved | 0.3% |

- **By size:** detected 5.3% of small, 32.3% of medium and 69.1% of large
  objects.
- **Primary classes:** 22.2% detected.

| Class | Detected / annotated |
|---|---|
| book | 10 / 1,295 |
| backpack | 10 / 215 |
| chair | 99 / 740 |
| bottle | 120 / 561 |
| cup | 100 / 440 |
| cell phone | 37 / 131 |
| remote | 20 / 123 |
| tv | 76 / 103 |

These rates are lower than COCO's (35.1% recall) mainly because LVIS annotates
more small instances. They are not comparable with the X3 recall numbers.

## What this means (as fixed in section 11)

- **What could be measured.**
  - **Mapping and inputs are valid.** The taxonomy almost never contradicts
    COCO, and LVIS agrees with 96% of COCO-correct claims where it annotates
    the class.
  - **Household unfamiliar objects are measurable.** On COCO photographs,
    YOLO11n at the live setting says **nothing** about 96% of them, and in no
    case could LVIS confirm a wrong name. Most of them are small.
  - **This does not reproduce the S1 failures.** On COCO, toilet rolls were
    silent 72 of 72 times. That says nothing about S1, where a close-up roll
    was called "toilet".
- **What could not be measured with useful precision: the confident-mislabel
  rate.**
  - The confirmed rate (0.06%) is a strict lower bound.
  - The upper bound (1.55%) is about three-quarters of the in-vocabulary
    confusion rate on the same images (2.12%).
  - LVIS's federated design rarely verifies that the claimed class is absent,
    so 194 of the 208 candidates stay unconfirmed. Many of them look like
    genuine mislabels (soap called "bottle", a goat called "sheep", a statue
    called "person"), but the frozen rule does not allow counting them.
  - **So it is unsettled** whether YOLO11n's confident names on unfamiliar
    objects are negligible or comparable to its in-vocabulary confusions.
- **What it is not.** Not evidence about Second Sight's camera, homes, speech
  output or spoken safety, and not evidence about YOLO11s or YOLO26s (their
  claims are missing, section 9). No runtime, threshold or detector decision
  follows.

## Not done

- No rule, threshold, taxonomy entry or gate was changed after the run.
- No second scoring run, no images, no model, no inference, no private data.
- The 208 candidates were not visually adjudicated. That would need COCO
  images and an independent reviewer, as a new pre-registered step.
