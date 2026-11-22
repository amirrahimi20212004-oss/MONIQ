# SS-LEARNING-001: Continuous Self-Improving Perception Engine

Audit, architecture, decisions and staged plan.

Status: **Stage 1 audit complete.** Implementation proceeds on branch
`claude/fervent-einstein-2r9vy7`, created from `main` at `6e68f36`.

**Preserved:**
- No production runtime change. `second_sight.py`, `second_sight_core/`,
  `second_sight_diag/` and `second_sight_lab/` are not edited. The engine is
  never imported by the runtime.
- No existing file is edited at all. The engine adds new files only:
  `second_sight_learning/`, `tests/test_learning_*.py` and this document.
  `tests/test_learning_isolation.py` enforces this against the base commit.
- No research branch is touched (`ss-perception-001-x1`, `-x2a`, `-x4`,
  `ss-perception-002`, `claude/serene-babbage-fzcllc`).
- No model was downloaded, no inference was run, and no real image was read.

Evidence labels follow the research docs: [measured], [observed],
[published], [unverified], [hypothesis].

---

## 0. What was audited, and what was deliberately not opened

| Audited (read only) | How |
|---|---|
| `main` @ `6e68f36` (95 tracked files, 44 commits) | full file list; README; lab docs; lab modules read in full or by signature |
| Research line `main` → `ss-perception-001-x1` → `-x2a` → `-x4` → `ss-perception-002` @ `b646665` (34 commits, 107 files, +22,037 lines; linear history, verified with `git merge-base --is-ancestor`) | commit messages, file names and line counts (`git diff --stat`), protocol documents, lab code signatures |

**Not opened, by design** (directive §16):
- any image file;
- any sealed key, holdout id list or ledger;
- the `research_evidence/**` archives;
- the P2-B pilot selection (`manifest.json`, `checksums.sha256`, `provenance.json`) and workspace;
- `lab_results/` and `lab_cache/` (neither exists in this container).

P2-TEST and the X4 holdout are known only from their **protocol
definitions**.

### 0.1 Where the protected research lives (by path, not opened)

| Directive item | Location (all on `ss-perception-002`, none on `main`) |
|---|---|
| P2-B.3 pilot | `second_sight_lab/p2b_pilot*.py`, `tools/p2b_pilot_*`, `docs/SS-PERCEPTION-002-P2B-PILOT.md`, `docs/p2b-pilot/`, `research_evidence/ss-perception-002-p2b-pilot/` |
| Frozen annotation protocol | `docs/SS-PERCEPTION-002-P2B.md`, `docs/p2b/*.md` |
| Annotation tool and scorer | `tools/p2b_annotator.html`, `tools/p2b_pilot_annotator.html`, `second_sight_lab/p2b.py` |
| The 80 P2-B study photographs | a COCO **test2017** selection (commit `570d47f`; images not committed; ids and checksums in the pilot `selection/` folder) |
| P2-TEST | 631 COCO val2017 images inside X4 DEV (digest `7791344f…`), sealed under `AccessLog` |
| X4 holdout | 3,564 of the 4,809 LVIS-minival (COCO val2017) images: SHA-256(`ss-perception-001-x4-split-v1:<id>`) mod 4 ≠ 0 |
| P2-A evidence | `research_evidence/ss-perception-002/p2a-v1/`, `docs/SS-PERCEPTION-002-P2A.md` |

**Consequence.** Every public image the research has used comes from COCO
val2017 or COCO test2017. The engine therefore refuses those datasets
**entirely**: COCO val2017, COCO test2017, LVIS v1 val and anything derived
from them. Doing this needs no protected id list. Specific SHA-256 deny
lists can be added on top.

### 0.2 Baseline test status in this container

Python 3.13.18, numpy 2.5.3, PyYAML 6.0.3 and Pillow 12.3.0 are present.
`lap==0.5.13` (pinned in `requirements.txt`) was installed so the lab
evaluator imports. torch, ultralytics, opencv and scipy are absent.

[measured] `python -m unittest discover -s tests -t .`: **224 tests, 34
errors, 1 skipped, 4 expected failures.** All 34 errors are
`ModuleNotFoundError`: ultralytics 20, cv2 10, scipy 4. These are
environment gaps, unchanged by this work. The devcontainer installs them.

---

## 1. Existing architecture and reusable components

### 1.1 Layers

| Layer | Location | What it does | Decision |
|---|---|---|---|
| Runtime V0.3 | `second_sight.py`, `second_sight_core/` | YOLO11n `model.track` with ByteTrack, bounded memory, motion labels, a priority speech worker. It never says move, stop, safe or collision | **Untouched.** A student model can reach the runtime only through a separate, approved runtime proposal (SS-005 stage 6) |
| Diagnostics | `second_sight_diag/`, `tools/record_session.py` | H.264 session recorder, traces, probes | A future data source (own recordings), only after owner approval |
| Lab: scoring | `second_sight_lab/schema.py`, `detection.py`, `assignment.py`, `tracking.py` | Validated records. COCO-style matching, 101-point AP, operating point, confusion, ECE. AP matches pycocotools 2.0.11 (SS-003A) | **Reused unchanged** for candidate evaluation |
| Lab: statistics | `second_sight_lab/stats.py` | Paired bootstrap over sessions, never frames | **Reused** for non-inferiority intervals |
| Lab: governance | `splits.py` (salted-hash split, `AccessLog`), `manifest.py` (write-once `RunDirectory`, SHA-256, Git `authoritative` flag), `registry/` (licence register), `errors.py` | Holdout protection and run immutability | **Reused**: sealed access, run directories, dataset register |
| Lab: resources | `resources_linux.py` | Memory, PSI and cgroup monitoring | **Reused** for resource-aware scheduling on Linux |

### 1.2 Patterns from the research line

These are re-implemented generically. The research modules are not imported.

| Pattern | Source | Use in the engine |
|---|---|---|
| Digest-pinned model loading (size + SHA-256 before load) | `x4.verify_file`, `p2a.MODELS` | Every teacher and student weight |
| In-process network block; Ultralytics offline / no-autoinstall environment | `x4.no_network`, `x4.GUARD_ENV`, `x4.patch_ultralytics` | All model loading and inference |
| Approvals as explicit, dated owner decisions | `x4.PREFLIGHT_APPROVED`, `require_approval` | An approval ledger that only a human CLI action can write |
| Pseudonymous participant IDs, no personal data, fail-closed import validation | P2-B schema (`docs/p2b/annotation-schema.md`) | Reviewer registry and review imports |
| Blinded review items (no model, score or rank) | `p2b-review-v1` | The **blind** review mode, required for evaluation ground truth |
| Review outcome vocabulary (missed_object, part, group, background_stuff, reflection_shadow, depicted, ambiguous, unresolvable) | `p2b-phase2-v1` | Review decision categories, kept compatible |
| Labels as evidence lists; VERIFIED needs an independently evaluated verifier; the default is GENERIC or UNKNOWN | `docs/SS-PERCEPTION-002.md` §3 | The label authority model and the no-self-verification rule |
| Splits by day and room, never by frame | `docs/SS-D1.md` §3.2 | Split units are sessions or sequences |

### 1.3 What the experiments have already established

These findings constrain the design.
- **Confidence separates correct from incorrect only moderately.** [measured]
  AUROC 0.757 for YOLO11n, true positive against confusion (X1). A CLIP
  verifier did worse, at 0.695 (X1 NOT PROMISING).
- **Confident errors look like correct claims.** [measured] On recording S1,
  20 of 23 announcements were visually incorrect. 19 of those 20 had the same
  ≥ 3 strong (> 0.55) support as correct ones (SS-004 E1). The verdicts were
  the assistant's own visual judgements.
- **COCO and LVIS cannot measure precision**, because unannotated is not
  empty. [measured] Only 42.8% of COCO false positives could be resolved
  (X2a). Recall of annotated objects can be measured.
- **Missed objects.** [measured] YOLO11n's recall on 27 indoor classes is
  35.1%, and 9.1% for small objects (X3 A0). YOLO11s and YOLO26s add +5.0
  and +6.0 points at matched precision (X3).
- **Discovery headroom.** [measured] Three class-agnostic proposers add 18–20
  points of recall on non-COCO objects over the baseline (P2-A, P2-DEV).
  Their latency and memory are under §5.

**Design consequences:**
1. Raw score and teacher agreement never confer authority by themselves.
2. Auto-acceptance is **off by default**. It is enabled only per class and
   environment, through a reliability certificate measured on
   human-verified data and approved by the owner.
3. Evaluation ground truth comes from **blind, exhaustive** human annotation.

---

## 2. Missing components

| Directive requirement | In the repository today | Gap closed by |
|---|---|---|
| Teacher ensemble with provenance-rich outputs | Experiment-specific inference code (X3, X4, P2-A). No common interface, no per-prediction provenance | `teachers/` |
| Cross-model consensus and disagreement | P2-A union and one-to-one matching, specific to that experiment | `analysis/consensus.py` |
| Confidence calibration | ECE reporting only (`detection.calibration`). No fitted calibrators, no per-class models, no drift tracking | `analysis/calibration.py` |
| Uncertainty, out-of-distribution signals, risk routing | none | `analysis/uncertainty.py`, `analysis/decision.py`, `analysis/reliability.py` |
| Human review queue and active learning | The P2-B tool is a frozen, single-study instrument. No persistent queue, no prioritisation | `review/` and an offline review page |
| Label store with authority, provenance and versioning | none | `store.py`, `dataset/` |
| Student training | **No training code exists anywhere** in the repository | `training/` |
| Continuous orchestrator | `x4.supervise` runs single supervised stages | `orchestrator/` |
| Model registry and promotion governance | Per-experiment approval constants | `governance/` |
| Monitoring dashboard | Markdown reports per run | `monitoring/` |
| Scene understanding hooks | Image-plane tracks and motion in the runtime core | Session, sequence and track fields; temporal-consistency signal |

---

## 3. Target architecture

```
approved sources ─► INGEST ─────────► protected guard · SHA-256 · perceptual hash · session id
                     │                 split role by salted session hash: train | calibration | validation | sealed
                     ▼
               TEACHER INFERENCE ───► pluggable teachers; digest-verified, offline, one model in memory at a time
                     │                 never run on calibration / validation / sealed items in assisted mode
                     ▼
               CONSENSUS ───────────► cross-teacher clusters (IoU), class votes, single-teacher and contradiction flags,
                     │                 same-family teachers counted as correlated
                     ▼
               UNCERTAINTY ─────────► calibrated confidence (fitted on human-verified calibration data only),
                     │                 class ambiguity, spatial spread, OOD/novelty, image quality, temporal instability
                     ▼
               DECISION ────────────► HIGH  → pseudo-label only with an approved, unexpired reliability certificate
                     │                 MEDIUM → review queue    LOW → quarantine    UNKNOWN → discovery pool
                     │                 every decision appended to the decision log
                     ▼
               REVIEW QUEUE ────────► priority (disagreement, uncertainty, rarity, misses, difficulty, prior failures)
                     │                 + diversity (near-duplicate suppression, per-session caps)
                     │                 offline review page; blind mode for evaluation data, assisted for training
                     ▼
               LABEL STORE ─────────► append-only; authority: blind-verified > verified > pseudo > proposal;
                     │                 corrections supersede, never overwrite
                     ▼
               DATASET SNAPSHOT ────► content-addressed version, lineage, integrity checks (no sealed or validation leak,
                     │                 no protected data, duplicate clusters in one role, class balance, pseudo share cap)
                     ▼
               STUDENT TRAINING ────► isolated write-once run, manifest, seed, pluggable backend (Ultralytics or reference)
                     ▼
               EVALUATION ──────────► validation (automatic) and sealed (owner approval, logged, once per decision);
                     │                 per-class, small-object, occlusion, environment, retained classes, calibration, latency
                     ▼
               GOVERNANCE ──────────► non-inferiority gates → REJECTED | AWAITING_APPROVAL; promotion and rollback
                     │                 only by a human CLI action; no deployment path at all
                     ▼
               MONITORING ──────────► offline dashboard: independent evaluation metrics kept apart from pipeline volume

ORCHESTRATOR (persistent, SQLite job table): triggers → bounded jobs → recorded outcomes;
pause, resume, cancel, crash recovery by lease expiry, bounded retries with backoff, circuit breaker.
```

### 3.1 Label authority (never increases without a human action)

| Level | Source | Training | Calibration | Validation / sealed ground truth |
|---|---|---|---|---|
| `human_blind` | Human annotation with no model hints, exhaustive per image | yes | yes | **yes (only source)** |
| `human_verified` | Human confirms, corrects or adjusts a shown proposal (assisted), or adds a missed object | yes | yes (precision-type) | no (anchoring bias) |
| `pseudo` | Qualified teacher consensus, certificate-backed | yes, weighted < 1, share capped | **never** | **never** |
| `synthetic` | Approved generator, tagged | yes, if approved | never | never |
| `proposal` | Raw teacher output | **never** | never | never |

**Rules enforced in code:**
1. A model never verifies its own predictions. The verifier must be a
   registered human.
2. A model in a student lineage may not produce pseudo-labels for that same
   lineage (no recursive ground truth).
3. A pseudo-label keeps its authority level forever. Only a new human record
   can supersede it.
4. Sealed and validation items never reach teachers in assisted mode, the
   review queue or calibration.

### 3.2 Split roles

The unit is a recording session or sequence, never a frame. Roles are
assigned with `second_sight_lab.splits.assign`, using a salted hash:
- **train**;
- **calibration**: dev data, used to fit calibrators and certificates;
- **validation**: dev data, used for automatic candidate gating, with an
  evaluation-count budget;
- **sealed**: opened only for an approved decision, once, through
  `AccessLog`.

---

## 4. Module and directory structure

```
second_sight_learning/          # new package; never imported by the runtime
  __init__.py                   # version, invariants
  __main__.py                   # CLI: python -m second_sight_learning ...
  config.py                     # engine config; thresholds marked experimental, hashed
  util.py                       # hashing, time, atomic writes
  store.py                      # SQLite state store (WAL), append-only triggers
  protected.py                  # protected-research guard (dataset, path and SHA-256 deny lists)
  provenance.py                 # authority levels, label sources, invariants
  data/        ingest.py · imagehash.py · quality.py
  teachers/    base.py · catalogue.py · ultralytics_teacher.py · replay.py · synthetic.py
  analysis/    consensus.py · calibration.py · uncertainty.py · reliability.py · decision.py
  review/      queue.py · selection.py · review.html
  dataset/     labels.py · snapshot.py · integrity.py · export.py
  training/    manifest.py · trainer.py · reference.py · ultralytics_trainer.py
  evaluation/  evaluator.py · gates.py
  governance/  approvals.py · registry.py
  orchestrator/ jobs.py · triggers.py · service.py
  monitoring/  metrics.py · dashboard.py
tests/test_learning_*.py        # unit, integration, governance, recovery
docs/SS-LEARNING-001.md         # this document
```

Runtime state lives outside Git, in `~/Second-Sight-data/learning/` (the
`x4.DATA_DIR` convention). The `SS_LEARNING_HOME` variable or `--home`
overrides it, and the tests use temporary directories.

---

## 5. Technology and model recommendations

### 5.1 Technology (no new dependencies)

| Need | Choice | Why |
|---|---|---|
| Persistent state, jobs, recovery | `sqlite3` (stdlib), WAL, transactions, append-only triggers | Crash-safe, single file, no server, no new package |
| Immutable artefacts | JSON in write-once directories with SHA-256 manifests (`manifest.RunDirectory`) | Existing convention; `verify_run` re-hashes |
| Numerics | numpy | Already pinned |
| Calibration | Isotonic (pool-adjacent-violators) and Platt (Newton), written in numpy | scipy and sklearn are not required |
| Detection metrics | `second_sight_lab.detection` | Validated against pycocotools (SS-003A) |
| Paired intervals | `second_sight_lab.stats.paired_bootstrap` over sessions | Existing, correct resampling unit |
| Perceptual hash | dHash on a downscaled grey image (Pillow if present; numpy arrays otherwise) | Near-duplicate detection without new packages |
| Review UI | One self-contained offline HTML file | Same constraint as the P2-B tool: no install, no upload |

### 5.2 Teachers

Every Ultralytics model below shares COCO or Objects365 training ancestry.
Their agreement is therefore **correlated** evidence and is never treated as
independent verification.

| ID | Model | Role | Repository evidence | CPU cost | Licence | Recommendation |
|---|---|---|---|---|---|---|
| T-11n | YOLO11n (`0ebbc80d…`) | closed-set teacher; student base | production; COCO recall 35.1% on indoor classes (X3) | ~32 ms/frame on M2 [measured, SS-005]; ~60 ms on Codespaces [measured, X3] | AGPL-3.0 | **Use** (already pinned) |
| T-11s / T-26s | YOLO11s, YOLO26s | stronger closed-set teacher | +5.0 / +6.0 recall points (X3) | ~2–5× YOLO11n [unverified] | AGPL-3.0 | **Use one**, after a digest pin and download approval |
| T-O365 | YOLO26s-objv1-seg (`de0f73b0…`) | 365-class teacher; discovery | P2-A pass; median 0.187 s, 1.36 GB peak [measured] | low | AGPL-3.0 | **Use** for discovery and broad vocabulary hints |
| T-PF | YOLOE-26S-seg-pf (`01605da3…`) | prompt-free objectness | P2-A pass; 0.339 s, 1.56 GB [measured]; naming NOT PROMISING (X4) | medium | AGPL-3.0 | **Use for discovery only**; labels ignored. The weights were replaced in place on 2026-09-17, so the digest pin is mandatory |
| T-FSAM | FastSAM-s (`c9f78716…`) | class-agnostic masks | P2-A pass; 0.325 s, 1.37 GB [measured]; many background segments | medium | AGPL-3.0 (original weights [unverified]) | **Optional** discovery teacher |
| T-GD | Grounding DINO-T | open-vocabulary pre-labeller | SS-005: "possible annotation pre-labeller, with human correction" | seconds per image [hypothesis] | Apache-2.0 | **Later**: a new dependency tree (transformers), offline only, needs approval |
| — | YOLO-World | open-vocabulary | licence conflict (GPL-3.0 vs Apache metadata, SS-005) | — | unclear | **Not recommended** |
| — | SAM / MobileSAM / SAM 2.1-t | masks | 23–24 s per image on CPU [published] | very high | Apache-2.0 [unverified] | Only for box-prompted refinement of a few review items |
| — | CLIP-family verifier | — | worse than the detector's own score (X1) | — | — | **Not a correctness teacher** |

**Student.** Fine-tuning YOLO11n keeps the runtime path and format.
D-FINE-N or DEIM-N (Apache-2.0, +3 AP reported) are later candidates if the
licence matters. A built-in **reference trainer** (numpy, deterministic)
exercises the whole pipeline in tests without torch.

---

## 6. Hardware and dependency requirements

| Item | Requirement |
|---|---|
| Engine core and tests | Python ≥ 3.12, numpy, PyYAML, `lap` (all pinned in the repository). Pillow optional |
| Real teachers and training | torch 2.15.0+cpu and ultralytics 8.4.192 (pinned, devcontainer). Weights supplied by the owner with pinned digests: ~95 MB for the P2-A set |
| Memory | 1.36–1.56 GB peak per teacher [measured, P2-A], so teachers run **sequentially**, one in memory at a time. Jobs start only with ≥ 20% free memory (the X4 rule) and a 3 GB process limit |
| Throughput | Three teachers ≈ 0.7–1.0 s per image on a P2-A-class CPU, or ~3,600–5,000 images an hour [extrapolated from P2-A medians] |
| Training | YOLO11n fine-tuning on CPU takes hours for a few thousand images [hypothesis]. MPS on the M2 is possible. **No cloud GPU without approval** |
| Storage | Images stay where they are (path + SHA-256). Nothing is copied into Git. SQLite and artefacts are small |

---

## 7. Implementation stages and estimates

| Stage | Objective | Main deliverables | Estimate |
|---|---|---|---|
| 1 | Audit | this document | done |
| 2 | Teacher abstraction | `teachers/`: interface, catalogue, Ultralytics adapter (guarded), replay and synthetic teachers | 0.5 day |
| 3 | Confidence engine | consensus, calibration, uncertainty, reliability certificates, risk router, decision log | 1 day |
| 4 | Review and active learning | queue, priority and diversity selection, offline review page, import validation | 1 day |
| 5 | Verified dataset | append-only label store, snapshots, lineage, integrity checks, protected guard | 1 day |
| 6 | Student training | manifests, pluggable trainers, isolated runs, checkpoints | 0.5 day |
| 7 | Orchestrator | persistent jobs, triggers, pause/resume/cancel/recovery, bounded retries | 1 day |
| 8 | Evaluation and governance | evaluator, non-inferiority gates, registry, approvals, rollback | 1 day |
| 9 | Monitoring | metrics and offline dashboard | 0.5 day |
| 10 | Integration and stress | full synthetic cycle, interruption and contamination tests | 0.5 day |

Every stage is tested on **synthetic fixtures only**. Synthetic results are
evidence that the pipeline behaves as specified. They are never evidence of
real-world model performance.

---

## 8. Risks and research-governance conflicts

| Risk or conflict | Mitigation |
|---|---|
| **All public images the research used are protected** (val2017 holds P2-TEST, P2-DEV and the X4 holdout; test2017 holds the P2-B photographs) | Dataset-level refusal of COCO val2017, test2017 and LVIS v1 val; path patterns for the research data folders; optional SHA-256 deny lists. **Real learning needs an owner-approved source** (own recordings, SS-D1 development clips, or a new licence-reviewed public set) |
| SS-D1 holdout recordings (future) | Must be registered as a sealed source **before** any engine run reads recordings |
| Correlated teachers (shared ancestry); confident errors indistinguishable from correct claims (S1) | No auto-acceptance without an approved certificate. Same-family agreement is down-weighted. The default route is human review |
| Anchoring bias in assisted review | Blind mode is mandatory for evaluation ground truth. Assisted labels are recorded as such and never used as evaluation ground truth |
| The assistant acting as the reviewer (SS-004 E1's verdicts were the assistant's own) | Imports require a registered human pseudonymous ID. Automated reviewer IDs are refused |
| Adaptive overfitting to validation | Validation evaluation budget and warning. Sealed access needs approval, is logged and happens once per decision |
| AGPL-3.0 (Ultralytics weights and derived students) | Recorded in the teacher catalogue. Commercial use needs a licence |
| Privacy of home recordings | Local only, no network during inference, offline review page, no uploads |
| CPU training feasibility | A reference trainer for pipeline validation; the real trainer is opt-in with resource limits |
| Divergence from the research line | New files only, so merging with `main` or `ss-perception-002` is conflict-free |

---

## 9. Plan with acceptance criteria

| Stage | Acceptance criteria (each with a test) |
|---|---|
| 2 | Every teacher output validates (image id, teacher id and version, label or `None`, box, optional mask, raw score, UTC time, config SHA-256, weight digest). A wrong digest refuses to load. Network access during inference raises. A new teacher is added with no pipeline change |
| 3 | Cross-teacher clustering is deterministic. Single-teacher and contradiction flags are correct on fixtures. Calibrators refuse non-human or non-calibration data. Isotonic is monotone, and ECE falls on miscalibrated synthetic scores. With no certificate nothing is HIGH. Every decision is logged with inputs and the threshold version |
| 4 | Selection prefers disagreement, rarity and difficulty; near-duplicates are suppressed; per-session caps hold. Every review action round-trips. Malformed or model-revealing imports are refused. Blind batches carry no model fields |
| 5 | Labels are append-only (UPDATE and DELETE raise). Human and pseudo stay distinguishable. A snapshot is content-addressed and reproducible. Leaks of sealed, validation or protected data fail integrity |
| 6 | The same manifest and seed give the same model hash. A failed run leaves no partial checkpoint registered |
| 7 | Pause, resume and cancel work. A crash mid-job recovers by lease expiry. Retries are bounded. The circuit breaker trips. No job corrupts a dataset or the registry |
| 8 | A candidate that is worse on a critical class is rejected even when its mean improves. Promotion needs a human approval record. Rollback restores the previous model. Sealed access is logged and allowed once per decision |
| 9 | The dashboard separates independent evaluation from pipeline volume and labels pseudo-label counts as non-evidence |
| 10 | A full synthetic cycle runs. A contaminated candidate is rejected. Interrupted cycles recover with consistent state |

**Needs owner action before any real run:**
1. approve a data source (and register any sealed set first);
2. supply teacher weights with pinned digests;
3. register pseudonymous human reviewers;
4. approve the first sealed evaluation decision.

**Never automated:** promotion to production, deployment to user-facing
assistive functionality, and changes to safety-critical thresholds.

---

## 10. Implementation status and evidence (Stages 2–10)

All stages are implemented on `claude/fervent-einstein-2r9vy7`. The commits
are listed in the git log, and every stage was committed separately with its
tests.

**Every result below is synthetic: engineering evidence that the pipeline
behaves as specified, never real-world model performance** (directive §13).
No real teacher was loaded, no real image was read, and nothing was
downloaded.

### 10.1 Test evidence

[measured] Engine tests: **88 pass** on Python 3.13 in this container,
including:

| File | What it covers |
|---|---|
| `test_learning_isolation` | Only added files; the runtime and lab never import the engine; the engine never imports research modules |
| `test_learning_foundation` | Append-only triggers; contamination triggers; the protected guard; provenance rules; config validation |
| `test_learning_teachers` | Ingest roles by session; near-duplicate role inheritance; approvals for sources; teacher provenance; refusal on validation and sealed items; students never act as teachers; malformed outputs; adapter guards (digest, network) |
| `test_learning_analysis` | Consensus; calibration (ECE falls on overconfident scores); Clopper–Pearson; routing; certificate lifecycle (no certificate means no pseudo-labels; approval needed; revocation on teacher change) |
| `test_learning_review` | Approvals; selection priority and diversity; every review action; fail-closed imports; agreement and adjudication; blind ground truth; snapshots (admission, cluster cap, sealed access, tampering, YOLO export) |
| `test_learning_governance` | Gates (a critical-class regression is rejected despite a better mean; thin evidence is rejected); reproducible training; no registration on failure; training on evaluation data refused; promotion and rollback need approval; sealed access once per decision; orchestrator lifecycle, recovery, bounded retries, circuit breaker; no approval path reachable from the orchestrator |
| `test_learning_e2e` | A full cycle through the real orchestrator; contaminated candidate rejected; dashboard separation; a teacher crash mid-run leaves no partial run; worker death recovered; CLI confirmation; protected ingest refused |

[measured] Full repository suite: 312 tests, **0 failures**. The 34 errors
are identical to the pre-existing baseline (§0.2), all `ModuleNotFoundError`
for ultralytics, cv2 or scipy.

[observed] The offline review page was driven in headless Chromium:
1. it loaded a batch;
2. it answered 5 tasks by keyboard;
3. it exported decisions whose `batch_sha256` matched the engine's;
4. the fail-closed import accepted the file and wrote 5 records.

### 10.2 Synthetic dry run

The run used `python -m second_sight_learning demo`, with 60 sessions and 6
cycles.

[measured] The orchestrator ran the whole cycle:
1. teacher inference, then calibration from blind labels, then analysis and
   certificate proposals;
2. an assisted review batch and a blind exhaustive batch, answered by the
   simulated reviewer through the real file path;
3. training, then gated evaluation, then simulated owner approval of the
   first model.

Later candidates (full and incremental) were **rejected by the gates**. They
were not better than the approved model on the validation snapshot.

The contaminated candidate was **rejected**. It was trained on labels from a
reviewer who was wrong 60% of the time. Validation recall was 0.28 against
0.33, and it failed precision, small-object recall, FP per image, ECE and F1.

### 10.3 Findings during implementation (design changes made, with reasons)

1. **Session-level certificates.** Frames of one session are near-duplicates,
   so counting frames as independent made the Clopper–Pearson bound
   optimistic. Certificates now bound precision over sessions; a session
   counts as correct only if all its cases are correct. At the default 0.98
   target, about 149 clean sessions per scope are needed. This is
   deliberately strict and remains an experimental parameter that needs a
   `change_thresholds` approval to change.
2. **Training images must be complete.** An image with pseudo-labels but no
   exhaustive human pass teaches the teachers' misses as background, which
   is confirmation bias. The default policy is therefore `exhaustive_only`.
   The orchestrator selects the most informative train images (disagreement,
   novelty, past corrections) for blind exhaustive annotation.
   `resolved_regions` is opt-in, capped, and checked by recall gates.
3. **Review queue stall.** A batch-size-only trigger could wait forever. It
   now also exports when the queue stops growing.
4. **Gates are conservative by design.** Non-inferiority must be *shown*:
   the lower bound of the paired session bootstrap must stay above −margin.
   With few validation sessions, the approved model is kept. This is
   expected behaviour. Real use needs enough blind validation sessions;
   `min_eval_units` defaults to 10.
5. **Reference student.** A per-class centroid could not represent
   lighting-dependent appearance, so it was replaced by weighted k-nearest
   neighbours. With clean labels its validation recall rises with data
   (0.07 → 0.25 from 7 to 50 images) and then plateaus. It is a test
   learner, never a runtime candidate.

### 10.4 Operating it

```
python -m second_sight_learning demo                    # synthetic dry run, temporary home
python -m second_sight_learning register SSR-XXXXXX --roles owner --by SSR-XXXXXX
python -m second_sight_learning approve new_data_source kitchen-2026-12 --approver SSR-XXXXXX --reason "..."
python -m second_sight_learning source kitchen-2026-12 --kind local_recording --title ... --licence private --privacy home --approval appr-...
python -m second_sight_learning ingest <session folder> --source kitchen-2026-12 --session S11 --room kitchen
python -m second_sight_learning orchestrator serve      # or: tick | pause | resume [--kind K] | cancel --job J
python -m second_sight_learning review tool             # path of the offline review page
python -m second_sight_learning review import decisions.json
python -m second_sight_learning model list | promote <model> | rollback
python -m second_sight_learning dashboard
```

Real teachers are listed in `<home>/teachers.json` as
`[{"id": "yolo11n-coco", "weights": "/path/yolo11n.pt"}]`. Weights must
match the catalogue's pinned size and SHA-256.

### 10.5 Known limitations

- **Real model paths are untested here.** The Ultralytics teacher adapter and
  trainer are tested against a fake module only, because torch and
  ultralytics are not installed in this container. They need one supervised
  run in the devcontainer with owner-supplied weights.
- **Scene understanding (§11).** Prepared but not built: session, sequence,
  frame and track fields, a temporal-instability signal that never rewards
  persistence, and region evidence lists. Tracking, relations and distance
  are future work and need their own protocol.
- **Approximate memory figure.** Memory in evaluation reports is a Python
  heap peak (tracemalloc), not process RSS. Latency is from this machine,
  not wearable hardware.
- **Exports with Ultralytics.** Ultralytics cannot weight individual objects.
  The approximations used are recorded in each export.
- **Adjudication resolution.** Adjudication tasks are created and block
  disputed images from datasets, but resolving them uses the normal review
  flow; there is no dedicated adjudicator view yet.
