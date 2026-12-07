# Second Sight → MONIQ component map

| Item | Value |
|---|---|
| Date | 2026-12-07 |
| Status | Migration audit result. Classifications are engineering judgements from the source; none is a research approval |
| Base audited | `main` @ `6e68f36` (95 files, 44 commits) and every remote branch |
| MONIQ modules | From Strategic Reassessment 2.0 §3.2: Core, Conversation, Vision, Hearing, Eval |

Classes: **RETAIN** keep as is · **ADAPT** keep, change when the owning MONIQ phase starts · **REFACTOR** restructure without behaviour change · **REPLACE** supersede with a new artefact · **REBUILD** rewrite · **RETIRE** remove from the working tree, preserved in history · **INVESTIGATE** needs review before any decision.

## 1. On `main` (and therefore on `moniq/migration`)

| Component | Paths / main classes | What it is (from source) | Status / evidence | MONIQ requirement served | Dependencies, risks | Class | Exact action |
|---|---|---|---|---|---|---|---|
| Live runtime | `second_sight.py` (856 lines), `second_sight_v03.py` (678): `VideoSource`, `Pipeline`, `parse_args`, `run`, `open_camera`, `load_model` | macOS camera object-awareness prototype: YOLO11n + ByteTrack, spoken cues via `say`/`afplay` | Tested by `test_second_sight_v03.py`, `tests/test_speech_and_app.py`, `test_diagnostics.py`, `test_recorder_*`; imported by `second_sight_lab/ss004.py`, `ss005_e3.py` | Later Phase V (Vision) reference only | Ultralytics (AGPL, 2.0 §3.1); image plane only; macOS audio | **RETAIN** | Keep unchanged as the predecessor runtime. MONIQ code must not import it. Revisit at the Phase V gate |
| Core track model | `second_sight_core/records.py` (`TrackRecord`, `Observation`, `TrackState`), `memory.py` (`TrackMemory`), `events.py` (`EventDetector`), `motion.py`, `config.py`, `event_log.py`, `speech.py` | Separates observed state, last-observed, confidence and freshness; explicit identity policy; sparse change events; JSONL event log | Covered by the `tests/` suite (367 passed on `main`, §4) | MONIQ Core: observation record (`source, t, confidence, status, valid_until, provenance`), time-bounded contextual memory, attention/suppression (2.0 §3.2) | Vision-shaped (bbox, track IDs); MONIQ Core is audio-first | **ADAPT** | No change now. When Phase 3 builds the minimal Core slice, port the observation/freshness/identity concepts into `moniq_core` with a design note crediting these files (2.0 §3.1) |
| Diagnostics | `second_sight_diag/recorder.py`, `trace.py`, `probe.py`, `scenes.py` | Recording with per-frame capture timestamps and sidecars; inference trace writer; scene catalogue | `tests/test_diagnostics.py`, `test_recorder_fps.py`, `test_recorder_timing.py` | MONIQ Core session clock and timestamps; MONIQ Eval recordings | Video only | **RETAIN** | Keep. Reuse the sidecar-timestamp pattern when Eval needs audio recordings (Phase 2+) |
| Lab: generic evaluation infrastructure | `second_sight_lab/manifest.py` (`RunDirectory`, `verify_run`), `stats.py` (`paired_bootstrap`), `splits.py` (+ `splits/syn_mem_v1.json`, `AccessLog`), `registry/datasets.yaml`, `cache_scope.py`, `errors.py`, `report.py`, `runner.py`, `schema.py` | Write-once, hash-verified run directories; dirty-tree runs non-authoritative; resampling by whole session; sealed splits with access logging | `tests/test_lab_infra.py`, `test_lab_scientific.py`, `test_lab_cache.py` | **MONIQ Eval**: "datasets, manifests, sealed holdouts, metrics, statistics" (2.0 §3.2); principle P5 "Measured before claimed" | Detection-oriented schema in places | **ADAPT** | Keep in place. When Eval starts (2.0: from Phase 2), extract these modules into `moniq_eval` by move-with-history, not rewrite |
| Lab: detection experiments | `second_sight_lab/coco.py`, `detection.py`, `tracking.py`, `detcache.py`, `assignment.py`, `memory_bench.py`, `phase1.py`, `reference.py`, `fixtures.py`, `ss004.py`, `ss004_e2.py`, `ss005_e3.py`, `resources_linux.py` | SS-003 to SS-005 detector and memory experiments | Tests pass; 4 tests skip without local model weights, COCO data or Phase 0 cache runs | None directly; evidence record behind 2.0's "Second Sight lesson" (P5) | Needs COCO and weights for full runs | **RETAIN** | Keep as the predecessor's experiment record. No change |
| Tests | `tests/` (24 files), `test_second_sight_v03.py` | Unit, integration and lab tests | Baselines in `MIGRATION-LOG.md` | Regression safety for retained code | — | **RETAIN** (one **ADAPT**) | Fix `tests/test_lab_infra.py:31` so the check holds whatever user runs it (checklist C3) |
| Tools | `tools/coco_inspect.py`, `coco_miss_scores.py`, `detect_trace.py`, `record_session.py`, `ss004_strong_support.py` | CLI wrappers for the lab and recorder | Used by docs | Eval tooling | — | **RETAIN** | None |
| Docs | `docs/SS-*.md`, `docs/V0.3-acceptance.md`, `docs/linux-codespaces.md` | Second Sight study records | Cited by MONIQ Phase 0 docs | Provenance | — | **RETAIN** | None |
| README | `README.md` | Second Sight V0.3 user guide | — | Repository identity | Named the wrong project | **REPLACE** | Move to `docs/second-sight/README-SECOND-SIGHT-V0.3.md` (git rename, history kept); new MONIQ `README.md` |
| Dev container | `.devcontainer/devcontainer.json` | Linux CPU-only Codespaces image | Name says "Second Sight" | Development environment | — | **ADAPT** | Rename the display name only; image, pins and script unchanged |
| Dependencies | `requirements.txt`, `requirements-lab.txt` | Pinned runtime and hash-verified lab dependencies | Reproduced on Python 3.13.18 | Reproducibility | Ultralytics AGPL | **RETAIN** | None |
| Benchmarks, experiments | `benchmarks/bench_core.py`, `experiments/phase0_example.yaml` | Core benchmark; lab config example | — | — | — | **RETAIN** | None |
| Legacy backups | `second_sight_v01_backup.py` (61), `second_sight_v02_backup.py` (105), `second_sight_v03_preupgrade_backup.py` (105) | Hand-made copies of earlier runtime versions | **No reference** from any code, test, doc or script (`grep` over `*.py *.md *.sh *.json`) | None | Confusing top-level clutter | **RETIRE** | `git rm`; preserved in history at `6e68f36` (and every older commit). Restore with `git show 6e68f36:<file>` |
| MONIQ research | `MONIQ/research/**` | Phase 0 research and governance | Published 2026-12-06/07 | MONIQ Phase 0 | All gates closed | **RETAIN** | None; roadmap archive added (checklist B4) |

## 2. On other branches (left unmerged; preserved as branches)

| Line | Tip | Content | Evidence | MONIQ requirement | Risks | Class | Exact action |
|---|---|---|---|---|---|---|---|
| Perception research: `ss-perception-001-x1` ⊂ `-x2a` ⊂ `-x4` ⊂ `ss-perception-002` = `claude/serene-babbage-fzcllc` | `b646665` | 34 commits, 107 files: pre-registered detector studies X1–X4, P2-A, P2-B protocol, annotation tools, `research_evidence/` | 611 passed / 1 root-only failure (§4). X4 "NOT PROMISING at DEV"; P2-A "all three candidates pass A1–A4"; P2-B pilot set up with a registered observer | Eval method (pre-registration, sealing); later Phase V | Contains sealed-run evidence archives (`research_evidence/`, hashed `.tar.xz`) and P2-B pilot selection, lock and observer-registry files, which are blinding-sensitive; no holdout image data (no images are committed). The single-observer pilot (human annotation) is in progress | **RETAIN** (on its branch) | Do not merge. P2-B pilot stays paused under the participant-facing restriction. Revisit at Phase V |
| Learning engine: `claude/fervent-einstein-2r9vy7` | `b1a107e` | `second_sight_learning/` (59 files, 7,489 lines): human-in-the-loop active learning, teacher ensemble, calibration, review queue, governance | 455 passed / 1 root-only failure. Isolation guard test pins "no existing file edited" | No MONIQ phase needs it before Phase V/4 | Large, AI-authored, no independent review; vision-only | **INVESTIGATE** | Keep on its branch. Needs an independent review before any MONIQ use |
| Spatial world model: `ss-spatial-001` ⊂ `ss-spatial-002` ⊂ `ivp-spatial-002-docs` | `ea6c131` | `second_sight_world/` (angular positions, calibration, relations, time-valid snapshots) | 482 passed / 2 failures: the root-only one and `test_world_isolation` flagging the added verification doc. Its own verification says "It does not constitute independent verification" | 2.0 §3.3 spatial relationships, Core fusion | Self-verified only | **INVESTIGATE** | Keep on its branches. Independent review required by its own documents before acceptance |
| MONIQ research: `moniq/research-document-handover` ⊂ `moniq/phase-0.9-adversarial-audit` | `2131a92` | MONIQ Phase 0 documents | Base of `moniq/migration` | MONIQ Phase 0 | — | **RETAIN** | Contained in `moniq/migration` |

**Nothing is classed REFACTOR or REBUILD.** No roadmap phase that would justify restructuring is active. MONIQ Conversation and Hearing have **no** Second Sight counterpart: they are new builds in Phase 3 and Phase H, not migration work.

## 3. Naming

The `second_sight_*` package names are **kept**. Renaming them would touch every import, test and study document, break the citations in the SS-* records, and serve no active MONIQ requirement. New MONIQ code will use `moniq_*` names (2.0 §3.1) when a phase authorises it. Second Sight code that MONIQ adopts moves into those packages at that time, with history.

## 4. Baseline test results (Python 3.13.18, pinned requirements, run as root)

| Tree | Passed | Failed | Skipped | Xfailed |
|---|---|---|---|---|
| `main` 6e68f36 | 367 | 1 | 4 | 4 |
| learning b1a107e | 455 | 1 | 4 | 4 |
| spatial ea6c131 | 482 | 2 | 4 | 4 |
| perception b646665 | 611 | 1 | 4 | 4 |

The common failure is `tests/test_lab_infra.py::ManifestTests::test_write_once_read_only_and_verified`: `os.access(W_OK)` is always true for root, although the file mode is `0o444`. Without the pinned environment, collection fails with 12 import errors (no `cv2` and others). The 4 skips need local model weights, COCO data or cache runs that are not in the repository.
