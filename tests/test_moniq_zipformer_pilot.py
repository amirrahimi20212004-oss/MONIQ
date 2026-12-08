import unittest

from tools import moniq_zipformer_pilot as pilot


class ZipformerPilotTests(unittest.TestCase):
    def test_pilot_normalizer_handles_case_punctuation_and_apostrophes(self):
        self.assertEqual(pilot.tokens(" Don't forget: Blue, please. "), ["don't", "forget", "blue", "please"])

    def test_fixed_phrases_are_unique_and_nonempty(self):
        phrases = [tuple(pilot.tokens(phrase)) for phrase in pilot.PHRASES]
        self.assertTrue(all(phrases))
        self.assertEqual(len(set(phrases)), len(phrases))


if __name__ == "__main__":
    unittest.main()
