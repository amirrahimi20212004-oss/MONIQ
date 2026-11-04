"""SS-CLOUD-002: Linux memory monitoring, cgroup limits, OOM detection and the E3 gate.

Every machine is described by a fake filesystem, so these tests are
deterministic on any platform. Only the last class reads the real machine,
and only on Linux.
"""

from __future__ import annotations

import sys
import types
import unittest
from unittest import mock

from second_sight_lab import resources_linux as rl
from second_sight_lab import ss005_e3 as e3
from second_sight_lab.errors import ScoringError

GiB = 1024 ** 3
MiB = 1024 ** 2


def meminfo(total=16 * GiB, available=12 * GiB, swap_total=0, swap_free=0, drop=()):
    rows = {"MemTotal": total, "MemFree": available // 2, "MemAvailable": available,
            "SwapTotal": swap_total, "SwapFree": swap_free}
    return "".join(f"{k}:{v // 1024:>12} kB\n" for k, v in rows.items() if k not in drop)


def events(oom=0, oom_kill=0, max_=0, high=0, low=0):
    return f"low {low}\nhigh {high}\nmax {max_}\noom {oom}\noom_kill {oom_kill}\noom_group_kill 0\n"


def psi(some=0.0, full=0.0):
    return (f"some avg10={some:.2f} avg60=0.00 avg300=0.00 total=1\n"
            f"full avg10={full:.2f} avg60=0.00 avg300=0.00 total=1\n")


def codespace(limit=8 * GiB, usage=3 * GiB, inactive_file=0, ev=None, swap=None, pressure=None,
              host=None, **extra):
    """A cgroup v2 container with a private cgroup namespace (Docker/Codespaces)."""
    files = {
        "/proc/meminfo": host or meminfo(),
        "/proc/self/cgroup": "0::/\n",
        "/sys/fs/cgroup/memory.current": f"{usage}\n",
        "/sys/fs/cgroup/memory.max": "max\n" if limit is None else f"{limit}\n",
        "/sys/fs/cgroup/memory.events": ev or events(),
        "/sys/fs/cgroup/memory.stat": f"anon {usage}\ninactive_file {inactive_file}\n",
    }
    if swap is not None:
        files["/sys/fs/cgroup/memory.swap.current"] = f"{swap}\n"
    if pressure is not None:
        files["/sys/fs/cgroup/memory.pressure"] = pressure
    files.update(extra)
    return {k: v for k, v in files.items() if v is not None}


def sample(files, rss=1500.0):
    return rl.linux_memory_sample(files.get, ollama_rss=lambda: rss, lab_peak_rss_mb=lambda: 250.0,
                                  now=lambda: 1.0)


class ParserTests(unittest.TestCase):
    def test_meminfo_in_bytes(self):
        values = rl.parse_meminfo(meminfo(total=2 * GiB))
        self.assertEqual(2 * GiB, values["MemTotal"])

    def test_limits(self):
        self.assertIsNone(rl.parse_limit("max\n"))
        self.assertIsNone(rl.parse_limit("9223372036854771712\n"))  # cgroup v1 "unlimited"
        self.assertEqual(8 * GiB, rl.parse_limit(f"{8 * GiB}\n"))
        self.assertIsNone(rl.parse_limit(None))

    def test_psi(self):
        self.assertEqual(12.5, rl.parse_psi(psi(full=12.5))["full"]["avg10"])

    def test_own_cgroups(self):
        self.assertEqual(("/", None), rl.own_cgroups("0::/\n"))
        self.assertEqual((None, "/docker/abc"),
                         rl.own_cgroups("4:cpu,cpuacct:/docker/abc\n9:memory:/docker/abc\n"))

    def test_process_rss_excludes_the_lab_itself(self):
        out = "  2048 /usr/bin/ollama serve\n  1024 /usr/bin/ollama runner\n   512 python -m ss005 ollama\n"
        run = lambda *a, **k: types.SimpleNamespace(stdout=out)
        self.assertEqual(3.0, rl.process_rss_mb("ollama", "ss005", run=run))


class SampleTests(unittest.TestCase):
    def test_free_percent_is_judged_against_the_container_limit(self):
        # Host VM has 16 GiB with 12 GiB available, but the container may use 8 GiB and holds 6.
        s = sample(codespace(limit=8 * GiB, usage=6 * GiB))
        self.assertEqual(25, s["free_percent"])
        self.assertEqual(8192.0, s["effective_total_mb"])
        self.assertEqual(8192.0, s["cgroup"]["limit_mb"])
        self.assertEqual(75, int(100 * s["host_available_mb"] / s["host_total_mb"]))

    def test_reclaimable_page_cache_is_not_counted_as_used(self):
        s = sample(codespace(limit=8 * GiB, usage=7 * GiB, inactive_file=3 * GiB))
        self.assertEqual(4096.0, s["cgroup"]["working_set_mb"])
        self.assertEqual(50, s["free_percent"])

    def test_without_a_limit_the_host_figure_is_used(self):
        s = sample(codespace(limit=None, host=meminfo(total=32 * GiB, available=8 * GiB)))
        self.assertIsNone(s["cgroup"]["limit_mb"])
        self.assertEqual(25, s["free_percent"])

    def test_host_with_less_memory_than_the_limit_uses_the_host(self):
        s = sample(codespace(limit=64 * GiB, host=meminfo(total=16 * GiB, available=4 * GiB)))
        self.assertEqual(25, s["free_percent"])

    def test_tightest_ancestor_limit_applies(self):
        files = {
            "/proc/meminfo": meminfo(),
            "/proc/self/cgroup": "0::/user.slice/lab.scope\n",
            "/sys/fs/cgroup/user.slice/lab.scope/memory.current": f"{1 * GiB}\n",
            "/sys/fs/cgroup/user.slice/lab.scope/memory.max": "max\n",
            "/sys/fs/cgroup/user.slice/lab.scope/memory.events": events(),
            "/sys/fs/cgroup/user.slice/memory.max": f"{4 * GiB}\n",
        }
        s = sample(files)
        self.assertEqual(4096.0, s["cgroup"]["limit_mb"])
        self.assertEqual(75, s["free_percent"])

    def test_the_smaller_of_two_limits_wins_at_either_level(self):
        for own, parent, expected in ((6 * GiB, 4 * GiB, 4096.0), (2 * GiB, 4 * GiB, 2048.0)):
            files = {
                "/proc/meminfo": meminfo(),
                "/proc/self/cgroup": "0::/user.slice/lab.scope\n",
                "/sys/fs/cgroup/user.slice/lab.scope/memory.current": f"{1 * GiB}\n",
                "/sys/fs/cgroup/user.slice/lab.scope/memory.max": f"{own}\n",
                "/sys/fs/cgroup/user.slice/lab.scope/memory.events": events(),
                "/sys/fs/cgroup/user.slice/memory.max": f"{parent}\n",
            }
            self.assertEqual(expected, sample(files)["cgroup"]["limit_mb"])

    def test_no_swap_is_reported_not_assumed_safe(self):
        s = sample(codespace(limit=8 * GiB, usage=int(7.6 * GiB)))
        self.assertEqual(0.0, s["swap_total_mb"])
        self.assertEqual(0.0, s["swap_used_mb"])
        self.assertLess(s["free_percent"], 10)

    def test_container_without_swap_is_flagged_even_when_the_host_has_swap(self):
        # Measured in Docker: the VM has 1 GiB swap, the container's memory.swap.max is 0.
        host = meminfo(swap_total=1 * GiB, swap_free=1 * GiB)
        s = sample(codespace(host=host, **{"/sys/fs/cgroup/memory.swap.max": "0\n"}))
        self.assertEqual(0.0, s["cgroup"]["swap_limit_mb"])
        self.assertFalse(s["container_can_swap"])
        s = sample(codespace(host=host, **{"/sys/fs/cgroup/memory.swap.max": "max\n"}))
        self.assertIsNone(s["cgroup"]["swap_limit_mb"])
        self.assertTrue(s["container_can_swap"])
        self.assertFalse(sample(codespace())["container_can_swap"])  # no host swap

    def test_swap_and_psi_are_recorded(self):
        s = sample(codespace(swap=512 * MiB, pressure=psi(some=3, full=1),
                             host=meminfo(swap_total=4 * GiB, swap_free=3 * GiB)))
        self.assertEqual(1024.0, s["swap_used_mb"])
        self.assertEqual(512.0, s["cgroup"]["swap_mb"])
        self.assertEqual(1.0, s["psi"]["full"]["avg10"])

    def test_host_psi_is_the_fallback(self):
        s = sample(codespace(**{"/proc/pressure/memory": psi(full=4)}))
        self.assertEqual(4.0, s["psi"]["full"]["avg10"])

    def test_psi_absent_is_none_not_an_error(self):
        self.assertIsNone(sample(codespace())["psi"])

    def test_cgroup_v1_fallback(self):
        files = {
            "/proc/meminfo": meminfo(),
            "/proc/self/cgroup": "9:memory:/docker/abc\n",
            "/sys/fs/cgroup/memory/docker/abc/memory.usage_in_bytes": f"{3 * GiB}\n",
            "/sys/fs/cgroup/memory/docker/abc/memory.limit_in_bytes": f"{4 * GiB}\n",
            "/sys/fs/cgroup/memory/memory.limit_in_bytes": "9223372036854771712\n",
            "/sys/fs/cgroup/memory/docker/abc/memory.oom_control": "oom_kill_disable 0\nunder_oom 0\noom_kill 2\n",
            "/sys/fs/cgroup/memory/docker/abc/memory.failcnt": "7\n",
            "/sys/fs/cgroup/memory/docker/abc/memory.stat": f"total_inactive_file {1 * GiB}\n",
        }
        s = sample(files)
        self.assertEqual(1, s["cgroup"]["version"])
        self.assertEqual(4096.0, s["cgroup"]["limit_mb"])
        self.assertEqual(50, s["free_percent"])
        self.assertEqual({"oom_kill": 2, "max": 7, "under_oom": 0}, s["cgroup"]["events"])


class MissingMetricTests(unittest.TestCase):
    def assertUnavailable(self, files, text):
        with self.assertRaises(rl.MonitoringUnavailable) as caught:
            sample(files)
        self.assertIn(text, str(caught.exception))

    def test_meminfo_missing(self):
        self.assertUnavailable(codespace(**{"/proc/meminfo": None}), "/proc/meminfo unreadable")

    def test_meminfo_incomplete(self):
        self.assertUnavailable(codespace(host=meminfo(drop=("MemAvailable",))), "MemAvailable")

    def test_cgroup_membership_unknown(self):
        self.assertUnavailable(codespace(**{"/proc/self/cgroup": None}), "container limits unknown")

    def test_no_memory_controller(self):
        files = codespace(**{"/sys/fs/cgroup/memory.current": None})
        self.assertUnavailable(files, "no cgroup memory controller")

    def test_oom_events_unreadable(self):
        self.assertUnavailable(codespace(**{"/sys/fs/cgroup/memory.events": None}), "OOM events")

    def test_v1_oom_control_unreadable(self):
        files = {"/proc/meminfo": meminfo(), "/proc/self/cgroup": "9:memory:/\n",
                 "/sys/fs/cgroup/memory/memory.usage_in_bytes": "1\n"}
        self.assertUnavailable(files, "oom_control")


class MonitorTests(unittest.TestCase):
    def run_samples(self, monitor, samples):
        return [monitor.check(s) for s in samples]

    def test_low_free_memory_without_swap_aborts_when_sustained(self):
        base = sample(codespace(usage=2 * GiB))
        tight = sample(codespace(usage=int(7.5 * GiB)))  # 6% free, swap still 0
        monitor = rl.LinuxResourceMonitor(base)
        reasons = self.run_samples(monitor, [tight, tight, tight])
        self.assertEqual([None, None], reasons[:2])
        self.assertIn("free 6%", reasons[2])

    def test_a_recovery_resets_the_strikes(self):
        base, ok = sample(codespace(usage=2 * GiB)), sample(codespace(usage=2 * GiB))
        tight = sample(codespace(usage=int(7.5 * GiB)))
        monitor = rl.LinuxResourceMonitor(base)
        self.assertEqual([None] * 5, self.run_samples(monitor, [tight, tight, ok, tight, tight]))

    def test_swap_rise_aborts_when_sustained(self):
        base = sample(codespace(host=meminfo(swap_total=8 * GiB, swap_free=8 * GiB)))
        swapping = sample(codespace(host=meminfo(swap_total=8 * GiB, swap_free=6 * GiB)))
        reasons = self.run_samples(rl.LinuxResourceMonitor(base), [swapping] * 3)
        self.assertIn("swap rise 2048 MB", reasons[2])

    def test_container_swap_rise_counts_even_if_host_swap_is_flat(self):
        base = sample(codespace(swap=0))
        swapping = sample(codespace(swap=1100 * MiB))
        reasons = self.run_samples(rl.LinuxResourceMonitor(base), [swapping] * 3)
        self.assertIn("swap rise 1100 MB", reasons[2])

    def test_oom_kill_aborts_immediately(self):
        base = sample(codespace())
        killed = sample(codespace(ev=events(oom=1, oom_kill=1)))
        self.assertIn("OOM kill", rl.LinuxResourceMonitor(base).check(killed))

    def test_oom_kills_before_the_run_do_not_count(self):
        base = sample(codespace(ev=events(oom_kill=3)))
        self.assertIsNone(rl.LinuxResourceMonitor(base).check(sample(codespace(ev=events(oom_kill=3)))))

    def test_hitting_the_memory_limit_is_a_strike(self):
        monitor = rl.LinuxResourceMonitor(sample(codespace()))
        hits = [sample(codespace(ev=events(max_=n))) for n in (1, 2, 3)]
        reasons = self.run_samples(monitor, hits)
        self.assertEqual([None, None], reasons[:2])
        self.assertIn("memory limit hit", reasons[2])

    def test_memory_pressure_is_a_strike(self):
        monitor = rl.LinuxResourceMonitor(sample(codespace()))
        stalled = sample(codespace(pressure=psi(full=25)))
        self.assertIn("PSI full avg10 25.0%", self.run_samples(monitor, [stalled] * 3)[2])

    def test_lost_monitoring_aborts_immediately(self):
        monitor = rl.LinuxResourceMonitor(sample(codespace()))
        self.assertIn("monitoring lost", monitor.check(None))
        broken = dict(sample(codespace()), free_percent=None)
        self.assertIn("monitoring lost", rl.LinuxResourceMonitor(sample(codespace())).check(broken))

    def test_baseline_without_metrics_is_refused(self):
        with self.assertRaises(rl.MonitoringUnavailable):
            rl.LinuxResourceMonitor({"swap_used_mb": 0.0, "free_percent": 50})

    def test_preregistered_clauses_decide_exactly_like_the_macos_monitor(self):
        """Same swap and free-memory figures -> same decisions, sample by sample."""
        base = {"swap_used_mb": 4000.0, "free_percent": 46}
        series = [(4100, 40), (5100, 30), (5200, 30), (4000, 9), (4000, 8), (4000, 50),
                  (5100, 20), (5100, 20), (5100, 20), (4000, 50)]
        mac = e3.ResourceMonitor(dict(base))
        linux = rl.LinuxResourceMonitor(dict(base, cgroup={"events": {}, "swap_mb": None}))
        for swap, free in series:
            m = mac.check({"swap_used_mb": float(swap), "free_percent": free})
            n = linux.check({"swap_used_mb": float(swap), "free_percent": free,
                             "cgroup": {"events": {}, "swap_mb": None}})
            self.assertEqual(m is None, n is None, (swap, free))
            self.assertEqual(mac.strikes, linux.strikes)

    def test_rule_keeps_the_preregistered_thresholds(self):
        for key in ("swap_rise_mb", "min_free_percent", "consecutive"):
            self.assertEqual(e3.ABORT[key], rl.LINUX_RULE[key])


class ReadinessTests(unittest.TestCase):
    def test_ready(self):
        state = rl.readiness(lambda: sample(codespace()), which=lambda tool: f"/usr/bin/{tool}")
        self.assertTrue(state["ready"])
        self.assertEqual([], state["problems"])

    def test_missing_lsof_is_not_ready(self):
        state = rl.readiness(lambda: sample(codespace()),
                             which=lambda tool: None if tool == "lsof" else "/bin/ps")
        self.assertFalse(state["ready"])
        self.assertIn("lsof", state["problems"][0])

    def test_unreadable_cgroup_is_not_ready_and_does_not_raise(self):
        state = rl.readiness(lambda: sample(codespace(**{"/sys/fs/cgroup/memory.events": None})),
                             which=lambda tool: "/bin/x")
        self.assertFalse(state["ready"])
        self.assertIn("OOM events", state["problems"][0])

    def test_unexpected_failure_is_not_ready(self):
        def boom():
            raise ValueError("garbled")
        state = rl.readiness(boom, which=lambda tool: "/bin/x")
        self.assertFalse(state["ready"])


class E3GateTests(unittest.TestCase):
    READY = {"ready": True, "problems": [], "sample": None}

    def test_linux_amendment_is_not_approved(self):
        self.assertIs(False, e3.LINUX_AMENDMENT_APPROVED)

    def test_macos_is_unchanged(self):
        check = mock.Mock()
        self.assertIsNone(e3.require_platform_monitoring("darwin", approved=False, check=check))
        check.assert_not_called()

    def test_linux_without_monitoring_refuses(self):
        state = {"ready": False, "problems": ["`lsof` not installed"], "sample": None}
        with self.assertRaises(ScoringError) as caught:
            e3.require_platform_monitoring("linux", approved=True, check=lambda: state)
        self.assertIn("cannot establish", str(caught.exception))

    def test_linux_without_approval_refuses(self):
        with self.assertRaises(ScoringError) as caught:
            e3.require_platform_monitoring("linux", approved=False, check=lambda: self.READY)
        self.assertIn("proposed amendment", str(caught.exception))

    def test_linux_with_monitoring_and_approval_proceeds(self):
        self.assertIs(self.READY, e3.require_platform_monitoring("linux", approved=True,
                                                                  check=lambda: self.READY))

    def test_other_platforms_refuse(self):
        with self.assertRaises(ScoringError):
            e3.require_platform_monitoring("win32", approved=True, check=lambda: self.READY)

    def test_stage_refuses_on_linux_before_tests_model_or_inference(self):
        guarded = mock.Mock(side_effect=AssertionError("must not be reached"))
        with mock.patch.object(e3.sys, "platform", "linux"), \
                mock.patch.object(e3.resources_linux, "readiness", return_value=self.READY), \
                mock.patch.object(e3, "run_tests", guarded), \
                mock.patch.object(e3, "model_check", guarded), \
                mock.patch.object(e3, "OllamaVerifier", guarded):
            with self.assertRaises(ScoringError) as caught:
                e3.stage_e3()
        self.assertIn("proposed amendment", str(caught.exception))
        guarded.assert_not_called()

    def test_monitor_and_sampler_follow_the_platform(self):
        base = sample(codespace())
        with mock.patch.object(e3.sys, "platform", "linux"):
            self.assertIsInstance(e3.monitor_for(base), rl.LinuxResourceMonitor)
            with mock.patch.object(e3.resources_linux, "linux_memory_sample", return_value=base) as linux:
                self.assertIs(base, e3.memory_sample())
            linux.assert_called_once()
        with mock.patch.object(e3.sys, "platform", "darwin"):
            self.assertIsInstance(e3.monitor_for({"swap_used_mb": 0.0, "free_percent": 50}),
                                  e3.ResourceMonitor)
            with mock.patch.object(e3, "_memory_sample_macos", return_value={"mac": 1}) as mac:
                self.assertEqual({"mac": 1}, e3.memory_sample())
            mac.assert_called_once()
        with mock.patch.object(e3.sys, "platform", "freebsd14"):
            with self.assertRaises(rl.MonitoringUnavailable):
                e3.memory_sample()

    def test_verifier_aborts_on_an_oom_kill_after_logging_the_query(self):
        base = sample(codespace())
        killed = sample(codespace(ev=events(oom_kill=1)))
        verifier = e3.OllamaVerifier(rl.LinuxResourceMonitor(base),
                                     post=lambda path, payload: {"response": "yes"},
                                     sockets=lambda: {"server": [], "gui": []},
                                     memory=lambda: killed)
        with self.assertRaises(ScoringError) as caught:
            verifier.ask("decision", "cup", b"jpeg", "t1")
        self.assertIn("OOM kill", str(caught.exception))
        self.assertEqual(1, len(verifier.log))

    def test_lab_peak_rss_is_in_megabytes(self):
        usage = types.SimpleNamespace(ru_maxrss=300 * 1024 * (1024 if sys.platform == "darwin" else 1))
        with mock.patch.object(e3.resource, "getrusage", return_value=usage):
            self.assertEqual(300.0, e3._lab_peak_rss_mb())


@unittest.skipUnless(sys.platform.startswith("linux"), "reads this Linux machine's /proc and cgroup")
class RealLinuxMachineTests(unittest.TestCase):
    def test_this_machine_can_be_sampled(self):
        s = e3.memory_sample()
        self.assertEqual("linux", s["platform"])
        self.assertTrue(0 <= s["free_percent"] <= 100)
        self.assertGreater(s["effective_total_mb"], 0)
        self.assertIn(s["cgroup"]["version"], (1, 2))
        self.assertIn("oom_kill", s["cgroup"]["events"])
        self.assertIn("container_can_swap", s)
        rl.LinuxResourceMonitor(s)  # a real sample is a valid baseline


if __name__ == "__main__":
    unittest.main()
