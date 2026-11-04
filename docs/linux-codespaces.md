# Linux and GitHub Codespaces

Second Sight is developed on a MacBook (M2, 8 GB). The repository now also
builds a Linux development environment for GitHub Codespaces, so lab work and
automated tests can use cloud RAM. This document records what differs on Linux
and why.

## What runs where

| Area | macOS (MacBook) | Linux (Codespaces) |
|---|---|---|
| Live camera (OpenCV AVFoundation) | Yes | No. `open_camera` cannot open a backend, prints "Cannot access camera" and returns `None` |
| Speech and audio cues (`say`, `afplay`) | Yes | No. Both commands are absent, so `AudioAnnouncer` disables itself |
| Recording (`tools/record_session.py`) | H.264 (`avc1`) | No camera. If it were used with one, `mp4v` (see below) |
| Replay, lab (`python -m second_sight_lab`), tests | Yes | Yes, CPU only |
| Model weights, recordings, lab caches | Local only (Git-ignored) | Not present; never uploaded |

`tests/test_platform_guards.py` pins the camera and audio behaviour. Its
real-device checks run only on Linux, because on a Mac they would open the
camera.

The runtime (`second_sight.py`) was not changed for Linux.

## Dev container

`.devcontainer/` uses `mcr.microsoft.com/devcontainers/python:1-3.13-bookworm`,
pinned by digest. A small Dockerfile removes the image's unused Yarn apt source.
That source's signing key is missing (`NO_PUBKEY 62D54FD4003F6525`), which
makes `apt-get update` fail with exit code 100. The Dockerfile removes it
before the SSH feature (`ghcr.io/devcontainers/features/sshd:1`, for
`gh codespace ssh`) installs. Signature checking stays fully enabled. The
post-create script installs `libgl1` and `libglib2.0-0`, which the
opencv-python wheel needs. It then installs `requirements.txt` with the CPU-only
torch build (`2.15.0+cpu`, from download.pytorch.org/whl/cpu) and
`requirements-lab.txt` with `--require-hashes`, and finally runs the whole test
suite. Every failure stops the setup. The setup does not download model weights
or datasets, does not install Ollama, and does not start inference.

## Lab dependency hashes

`requirements-lab.txt` keeps its original macOS hashes. The Linux x86_64 hashes
sit next to them, and every version is unchanged.

| Package | Wheel added | SHA-256 | Source |
|---|---|---|---|
| pycocotools 2.0.11 | `cp312-abi3-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64` | `a82d1c9e…231dd` | PyPI, uploaded 2025-12-15 |
| scipy 1.18.1 | `cp313-cp313-manylinux_2_27_x86_64.manylinux_2_28_x86_64` | `fdaf5ea8…625c9` | PyPI, uploaded 2026-08-21 |
| trackeval 1.3.0, tabulate 0.10.0 | none; the existing pure-Python `py3-none-any` wheel serves every platform | unchanged | PyPI |

Each hash was checked two ways on 2026-11-03:

1. It was read from PyPI's JSON API (`pypi.org/pypi/<pkg>/<ver>/json`).
2. It was compared with the SHA-256 of the wheel that `pip download
   --platform manylinux_2_28_x86_64 --python-version 3.13` fetched.

The two values matched. No aarch64 Linux hashes were added, so a Linux ARM
machine is refused rather than given an unverified wheel.

`requirements.txt` (the runtime: torch, ultralytics, opencv-python, numpy, lap)
is pinned by version but not by hash, the same as on macOS.

## Video codec fallback

The opencv-python wheels for Linux bundle an FFmpeg that has no H.264 encoder,
so `avc1` cannot be written there. `second_sight_diag/recorder.py` now works as
follows:

- **Probe before recording.** Before the first recorded frame, the recorder
  writes a 10-frame test clip with the requested codec in a temporary
  directory, at the calibrated frame size and rate. With a `reader_factory` it
  decodes the clip back and checks the frame count, frame size, and frame order
  and content (mean brightness within ±12).
- **Same-container fallback only.** If the probe fails, it tries the
  fallbacks allowed in `CODEC_FALLBACKS` (`avc1 → mp4v`, both `.mp4`). A fallback
  that would change the container is rejected.
- **Final once recording starts.** If the real writer then fails to open,
  recording stops with an error. No other codec is tried.
- **Metadata.** `meta.json` records:
  - `codec` (the codec actually used), `codec_requested`, `codec_fallback_used`
    and `codec_fallbacks_allowed`;
  - every probe attempt (`codec_probe`) and `recording_platform`;
  - `post_recording_decode`, which decodes the finished video and compares its
    frame count with `frames_written`;
  - `codec_equivalence_note`.
- **CLI.** `tools/record_session.py` allows the fallback by default and prints a
  warning when it is used. `--strict-codec` refuses the fallback.

The timestamps CSV and its frame order are unaffected by the codec.

**Codec equivalence.** An `mp4v` recording is not a substitute for an `avc1`
one in an experiment. Compression artefacts differ, so detection equivalence
must be measured before results from the two codecs are pooled or compared. The
existing evidence recordings are all `avc1` or `mjpg` from the Mac.

**macOS.** H.264 is still requested and used. The only additions are the
probe, which takes a few milliseconds, and a decode pass over the finished
file.

## Before running experiments on Linux

- **SS-005 E3 resource safety on Linux.** Cgroup-aware memory, swap, OOM and
  PSI monitoring is implemented (see `docs/SS-CLOUD-002.md`). The Linux rule is
  a proposed amendment: E3 refuses to run on Linux until it is approved, and
  until monitoring is established. The dev container installs `lsof` and
  `procps` for the E3 guards.
- **Private data.** Recordings, `lab_cache/` and `lab_results/` exist only on
  the Mac. Running lab work in the cloud needs a separate decision about how,
  or whether, private data is transferred.
- **Model weights.** `yolo11n.pt` is not in the repository. Ultralytics would
  download it on first use.

## Recommended Codespaces machine

GitHub's machine sizes are 2-core/8 GB, 4-core/16 GB, 8-core/32 GB,
16-core/64 GB and 32-core/128 GB. Codespaces bills compute per hour per core
(about $0.18 per hour for 2 cores, scaling linearly) and storage per GB-month.
Personal accounts include a free monthly allowance of core-hours and storage.
Check the current rates and allowance on GitHub's billing page before use.

- **Everyday development, tests and replay: 4-core / 16 GB.** This is twice
  the Mac's RAM with no swap pressure. It is the `hostRequirements` minimum in
  `devcontainer.json`, and costs about $0.36/hour.
- **Local VLM verifier experiments (SS-005 E3, Ollama/Moondream): 8-core /
  32 GB, only for the duration of a run.** On the Mac, Ollama used 1.3–1.5 GB
  of resident memory while the 8 GB machine was already 4 GB into swap. 32 GB
  gives a clean margin for the model, the lab process and detection caches,
  and the extra cores reduce CPU inference latency. It costs about
  $0.72/hour. Stop the Codespace when the run ends.
- **Not needed:** 16-core and larger machines. They add little to these
  workloads and cost proportionally more.

To keep costs controlled:

- Set the Codespaces spending limit (Settings → Billing) to $0, or to an
  explicit cap.
- Set the default idle timeout to 30 minutes or less.
- Set a short retention period, so stopped Codespaces do not accrue storage
  costs.
