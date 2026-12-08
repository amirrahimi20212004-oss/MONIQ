import sys
import unittest

from tools import moniq_whisper_pilot as pilot


class WhisperPilotTests(unittest.TestCase):
    @unittest.skipUnless(sys.platform == "darwin", "pilot measures macOS resource usage")
    def test_measures_child_process(self):
        elapsed, rss = pilot.run_measured([sys.executable, "-c", "print(1)"])
        self.assertGreater(elapsed, 0)
        self.assertGreater(rss, 0)

    @unittest.skipUnless(sys.platform == "darwin", "pilot measures macOS resource usage")
    def test_failed_child_cannot_produce_a_result(self):
        with self.assertRaisesRegex(RuntimeError, "exited with status 2"):
            pilot.run_measured([sys.executable, "-c", "raise SystemExit(2)"])
