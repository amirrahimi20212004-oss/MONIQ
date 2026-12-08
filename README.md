# MONIQ

MONIQ is the active project in this repository. Its working definition (not yet accepted by the owner): "an environmental-intelligence system for deaf and hard-of-hearing people. It perceives speech, speakers, sounds and visual surroundings. It works out what matters to the user at that moment. It communicates only that, through accessible visual, haptic and (where appropriate) hearing-device channels, honestly signalling its uncertainty and its limits." (`MONIQ/research/scratchpad/roadmap-archive/MONIQ-STRATEGIC-REASSESSMENT-2.0.md` §1). It is assistive, not a certified safety device.

**Second Sight** is MONIQ's predecessor: a cautious macOS object-awareness prototype. Its code, studies and history are kept here unchanged. See [Second Sight (predecessor)](#second-sight-predecessor) below.

## Where MONIQ stands

| | |
|---|---|
| Plan of record | **MONIQ V1 90-day build**, 9 Dec 2026 → 8 Mar 2027, set by the owner directive of 2026-12-08 (`MONIQ/governance/MONIQ-V1-MASTER-DIRECTIVE-2026-12-08.md`). It supersedes the validation-first sequencing of Strategic Reassessment 2.0 §10; the conflicts and open owner decisions are listed in `MONIQ/docs/MASTER_PROJECT_PLAN.md` §3 and §7 |
| Current position | See `MONIQ/docs/MILESTONE_REGISTER.md` (single source of status) |
| Restrictions still in force | No participant recruitment, interviews, participant testing, deployment or external research until the owner decides D-02 (`MASTER_PROJECT_PLAN.md` §7) |
| Product rule | Not a medical device, not clinically validated, not a safety device |

Project documents: `MONIQ/docs/`. Earlier governance and evidence: `MONIQ/governance/MONIQ-REPOSITORY-TAKEOVER-RECORD.md`.

## Repository layout

| Path | Contents | Owner project |
|---|---|---|
| `MONIQ/docs/` | **V1 project documents**: plan, requirements, milestone register, logs, reports | MONIQ |
| `MONIQ/governance/` | Owner directive, owner decisions and the repository takeover record | MONIQ |
| `MONIQ/migration/` | Component map (Second Sight → MONIQ), readiness checklist, migration log | MONIQ |
| `MONIQ/research/phase-0/` | Phase 0 research documents | MONIQ |
| `MONIQ/research/scratchpad/` | Working documents (not approved), including `roadmap-archive/` | MONIQ |
| `second_sight.py`, `second_sight_v03.py` | Predecessor live runtime | Second Sight |
| `second_sight_core/` | Track records, memory, events, motion, speech | Second Sight (MONIQ Core candidate) |
| `second_sight_diag/` | Recorder, trace, probe | Second Sight |
| `second_sight_lab/` | Evaluation lab: manifests, sealed splits, statistics, experiments | Second Sight (MONIQ Eval candidate) |
| `tests/`, `test_second_sight_v03.py` | Test suite | Second Sight |
| `tools/`, `benchmarks/`, `experiments/` | Lab tools and configuration | Second Sight |
| `docs/` | Second Sight study records; `docs/second-sight/` holds the V0.3 user guide | Second Sight |

MONIQ code will live in `moniq_*` packages (`moniq_core`, `moniq_conversation`, `moniq_vision`, `moniq_hearing`, `moniq_eval`; 2.0 §3.1) when V1 code first needs them (Stage 2 onwards; `MONIQ/docs/SOFTWARE_SPECIFICATION.md` §1). None exists yet, on purpose: no empty packages. The only MONIQ code so far is the Stage 0 tool `tools/moniq_env_check.py`. Second Sight components that MONIQ adopts will move into those packages, with their history, at that point. `MONIQ/migration/SECOND-SIGHT-COMPONENT-MAP.md` lists which components are candidates.

## Development environment

The pinned environment is shared by all code in this repository.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install --require-hashes --no-deps -r requirements-lab.txt
python -m unittest discover
```

These are the steps `.devcontainer/post-create.sh` runs. Run them in a Git clone, not an exported copy: two lab tests record the current commit and fail without a `.git` directory. `requirements-lab.txt` is hash-pinned, so it must be installed on its own. On Linux without a GPU, add `--extra-index-url https://download.pytorch.org/whl/cpu` to the first install, as the dev container does, to get the smaller CPU-only PyTorch build.

A Linux CPU-only dev container is in `.devcontainer/` (see `docs/linux-codespaces.md`). Four tests skip without local model weights, COCO data or cache runs, which the repository does not contain.

## Second Sight (predecessor)

Second Sight V0.3 is a macOS object-awareness prototype (camera, YOLO11n, ByteTrack, spoken cues). **It is not a navigation or safety device.** Its user guide, unchanged, is `docs/second-sight/README-SECOND-SIGHT-V0.3.md`. Run it from the repository root:

```bash
python second_sight.py
```

Research lines that are not on this branch stay on their own branches, unmerged:

| Branch | Contents |
|---|---|
| `ss-perception-002` (= `claude/serene-babbage-fzcllc`) | Pre-registered perception studies SS-PERCEPTION-001/002 |
| `claude/fervent-einstein-2r9vy7` | SS-LEARNING-001 active-learning engine |
| `ivp-spatial-002-docs` | SS-SPATIAL-001/002 spatial world model and its verification |
