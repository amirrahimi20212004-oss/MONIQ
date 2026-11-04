# SS-CLOUD-002: Linux resource safety for SS-005 E3

**Status:** implemented and tested. The Linux rule is a **proposed amendment
(A1), not approved**. Until it is approved, E3 refuses to start on Linux
(`LINUX_AMENDMENT_APPROVED = False` in `second_sight_lab/ss005_e3.py`).

**Unchanged:** the pre-registration in `docs/SS-005-E3.md`, both E3 result
runs, and `lab_cache/ss005/`. All 155 files are byte-identical before and after
this work. The macOS measurement and monitor are also unchanged.

## The pre-registered rule and how macOS measures it

> Abort when swap used rises more than 1,024 MB above the pre-run baseline,
> **or** system free memory falls below 10%, on 3 consecutive samples.

On the M2 MacBook the two figures come from the following sources:

- **Swap used:** `sysctl vm.swapusage`. macOS grows swap files on demand, so a
  rise in swap is an early, gradual warning. Both aborted E3 runs were stopped
  by this clause, after rises of 1,131 MB and 1,260 MB.
- **Free memory:** `memory_pressure -Q`, "System-wide memory free percentage".
- **Memory exhaustion:** macOS compresses and swaps memory. It slows down
  rather than killing processes.

## Why Linux is not equivalent

These differences were measured in a Linux x86_64 container (Docker, cgroup v2,
6 GB limit, `--memory-swap` equal to the limit):

| Aspect | macOS | Linux container | Equivalent? |
|---|---|---|---|
| Whose memory | The whole machine | `/proc/meminfo` shows the whole VM (3.9 GB here). The container's limit (6 GB here) and usage come from its cgroup, and the smaller of the two applies | No. Must be cgroup-aware |
| Swap | Grows on demand | The VM had 1 GB of swap, but the container's `memory.swap.max` was **0**. Containers commonly cannot swap at all | **No.** The swap clause can never fire |
| Free memory | `memory_pressure` free % | `min(MemAvailable, limit − working set) / min(MemTotal, limit)` | Same intent, different formula. **Not proven equivalent** |
| Running out | Gradual slowdown and swapping | The kernel OOM killer ends a process abruptly, which could be the Ollama runner or the lab process itself | No. There may be no gradual warning to catch on 3 consecutive samples |

The main risk follows from these differences. In a container without swap, low
or flat swap use is not evidence of enough memory. Memory can go from apparently
fine to an OOM kill between two samples.

## What is implemented

The code is in `second_sight_lab/resources_linux.py`. On macOS, `memory_sample()`
and `ResourceMonitor` run exactly as before.

**Sampling.** Each sample keeps the macOS keys (`swap_used_mb`,
`free_percent`, `ollama_rss_mb`, `lab_peak_rss_mb`, `time`) and adds the
following:

- Host total and available memory.
- The effective limit and available memory.
- The cgroup's version, limit (the tightest on the cgroup or any ancestor),
  usage, working set (excluding reclaimable `inactive_file`), swap use and
  swap limit.
- `container_can_swap`.
- The OOM and limit event counters (`oom`, `oom_kill`, `max`, and others).
- Memory pressure (PSI) when the kernel provides it.

Both cgroup v2 and cgroup v1 are supported.

**Fail-safe checks before starting.** `require_platform_monitoring()` is the
first thing `stage_e3()` does, before the test gate, the model check or any
inference. E3 does not start on Linux in any of these cases:

- `/proc/meminfo` is unreadable or incomplete.
- Cgroup membership is unknown.
- No memory controller is visible.
- The OOM event counters are unreadable.
- `ps` or `lsof` is missing.
- The amendment is not approved.

E3 also refuses to start on any platform other than macOS and Linux.

**The Linux monitor** (`LinuxResourceMonitor`, rule `LINUX_RULE`):

| Clause | Source | Effect |
|---|---|---|
| Swap rise > 1,024 MB above baseline (host swap, or the cgroup's own swap if that rose more) | Pre-registered | Strike |
| Free memory < 10%, judged against the container limit | Pre-registered | Strike |
| 3 consecutive strikes | Pre-registered | Abort |
| Any OOM kill in the container since the baseline | **A1** | Immediate abort |
| Missing sample or missing required metric | **A1** | Immediate abort ("monitoring lost") |
| The cgroup hit its memory limit since the previous sample | **A1** | Strike |
| PSI "full" avg10 ≥ 10% | **A1** | Strike |

A test feeds the same swap and free-memory series to both monitors and checks
that the pre-registered clauses give the same decision and strike count on
every sample.

## Proposed amendment A1, for your decision

1. **Keep** the three pre-registered thresholds (1,024 MB, 10%, 3 consecutive)
   with the Linux measurements above.
2. **Add** the four A1 safeguards in the table. Each one only adds ways to
   abort, never removes one.
3. **Refuse to start** unless monitoring is fully established (fail-safe, as
   implemented).
4. **Report Linux E3 runs separately** from the macOS runs. Memory figures,
   latency and possibly CPU numerics differ, so results must not be pooled
   without an equivalence check.
5. **Open choice: a stricter free-memory threshold where the container cannot
   swap.** I recommend 20%: with no swap there is no buffer between "low" and
   "killed", and the A1 OOM abort only fires after the damage is done. This is
   not implemented. Say if you want it, and at what value.

**To approve:** record the decision, with the date and your choice on point 5,
in this document. Then set `LINUX_AMENDMENT_APPROVED = True` in the same commit.
No inference may run on Linux before that commit.

## Remaining blockers for E3 in the cloud

These are independent of A1:

- **Private inputs.** E3 reads the S1 recordings (`recordings/S1/`), the E1, E2
  and cache runs in `lab_results/`, and the reference annotations. All of these
  exist only on the Mac and are Git-ignored. Running E3 in a Codespace requires
  your separate decision on transferring private recordings.
- **Ollama and Moondream** are not installed in the dev container. Installing
  them, and pulling `moondream:latest` with digest `55fc3abd…`, needs separate
  approval.
- **No Codespace has been created.** The cgroup layout of a real Codespace
  (limit, swap, PSI) has not been observed yet. The readiness check runs
  first and refuses to start if anything required is missing.
