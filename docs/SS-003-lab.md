# SS-003 Evaluation laboratory — Phase 0

The lab (`second_sight_lab/`) scores detector, tracker and V0.3 memory
behaviour. It is never imported by the Second Sight runtime and changes no
perception, tracking, memory or audio behaviour. Phase 0 uses only
hand-constructed fixtures, synthetic streams and (for one equivalence check)
local private recordings. Nothing is downloaded.

## Commands

```bash
cd ~/Second-Sight && source .venv/bin/activate && export YOLO_OFFLINE=1
python -m unittest discover                                    # all tests
python -m second_sight_lab run experiments/phase0_example.yaml # example experiment
python -m second_sight_lab verify lab_results/<run_id>         # re-hash a run
python -m second_sight_lab register                            # datasets needing review
python -m second_sight_lab cache-check --video recordings/S1/<file>.mp4 --frames 1800
```

Runs are written to `lab_results/<run_id>/` (Git-ignored): `metrics.json`,
`report.md`, scenario details and `manifest.json`. Every split read is
appended to `lab_results/access_log.jsonl`.

## Evidence categories (always reported separately)

| Section | Phase 0 source | What it shows |
|---|---|---|
| Detector quality | `toy_detection_v1` fixture | the scoring code is correct |
| Tracking quality | `toy_tracking_v1` fixture | the scoring code is correct |
| Temporal memory | SYN-MEM-v1 (synthetic) | V0.3 behaves as designed on known inputs |
| Real-world validity | none | **not established** |

## Components

| Module | Role |
|---|---|
| `schema.py` | Validated ground-truth/prediction/frame records; unannotated frames are distinct from empty frames |
| `assignment.py` | Optimal assignment via the installed `lap` solver; exhaustive oracle for tests |
| `detection.py` | COCO-style one-to-one matching, 101-point AP, operating point (strict `>`), confusion, calibration (ECE) |
| `tracking.py` | CLEAR-MOT and IDF1 following TrackEval conventions |
| `memory_bench.py` | SYN-MEM-v1 scenarios driving the unchanged V0.3 core |
| `detcache.py` | Cache rule, lossless cache files, ByteTrack replay, live-vs-cached equivalence test |
| `stats.py` | Paired bootstrap over independent sequences/sessions |
| `manifest.py` | Write-once run directories, SHA-256 of every output, Git/model/dataset hashes |
| `splits.py` | Hash-based dev/holdout splits, holdout guards, access log |
| `registry/datasets.yaml` | Licence and provenance register with restriction flags |

## Validation status

See `docs/SS-003A-validation.md` for the full validation record. In summary:
- **AP and mAP** match pycocotools 2.0.11, and **CLEAR and identity metrics** match TrackEval 1.3.0.
- **Provisional:** operating point, confusion, calibration, Frag_strict, SYN-MEM scores and the bootstrap.
- **Reference packages** (lab only) are pinned in `requirements-lab.txt`.
- **Cached detections** count as live-equivalent only for setups covered by a verified cache-check run (`cache_scope.py`).

## Rules enforced in code

- Scoring errors and fixture disagreements abort the run before a manifest is
  written; such a run directory never verifies.
- A run from an uncommitted working tree is marked `authoritative: false`.
- Holdout data can only be read with purpose `holdout_final`, a decision id
  and a reason, once per decision per dataset; tuning on holdout is refused.
- Datasets must be in the register and not `not_downloaded` to be used.
- Missed-LOST ground truth is a fixed benchmark rule (0.5 s), never derived
  from the configuration being evaluated.
- SYN-MEM benchmark scenarios refuse holdout seeds unless given a logged
  `holdout_final` access entry.
- Cached detections require a covering, verified cache-equivalence run.
