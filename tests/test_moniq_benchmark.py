import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tools import moniq_benchmark as benchmark


class BenchmarkTests(unittest.TestCase):
    def test_quiet_fixture_has_correct_geometry_and_counts(self):
        fixture = benchmark.fixture("quiet")
        self.assertEqual(len(fixture), 50)
        self.assertTrue(all(len(pcm) == 640 for pcm, _ in fixture))
        result = benchmark.run("quiet", 1, 200)
        self.assertEqual(result["activity"], {
            "true_positive_frames": 36, "false_positive_frames": 0,
            "false_negative_frames": 0, "true_negative_frames": 14,
            "precision": 1.0, "recall": 1.0, "f1": 1.0,
        })

    def test_noisy_fixture_exercises_both_error_paths(self):
        result = benchmark.run("noisy", 1, 200)
        self.assertEqual(result["activity"]["false_positive_frames"], 8)
        self.assertEqual(result["activity"]["false_negative_frames"], 8)
        self.assertEqual(result["activity"]["true_positive_frames"], 20)
        self.assertEqual(result["activity"]["true_negative_frames"], 14)

    def test_fixture_hash_is_stable_and_covers_duration_and_scene(self):
        def digest(scene, seconds, threshold):
            return benchmark.run(scene, seconds, threshold)["fixture"]["pcm_and_labels_sha256"]
        baseline = digest("quiet", 1, 200)
        self.assertEqual(baseline, digest("quiet", 1, 250))
        self.assertNotEqual(baseline, digest("quiet", 2, 200))
        self.assertNotEqual(baseline, digest("noisy", 1, 200))

    def test_paced_mode_releases_frames_at_end_and_omits_rtf(self):
        ticks = [0]
        def sleep(delay):
            ticks[0] += round(delay * 1e9)
        with patch.object(benchmark.time, "monotonic_ns", side_effect=lambda: ticks[0]), \
             patch.object(benchmark.time, "sleep", side_effect=sleep):
            result = benchmark.run("quiet", 1, 200, paced=True)
        self.assertEqual(ticks[0], 1_000_000_000)
        self.assertEqual(result["measurement"]["paced_input_lateness_p95_ms"], 0)
        self.assertIsNone(result["measurement"]["wall_rtf"])

    def test_percentile_and_undefined_rate(self):
        self.assertEqual(benchmark.nearest_rank([6, 9, 2, 1], 0.50), 2)
        self.assertEqual(benchmark.nearest_rank([6, 9, 2, 1], 0.95), 9)
        self.assertIsNone(benchmark.activity_metrics(0, 0, 0, 0)["precision"])

    def test_json_cli_and_invalid_duration(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(benchmark.main(["--seconds", "1"]), 0)
        result = json.loads(out.getvalue())
        self.assertEqual(result["schema_version"], 1)
        self.assertEqual(result["fixture"]["frame_count"], 50)
        self.assertEqual(result["mode"], "accelerated")
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as error:
            benchmark.main(["--seconds", "0"])
        self.assertEqual(error.exception.code, 2)

    def test_word_edits_and_condition_weighted_wer(self):
        self.assertEqual(benchmark.word_edits(["a", "b", "c"], ["a", "x"]), (1, 1, 0))
        data = {"schema_version": 1, "utterances": [
            {"id": "q", "condition": "TC-Q", "reference": ["a", "b"], "hypothesis": ["a", "x"]},
            {"id": "s", "condition": "TC-Q", "reference": [], "hypothesis": ["extra"]},
            {"id": "n", "condition": "TC-N", "reference": ["c"], "hypothesis": []},
        ]}
        conditions = benchmark.score_asr(data)["conditions"]
        self.assertEqual(conditions["TC-Q"]["wer"], 1.0)
        self.assertEqual(conditions["TC-Q"]["substitutions"], 1)
        self.assertEqual(conditions["TC-Q"]["insertions"], 1)
        self.assertEqual(conditions["TC-N"]["deletions"], 1)
        data["utterances"].append(data["utterances"][0])
        with self.assertRaisesRegex(ValueError, "unique"):
            benchmark.score_asr(data)

    def test_asr_cli_reports_counts_and_hash_without_echoing_input(self):
        data = {"schema_version": 1, "utterances": [{
            "id": "quiet-id", "condition": "TC-Q",
            "reference": [], "hypothesis": ["fixture-token"],
        }]}
        out = io.StringIO()
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "asr.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            with contextlib.redirect_stdout(out):
                self.assertEqual(benchmark.main(["--asr-results", str(path)]), 0)
        report = json.loads(out.getvalue())
        self.assertEqual(report["mode"], "asr_score")
        self.assertEqual(len(report["input_sha256"]), 64)
        self.assertEqual(report["conditions"]["TC-Q"]["insertions"], 1)
        self.assertIsNone(report["conditions"]["TC-Q"]["wer"])
        self.assertNotIn("fixture-token", out.getvalue())
        self.assertNotIn("quiet-id", out.getvalue())


if __name__ == "__main__":
    unittest.main()
