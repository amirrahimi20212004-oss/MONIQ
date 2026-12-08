"""Tests for tools/moniq_mic_check.py analysis (no audio hardware needed)."""

from __future__ import annotations

import os
import tempfile
import unittest
import wave

import numpy as np

from tools import moniq_mic_check as mic

RATE = 16000


def tone(amplitude: float, seconds: float = 1.0) -> np.ndarray:
    t = np.arange(int(RATE * seconds)) / RATE
    return (amplitude * np.sin(2 * np.pi * 440 * t)).astype(np.float32)


class AnalyseTests(unittest.TestCase):
    def test_sine_levels(self):
        stats = mic.analyse(tone(0.5))
        self.assertAlmostEqual(stats["peak_dbfs"], 20 * np.log10(0.5), places=2)
        # RMS of a sine is peak / sqrt(2): about 3.01 dB below peak
        self.assertAlmostEqual(stats["peak_dbfs"] - stats["rms_dbfs"], 3.01, places=1)
        self.assertEqual(stats["clipped_fraction"], 0.0)

    def test_digital_silence_is_silent(self):
        # macOS without mic permission delivers zeros, not an error
        stats = mic.analyse(np.zeros(RATE, dtype=np.float32))
        self.assertTrue(mic.verdict(stats).startswith("SILENT"))

    def test_verdicts(self):
        self.assertTrue(mic.verdict(mic.analyse(tone(0.1))).startswith("OK"))
        self.assertTrue(mic.verdict(mic.analyse(tone(0.001))).startswith("QUIET"))
        self.assertTrue(mic.verdict(mic.analyse(np.clip(tone(2.0), -1, 1))).startswith("CLIPPING"))

    def test_empty_clip_rejected(self):
        with self.assertRaises(ValueError):
            mic.analyse(np.zeros(0))

    def test_save_wav_round_trip(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "clip.wav")
            mic.save_wav(path, tone(0.5).reshape(-1, 1), RATE)
            with wave.open(path) as f:
                self.assertEqual((f.getnchannels(), f.getsampwidth(), f.getframerate(), f.getnframes()),
                                 (1, 2, RATE, RATE))


if __name__ == "__main__":
    unittest.main()
