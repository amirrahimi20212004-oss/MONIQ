#!/usr/bin/env bash
# Reproducible Linux setup for GitHub Codespaces: CPU-only and headless.
#
# - The live camera (OpenCV AVFoundation) and spoken/audio cues (`say`,
#   `afplay`) are macOS-only and stay on the Mac. Linux has neither, and the
#   runtime already disables them; tests/test_platform_guards.py pins that.
# - Nothing here downloads model weights, private recordings or datasets, and
#   nothing starts inference.
# - Any failure stops the setup: no unverified packages, no skipped hash checks.
set -euo pipefail
cd "$(dirname "$0")/.."

# The base image ships a yarn apt source whose signing key has expired; Second
# Sight does not use yarn, and the stale source makes `apt-get update` fail.
sudo rm -f /etc/apt/sources.list.d/yarn.list
sudo apt-get update -qq
# libgl1/libglib2.0-0: shared libraries that the opencv-python wheel loads.
# lsof/procps: the SS-005 E3 privacy and memory guards inspect processes with
# them; without them the lab refuses to start E3 (resources_linux.readiness).
sudo apt-get install -y -qq --no-install-recommends libgl1 libglib2.0-0 lsof procps

python -m venv .venv
.venv/bin/python -m pip install -q --upgrade pip
# torch/torchvision come from the CPU wheel index (2.15.0+cpu) rather than the
# multi-GB CUDA build; the versions are the ones pinned in requirements.txt.
.venv/bin/python -m pip install -q \
  --extra-index-url https://download.pytorch.org/whl/cpu \
  -r requirements.txt
# SS-003A reference packages: strict hash verification, Linux x86_64 hashes
# recorded next to the macOS ones (see docs/linux-codespaces.md).
.venv/bin/python -m pip install -q --require-hashes --no-deps -r requirements-lab.txt

.venv/bin/python - <<'PY'
import platform, cv2, numpy, torch
print(f"Second Sight dev environment: {platform.system()} {platform.machine()}, "
      f"Python {platform.python_version()}, torch {torch.__version__}, "
      f"OpenCV {cv2.__version__}, NumPy {numpy.__version__}")
PY
.venv/bin/python -m unittest discover
