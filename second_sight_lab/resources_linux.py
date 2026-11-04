"""Linux memory monitoring for lab runs, aware of container (cgroup) limits.

Built for GitHub Codespaces, where the lab runs inside a container:

- /proc/meminfo describes the whole VM, not the container. The container's
  real limit and usage come from its cgroup (v2, or v1 as a fallback); the
  tightest limit on the cgroup or any ancestor applies.
- A container often has no swap, so low or unchanging swap use says nothing
  about headroom. Available memory is judged against the effective limit, and
  OOM kills and limit hits are read from the cgroup's event counters.
- Memory pressure (PSI) is recorded when the kernel provides it.

Every file is read through an injectable `read(path) -> str | None`, so the
tests can describe any machine deterministically. A required metric that
cannot be read raises MonitoringUnavailable: a run must not start, or must
stop, rather than continue unmonitored.
"""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path, PurePosixPath
from typing import Callable, Optional

Reader = Callable[[str], Optional[str]]

CGROUP_ROOT = "/sys/fs/cgroup"
# cgroup v1 reports "no limit" as a number near 2**63 rounded to the page size.
V1_UNLIMITED = 1 << 60
MB = 1024 * 1024


class MonitoringUnavailable(RuntimeError):
    """Adequate memory monitoring cannot be established on this machine."""


def read_file(path: str) -> Optional[str]:
    try:
        with open(path, encoding="utf-8") as handle:
            return handle.read()
    except OSError:
        return None


# --------------------------------------------------------------------- parsers
def parse_meminfo(text: str) -> dict[str, int]:
    """/proc/meminfo -> bytes per key."""
    values = {}
    for line in text.splitlines():
        key, _, rest = line.partition(":")
        parts = rest.split()
        if parts and parts[0].isdigit():
            values[key.strip()] = int(parts[0]) * (1024 if parts[1:2] == ["kB"] else 1)
    return values


def parse_flat_keyed(text: str) -> dict[str, int]:
    """'key value' lines (memory.events, memory.stat, memory.oom_control)."""
    values = {}
    for line in text.splitlines():
        parts = line.split()
        if len(parts) == 2 and parts[1].lstrip("-").isdigit():
            values[parts[0]] = int(parts[1])
    return values


def parse_psi(text: str) -> dict[str, dict[str, float]]:
    """'some avg10=0.00 avg60=0.00 avg300=0.00 total=0' -> {'some': {...}, 'full': {...}}."""
    result = {}
    for line in text.splitlines():
        kind, *fields = line.split()
        entries = {}
        for field in fields:
            name, _, value = field.partition("=")
            try:
                entries[name] = float(value)
            except ValueError:
                continue
        if kind in ("some", "full"):
            result[kind] = entries
    return result


def parse_limit(text: Optional[str]) -> Optional[int]:
    """memory.max / limit_in_bytes -> bytes, or None for 'no limit'."""
    if text is None:
        return None
    value = text.strip()
    if value == "max":
        return None
    number = int(value)
    return None if number >= V1_UNLIMITED else number


def own_cgroups(text: str) -> tuple[Optional[str], Optional[str]]:
    """/proc/self/cgroup -> (v2 path, v1 memory-controller path)."""
    v2 = v1 = None
    for line in text.splitlines():
        parts = line.strip().split(":", 2)
        if len(parts) != 3:
            continue
        _, controllers, path = parts
        if controllers == "":
            v2 = path
        elif "memory" in controllers.split(","):
            v1 = path
    return v2, v1


# --------------------------------------------------------------------- cgroups
def _levels(base: str, path: str, read: Reader, probe: str) -> list[str]:
    """The cgroup's directory and its ancestors up to the mount, deepest first.

    With a private cgroup namespace (Docker, Codespaces) /proc/self/cgroup
    says "/" and the mount itself is the container's cgroup; when the listed
    path is not visible under the mount, the mount is used.
    """
    relative = PurePosixPath(path or "/")
    directory = PurePosixPath(base) / relative.relative_to("/")
    if read(str(directory / probe)) is None:
        directory = PurePosixPath(base)
    levels = [str(directory)]
    while str(directory) != base and directory != directory.parent:
        directory = directory.parent
        levels.append(str(directory))
    return levels


def cgroup_v2(path: str, read: Reader, base: str = CGROUP_ROOT) -> Optional[dict]:
    levels = _levels(base, path, read, "memory.current")
    own = levels[0]
    current = read(f"{own}/memory.current")
    if current is None:
        return None  # memory controller not visible here
    limits = []
    for level in levels:
        limit = parse_limit(read(f"{level}/memory.max"))
        if limit is not None:
            limits.append(limit)
    events_text = read(f"{own}/memory.events")
    if events_text is None:
        raise MonitoringUnavailable(f"{own}/memory.events unreadable: OOM events cannot be detected")
    stat = parse_flat_keyed(read(f"{own}/memory.stat") or "")
    usage = int(current.strip())
    swap = read(f"{own}/memory.swap.current")
    swap_max = read(f"{own}/memory.swap.max")
    psi = read(f"{own}/memory.pressure")
    return {
        "version": 2, "path": own,
        "limit_bytes": min(limits) if limits else None,
        "usage_bytes": usage,
        # Working set, as container runtimes compute it: page cache that can be
        # dropped (inactive_file) does not count against the limit.
        "working_set_bytes": max(0, usage - stat.get("inactive_file", 0)),
        "swap_bytes": None if swap is None else int(swap.strip()),
        # 0 means this container cannot swap at all, whatever the host has.
        "swap_limit_bytes": None if swap_max is None else parse_limit(swap_max),
        "swap_limit_known": swap_max is not None,
        "events": parse_flat_keyed(events_text),
        "psi": parse_psi(psi) if psi else None,
    }


def cgroup_v1(path: str, read: Reader, base: str = CGROUP_ROOT + "/memory") -> Optional[dict]:
    levels = _levels(base, path, read, "memory.usage_in_bytes")
    own = levels[0]
    current = read(f"{own}/memory.usage_in_bytes")
    if current is None:
        return None
    limits = [x for x in (parse_limit(read(f"{lv}/memory.limit_in_bytes")) for lv in levels) if x is not None]
    oom = read(f"{own}/memory.oom_control")
    if oom is None:
        raise MonitoringUnavailable(f"{own}/memory.oom_control unreadable: OOM events cannot be detected")
    oom_values = parse_flat_keyed(oom)
    failcnt = read(f"{own}/memory.failcnt")
    stat = parse_flat_keyed(read(f"{own}/memory.stat") or "")
    usage = int(current.strip())
    memsw = read(f"{own}/memory.memsw.usage_in_bytes")
    return {
        "version": 1, "path": own,
        "limit_bytes": min(limits) if limits else None,
        "usage_bytes": usage,
        "working_set_bytes": max(0, usage - stat.get("total_inactive_file", stat.get("inactive_file", 0))),
        "swap_bytes": None if memsw is None else max(0, int(memsw.strip()) - usage),
        "swap_limit_bytes": None, "swap_limit_known": False,
        # Named like v2 so the monitor treats both alike. v1 has no separate
        # 'oom' counter; 'max' is the number of times usage hit the limit.
        "events": {"oom_kill": oom_values.get("oom_kill", 0),
                   "max": int(failcnt.strip()) if failcnt else 0,
                   "under_oom": oom_values.get("under_oom", 0)},
        "psi": None,
    }


# ---------------------------------------------------------------------- sample
def process_rss_mb(match: str, exclude: str, run: Callable = subprocess.run) -> float:
    out = run(["ps", "-axo", "rss=,command="], capture_output=True, text=True).stdout
    return round(sum(int(line.split()[0]) for line in out.splitlines()
                     if line.strip() and match in line.lower() and exclude not in line) / 1024, 1)


def linux_memory_sample(
    read: Reader = read_file,
    *,
    ollama_rss: Callable[[], float] = lambda: process_rss_mb("ollama", "ss005"),
    lab_peak_rss_mb: Callable[[], float],
    now: Callable[[], float],
) -> dict:
    """One memory sample with the same core keys as the macOS sampler.

    swap_used_mb   host swap in use (SwapTotal - SwapFree), the analogue of
                   macOS vm.swapusage 'used'.
    free_percent   memory still available to this container, as a percentage
                   of its effective limit: min(MemAvailable, limit - working
                   set) / min(MemTotal, limit). Without a cgroup limit this is
                   MemAvailable / MemTotal.
    """
    meminfo_text = read("/proc/meminfo")
    if meminfo_text is None:
        raise MonitoringUnavailable("/proc/meminfo unreadable")
    meminfo = parse_meminfo(meminfo_text)
    missing = [k for k in ("MemTotal", "MemAvailable", "SwapTotal", "SwapFree") if k not in meminfo]
    if missing:
        raise MonitoringUnavailable(f"/proc/meminfo lacks {missing}")
    groups_text = read("/proc/self/cgroup")
    if groups_text is None:
        raise MonitoringUnavailable("/proc/self/cgroup unreadable: container limits unknown")
    v2_path, v1_path = own_cgroups(groups_text)
    cgroup = None
    if v2_path is not None:
        cgroup = cgroup_v2(v2_path, read)
    if cgroup is None and v1_path is not None:
        cgroup = cgroup_v1(v1_path, read)
    if cgroup is None:
        raise MonitoringUnavailable("no cgroup memory controller visible: container limit and OOM events unknown")

    total, available = meminfo["MemTotal"], meminfo["MemAvailable"]
    limit = cgroup["limit_bytes"]
    if limit is not None and limit < total:
        effective_total = limit
        effective_available = max(0, min(available, limit - cgroup["working_set_bytes"]))
    else:
        effective_total, effective_available = total, available
    host_swap_used = meminfo["SwapTotal"] - meminfo["SwapFree"]
    psi = cgroup["psi"]
    if psi is None:
        host_psi = read("/proc/pressure/memory")
        psi = parse_psi(host_psi) if host_psi else None
    return {
        "platform": "linux",
        "swap_used_mb": round(host_swap_used / MB, 1),
        "free_percent": int(100 * effective_available / effective_total),
        "ollama_rss_mb": ollama_rss(),
        "lab_peak_rss_mb": lab_peak_rss_mb(),
        "time": now(),
        "swap_total_mb": round(meminfo["SwapTotal"] / MB, 1),
        "host_total_mb": round(total / MB, 1),
        "host_available_mb": round(available / MB, 1),
        "effective_total_mb": round(effective_total / MB, 1),
        "effective_available_mb": round(effective_available / MB, 1),
        "cgroup": {
            "version": cgroup["version"], "path": cgroup["path"],
            "limit_mb": None if limit is None else round(limit / MB, 1),
            "usage_mb": round(cgroup["usage_bytes"] / MB, 1),
            "working_set_mb": round(cgroup["working_set_bytes"] / MB, 1),
            "swap_mb": None if cgroup["swap_bytes"] is None else round(cgroup["swap_bytes"] / MB, 1),
            "swap_limit_mb": (None if cgroup["swap_limit_bytes"] is None
                              else round(cgroup["swap_limit_bytes"] / MB, 1)),
            "events": cgroup["events"],
        },
        "psi": psi,
        # The container can swap only if the host has swap and the cgroup
        # allows it. False here means the swap clause of the rule cannot fire.
        "container_can_swap": (meminfo["SwapTotal"] > 0 and not (
            cgroup["swap_limit_known"] and cgroup["swap_limit_bytes"] == 0)),
    }


# --------------------------------------------------------------------- monitor
# Proposed Linux rule (docs/SS-CLOUD-002.md). The first three values are the
# pre-registered E3 thresholds; the rest have no macOS counterpart.
LINUX_RULE = {
    "swap_rise_mb": 1024,
    "min_free_percent": 10,
    "consecutive": 3,
    "oom_kill_aborts_immediately": True,
    "missing_metric_aborts_immediately": True,
    "limit_hit_is_strike": True,
    "psi_full_avg10_strike": 10.0,
}
REQUIRED_KEYS = ("swap_used_mb", "free_percent", "cgroup")


class LinuxResourceMonitor:
    """The E3 abort rule measured on Linux, plus container-specific safeguards.

    Strikes (abort after `consecutive` in a row), as pre-registered:
      - swap rise above baseline > swap_rise_mb (host swap, or the cgroup's
        own swap when that rose more), or
      - free_percent < min_free_percent (judged against the container limit).
    Added strikes: the cgroup hit its memory limit since the previous sample;
    PSI 'full' avg10 at or above the threshold.
    Immediate aborts: an OOM kill since the baseline; a sample that is
    missing or lacks a required metric.
    """

    def __init__(self, baseline: dict, rule: dict = LINUX_RULE) -> None:
        self._require(baseline)
        self.baseline, self.rule = baseline, rule
        self.samples, self.strikes = [baseline], 0

    @staticmethod
    def _require(sample) -> None:
        if not isinstance(sample, dict) or any(sample.get(k) is None for k in REQUIRED_KEYS):
            raise MonitoringUnavailable(f"memory sample missing required metrics: {sample!r}")
        if "events" not in sample["cgroup"]:
            raise MonitoringUnavailable("memory sample has no cgroup event counters")

    def check(self, sample) -> Optional[str]:
        try:
            self._require(sample)
        except MonitoringUnavailable as error:
            return f"memory abort: monitoring lost ({error})"
        previous = self.samples[-1]
        self.samples.append(sample)
        events, base_events = sample["cgroup"]["events"], self.baseline["cgroup"]["events"]
        prev_events = previous["cgroup"]["events"]
        oom = events.get("oom_kill", 0) - base_events.get("oom_kill", 0)
        if oom > 0 and self.rule["oom_kill_aborts_immediately"]:
            return f"memory abort: {oom} OOM kill(s) in the container since the run started"

        rise = sample["swap_used_mb"] - self.baseline["swap_used_mb"]
        own_swap, base_own = sample["cgroup"].get("swap_mb"), self.baseline["cgroup"].get("swap_mb")
        if own_swap is not None and base_own is not None:
            rise = max(rise, own_swap - base_own)
        reasons = []
        if rise > self.rule["swap_rise_mb"]:
            reasons.append(f"swap rise {rise:.0f} MB")
        if sample["free_percent"] < self.rule["min_free_percent"]:
            reasons.append(f"free {sample['free_percent']}%")
        if self.rule["limit_hit_is_strike"] and events.get("max", 0) > prev_events.get("max", 0):
            reasons.append(f"memory limit hit {events['max'] - prev_events.get('max', 0)} time(s)")
        full = ((sample.get("psi") or {}).get("full") or {}).get("avg10")
        if full is not None and full >= self.rule["psi_full_avg10_strike"]:
            reasons.append(f"PSI full avg10 {full:.1f}%")
        self.strikes = self.strikes + 1 if reasons else 0
        if self.strikes >= self.rule["consecutive"]:
            return f"memory abort: {', '.join(reasons)} on {self.strikes} consecutive samples"
        return None


def tool_problems(which: Callable[[str], Optional[str]] = shutil.which) -> list[str]:
    """Commands the E3 privacy guard needs on Linux."""
    return [f"`{tool}` not installed (needed for the Ollama socket check)"
            for tool in ("ps", "lsof") if which(tool) is None]


def readiness(sample: Callable[[], dict], which: Callable[[str], Optional[str]] = shutil.which) -> dict:
    """Whether E3-grade monitoring can be established here. Never raises."""
    problems = list(tool_problems(which))
    taken = None
    try:
        taken = sample()
        LinuxResourceMonitor._require(taken)
    except MonitoringUnavailable as error:
        problems.append(str(error))
    except Exception as error:  # any unexpected failure means "not established"
        problems.append(f"memory sampling failed: {error!r}")
    return {"ready": not problems, "problems": problems, "sample": taken,
            "pid": os.getpid(), "cgroup_root": CGROUP_ROOT if Path(CGROUP_ROOT).exists() else None}
