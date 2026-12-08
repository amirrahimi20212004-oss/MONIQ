# MONIQ V1 — Software specification

| Item | Value |
|---|---|
| Version | 0.1 (2026-12-08) |
| Status | Repository conventions only. Software architecture and technology selection are Stage 1 deliverables (M1) |

## 1. Repository conventions (in force)

| Rule | Detail |
|---|---|
| Packages | MONIQ code lives in `moniq_*` packages at the repository root (2.0 §3.1). A package is created when the first code that needs it is written, not before |
| Stable vs experimental | Stable code in `moniq_*` packages with tests. Experiments in `experiments/moniq/<YYYY-MM-DD>-<name>/` with a README stating question, method, result. Experimental code is never imported by stable code |
| Second Sight code | Unchanged (`second_sight_*`). MONIQ code must not import `second_sight.py` / `second_sight_v03.py`. Lab infrastructure may be moved into `moniq_eval` with history when needed |
| Tests | `python -m unittest discover` must pass. New code needs tests |
| Dependencies | Every new dependency recorded in §3 with licence and reason. Pinned in `requirements*.txt` |
| Data | Audio, recordings and model weights never committed (`.gitignore`) |
| Tools | Developer CLI scripts in `tools/` (stdlib where possible) |

## 2. Existing MONIQ software

| File | Purpose | Requirement |
|---|---|---|
| `tools/moniq_env_check.py` | Stage 0: report the development machine's chip, memory, OS, Python and audio inputs without serials or personal paths | Stage 0 A0.2 |
| `tools/moniq_trace_check.py` | Every requirement in `SYSTEM_REQUIREMENTS.md` is traced in `TECHNICAL_ARCHITECTURE.md` §10, and no undefined ID is cited. Run after any requirement or architecture change | Doc consistency (directive §9) |
| `tools/moniq_mic_check.py` | Stage 0: record a clip, report peak/RMS dBFS, detect digital silence (macOS permission failure) and clipping, play back. Saves nothing unless `--save` | Stage 0 A0.2 |

## 3. Dependency and model register

| Name | Version | Licence | Used for | Added | Reason |
|---|---|---|---|---|---|
| numpy | as installed (record in S0-06) | BSD-3-Clause | Audio arrays | 2026-12-08 | Already a repository dependency |
| sounddevice | as installed (record in S0-06) | MIT (bundles PortAudio, MIT) | Microphone capture and playback | 2026-12-08 | Smallest maintained PortAudio binding; no compiler needed on macOS |

**MacBook environment rule (8 GB RAM, low disk):** the MONIQ `.venv` gets only MONIQ dependencies. Do **not** install the Second Sight `requirements.txt` (PyTorch, Ultralytics, OpenCV: several GB) on the MacBook unless a MONIQ task needs it.

## 4. To be produced in Stage 1

Technology selection with justification for: streaming ASR, diarisation, sound classification, keyword spotting, summarisation (if kept), notification engine, host ↔ MCU protocol, MCU firmware toolchain, and the display client. Candidates to evaluate are listed only once Stage 1 begins, with licence and on-device feasibility on the confirmed MacBook (CP-1).
