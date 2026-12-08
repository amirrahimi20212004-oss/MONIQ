"""Tests for tools/moniq_env_check.py (MONIQ Stage 0)."""

from __future__ import annotations

import json
import unittest
from unittest import mock

from tools import moniq_env_check as env

HARDWARE_JSON = json.dumps(
    {
        "SPHardwareDataType": [
            {
                "_name": "hardware_overview",
                "chip_type": "Apple M2",
                "machine_model": "Mac14,2",
                "machine_name": "MacBook Air",
                "number_processors": "proc 8:4:4",
                "physical_memory": "16 GB",
                "platform_UUID": "SECRET-UUID-1234",
                "provisioning_UDID": "SECRET-UDID-5678",
                "serial_number": "SECRETSERIAL9",
            }
        ]
    }
)

AUDIO_JSON = json.dumps(
    {
        "SPAudioDataType": [
            {
                "_name": "coreaudio_device",
                "_items": [
                    {
                        "_name": "MacBook Air Microphone",
                        "coreaudio_default_audio_input_device": "spaudio_yes",
                        "coreaudio_device_input": 1,
                        "coreaudio_device_srate": 48000,
                        "coreaudio_device_transport": "coreaudio_device_type_builtin",
                    },
                    {
                        "_name": "MacBook Air Speakers",
                        "coreaudio_device_output": 2,
                        "coreaudio_device_srate": 48000,
                    },
                    {
                        "_name": "Alex’s AirPods Pro",
                        "coreaudio_device_input": 1,
                        "coreaudio_device_srate": 24000,
                        "coreaudio_device_transport": "coreaudio_device_type_bluetooth",
                    },
                ],
            }
        ]
    }
)


def fake_runner(cmd):
    table = {
        ("system_profiler", "SPHardwareDataType", "-json"): HARDWARE_JSON,
        ("system_profiler", "SPAudioDataType", "-json"): AUDIO_JSON,
        ("sysctl", "-n", "sysctl.proc_translated"): "0",
        ("sysctl", "-n", "machdep.cpu.brand_string"): "Apple M2",
    }
    return table.get(tuple(cmd))


class ParsingTests(unittest.TestCase):
    def test_hardware_allow_list_drops_identifiers(self):
        hw = env.parse_hardware(HARDWARE_JSON)
        self.assertEqual(hw["chip_type"], "Apple M2")
        self.assertEqual(hw["physical_memory"], "16 GB")
        for secret in ("serial_number", "platform_UUID", "provisioning_UDID"):
            self.assertNotIn(secret, hw)

    def test_audio_lists_inputs_only_and_redacts_owner(self):
        devices = env.parse_audio(AUDIO_JSON)
        self.assertEqual([d["name"] for d in devices],
                         ["MacBook Air Microphone", "<owner>'s AirPods Pro"])
        self.assertTrue(devices[0]["default_input"])
        self.assertEqual(devices[1]["transport"], "bluetooth")

    def test_malformed_input_is_tolerated(self):
        for bad in (None, "", "not json", "[]", '{"SPHardwareDataType": [5]}'):
            self.assertEqual(env.parse_hardware(bad), {})
            self.assertEqual(env.parse_audio(bad), [])

    def test_redact_home(self):
        self.assertEqual(env.redact_home("/Users/alex/.venv/bin/python", "/Users/alex"),
                         "~/.venv/bin/python")
        self.assertEqual(env.redact_home("/usr/bin/python3", "/"), "/usr/bin/python3")


class ReportTests(unittest.TestCase):
    def _mac_info(self):
        with mock.patch.object(env.platform, "system", return_value="Darwin"), \
                mock.patch.object(env.platform, "mac_ver", return_value=("15.2", ("", "", ""), "arm64")):
            return env.collect(runner=fake_runner)

    def test_mac_report_contains_no_identifiers(self):
        report = env.render(self._mac_info())
        for secret in ("SECRETSERIAL9", "SECRET-UUID-1234", "SECRET-UDID-5678", "Alex"):
            self.assertNotIn(secret, report)
        self.assertIn("chip_type: Apple M2", report)
        self.assertIn("MacBook Air Microphone | 1 ch | 48000 Hz | builtin | DEFAULT", report)
        self.assertIn("Apple Silicon", report)

    def test_intel_and_low_memory_are_flagged(self):
        info = self._mac_info()
        info["hardware"] = {"cpu_type": "Quad-Core Intel Core i5", "physical_memory": "8 GB"}
        info["cpu_brand"] = "Intel(R) Core(TM) i5"
        notes = " ".join(env.assess(info))
        self.assertIn("Intel CPU", notes)
        self.assertIn("8 GB RAM", notes)

    def test_rosetta_is_flagged(self):
        info = self._mac_info()
        info["rosetta"] = True
        self.assertTrue(any("Rosetta" in n for n in env.assess(info)))

    def test_runs_on_this_machine(self):
        report = env.render(env.collect())
        self.assertIn("MONIQ environment check", report)
        self.assertIn("Findings:", report)


if __name__ == "__main__":
    unittest.main()
