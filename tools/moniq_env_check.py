"""MONIQ Stage 0: report the development machine's capabilities as Markdown.

Run from the repository root on the MacBook:

    python3 tools/moniq_env_check.py

Standard library only, so it runs before any virtual environment exists.
It reads system information and changes nothing.

Privacy: the report is meant to be committed to the repository, so it never
includes serial numbers, hardware UUIDs or provisioning IDs (an allow-list of
hardware fields is used), replaces the home directory in paths with "~", and
replaces the possessive in device names ("Alex's AirPods" -> "<owner>'s AirPods").
"""

from __future__ import annotations

import datetime as _dt
import importlib.metadata
import json
import os
import platform
import re
import shutil
import subprocess
import sys
from typing import Any, Callable, Dict, List, Optional, Sequence

# Only these SPHardwareDataType fields may appear in the report.
HARDWARE_FIELDS: Sequence[str] = (
    "machine_name",
    "machine_model",
    "chip_type",
    "cpu_type",
    "current_processor_speed",
    "number_processors",
    "physical_memory",
)

TOOLS: Sequence[str] = ("git", "brew", "ffmpeg", "cmake", "code", "pycharm")
PACKAGES: Sequence[str] = ("numpy", "sounddevice", "torch", "onnxruntime")

MIN_PYTHON = (3, 11)

Runner = Callable[[Sequence[str]], Optional[str]]

_POSSESSIVE = re.compile(r"^.+?['’]s\s+")


def run_command(cmd: Sequence[str]) -> Optional[str]:
    """Return stdout of a command, or None if it is missing or fails."""
    try:
        done = subprocess.run(
            list(cmd), capture_output=True, text=True, timeout=30, check=False
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if done.returncode != 0:
        return None
    return done.stdout.strip()


def redact_home(text: str, home: Optional[str] = None) -> str:
    home = home if home is not None else os.path.expanduser("~")
    if home and home not in ("/", "~"):
        return text.replace(home, "~")
    return text


def redact_device_name(name: str) -> str:
    return _POSSESSIVE.sub("<owner>'s ", name)


def parse_hardware(json_text: Optional[str]) -> Dict[str, str]:
    """Extract allow-listed fields from `system_profiler SPHardwareDataType -json`."""
    if not json_text:
        return {}
    try:
        items = json.loads(json_text).get("SPHardwareDataType", [])
    except (ValueError, AttributeError):
        return {}
    if not items or not isinstance(items[0], dict):
        return {}
    overview = items[0]
    return {k: str(overview[k]) for k in HARDWARE_FIELDS if k in overview}


def parse_audio(json_text: Optional[str]) -> List[Dict[str, Any]]:
    """Extract input devices from `system_profiler SPAudioDataType -json`."""
    if not json_text:
        return []
    try:
        groups = json.loads(json_text).get("SPAudioDataType", [])
    except (ValueError, AttributeError):
        return []
    devices: List[Dict[str, Any]] = []
    for group in groups:
        if not isinstance(group, dict):
            continue
        for dev in group.get("_items", []):
            if not isinstance(dev, dict):
                continue
            channels = dev.get("coreaudio_device_input")
            if not channels:
                continue
            devices.append(
                {
                    "name": redact_device_name(str(dev.get("_name", "unknown"))),
                    "input_channels": channels,
                    "sample_rate": dev.get("coreaudio_device_srate", "unknown"),
                    "transport": str(dev.get("coreaudio_device_transport", "unknown"))
                    .replace("coreaudio_device_type_", ""),
                    "default_input": dev.get("coreaudio_default_audio_input_device")
                    == "spaudio_yes",
                }
            )
    return devices


def package_version(name: str) -> Optional[str]:
    try:
        return importlib.metadata.version(name)
    except importlib.metadata.PackageNotFoundError:
        return None


def collect(runner: Runner = run_command) -> Dict[str, Any]:
    system = platform.system()
    info: Dict[str, Any] = {
        "generated_utc": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%d %H:%M"),
        "os": system,
        "os_release": platform.release(),
        "machine": platform.machine(),
        "python_version": platform.python_version(),
        "python_executable": redact_home(sys.executable),
        "in_virtualenv": sys.prefix != getattr(sys, "base_prefix", sys.prefix),
        "cpu_count": os.cpu_count(),
        "disk_free_gb": round(shutil.disk_usage(os.path.expanduser("~")).free / 1e9, 1),
        "tools": {t: bool(shutil.which(t)) for t in TOOLS},
        "packages": {p: package_version(p) for p in PACKAGES},
        "hardware": {},
        "audio_inputs": [],
        "rosetta": None,
        "cpu_brand": None,
    }
    if system == "Darwin":
        info["macos_version"] = platform.mac_ver()[0]
        info["hardware"] = parse_hardware(
            runner(["system_profiler", "SPHardwareDataType", "-json"])
        )
        info["audio_inputs"] = parse_audio(
            runner(["system_profiler", "SPAudioDataType", "-json"])
        )
        translated = runner(["sysctl", "-n", "sysctl.proc_translated"])
        info["rosetta"] = translated == "1"
        info["cpu_brand"] = runner(["sysctl", "-n", "machdep.cpu.brand_string"])
    return info


def assess(info: Dict[str, Any]) -> List[str]:
    """Plain findings that affect the MONIQ plan (CP-1, risk R-02)."""
    notes: List[str] = []
    if info["os"] != "Darwin":
        notes.append(
            "Not macOS: this report does not describe the MONIQ development MacBook."
        )
    version = tuple(int(x) for x in info["python_version"].split(".")[:2])
    if version < MIN_PYTHON:
        notes.append(
            "Python %s is older than %d.%d; install a newer Python (e.g. Homebrew)."
            % ((info["python_version"],) + MIN_PYTHON)
        )
    if info.get("rosetta"):
        notes.append(
            "Python is running under Rosetta (x86_64 on Apple Silicon): "
            "install a native arm64 Python, or ML libraries will be slow."
        )
    hw = info.get("hardware", {})
    chip = hw.get("chip_type") or info.get("cpu_brand") or ""
    if info["os"] == "Darwin":
        if chip.startswith("Apple"):
            notes.append("Apple Silicon: on-device ASR is expected to be feasible (to be measured).")
        elif chip:
            notes.append(
                "Intel CPU: real-time on-device ASR + diarisation is at risk (risk R-02)."
            )
        memory = hw.get("physical_memory", "")
        match = re.match(r"(\d+)\s*GB", memory)
        if match and int(match.group(1)) <= 8:
            notes.append("8 GB RAM or less: large models will not fit alongside the IDE (risk R-02).")
        if not info.get("audio_inputs"):
            notes.append("No audio input device found.")
    if info["disk_free_gb"] < 20:
        notes.append("Less than 20 GB free: models and recordings need space.")
    return notes


def render(info: Dict[str, Any]) -> str:
    yes_no = {True: "yes", False: "no", None: "unknown"}
    lines = [
        "MONIQ environment check (tools/moniq_env_check.py)",
        "Generated (UTC): %s" % info["generated_utc"],
        "",
        "OS: %s %s%s"
        % (
            info["os"],
            info.get("macos_version") or info["os_release"],
            "" if info["os"] != "Darwin" else " (Darwin %s)" % info["os_release"],
        ),
        "Architecture (Python build): %s" % info["machine"],
        "Running under Rosetta: %s" % yes_no.get(info.get("rosetta"), "unknown"),
        "CPU: %s" % (info.get("cpu_brand") or "unknown"),
        "Logical CPUs: %s" % info["cpu_count"],
    ]
    for key in HARDWARE_FIELDS:
        if key in info["hardware"]:
            lines.append("%s: %s" % (key, info["hardware"][key]))
    lines += [
        "Disk free (home volume): %.1f GB" % info["disk_free_gb"],
        "Python: %s at %s" % (info["python_version"], info["python_executable"]),
        "In virtualenv: %s" % yes_no[info["in_virtualenv"]],
        "",
        "Tools on PATH: "
        + ", ".join("%s=%s" % (t, yes_no[v]) for t, v in info["tools"].items()),
        "Python packages: "
        + ", ".join("%s=%s" % (p, v or "absent") for p, v in info["packages"].items()),
        "",
        "Audio input devices:",
    ]
    if info["audio_inputs"]:
        for dev in info["audio_inputs"]:
            lines.append(
                "  - %s | %s ch | %s Hz | %s%s"
                % (
                    dev["name"],
                    dev["input_channels"],
                    dev["sample_rate"],
                    dev["transport"],
                    " | DEFAULT" if dev["default_input"] else "",
                )
            )
    else:
        lines.append("  (none found or not macOS)")
    lines += ["", "Findings:"]
    lines += ["  - %s" % n for n in assess(info)] or ["  - none"]
    return "\n".join(lines) + "\n"


def main(argv: Optional[Sequence[str]] = None) -> int:
    sys.stdout.write(render(collect()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
