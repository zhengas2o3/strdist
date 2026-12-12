"""Tests for American Soundex encoding.

Reference values are the textbook examples: Robert/Rupert -> R163,
Ashcraft -> A261, Jackson -> J250, Pfister -> P236, Tymczak -> T522,
Euler -> E460, Gauss -> G200, Lloyd -> L300.
"""

import unittest

from strdist.soundex import same_soundex, soundex


class TestSoundex(unittest.TestCase):
    def test_robert(self):
        self.assertEqual(soundex("Robert"), "R163")

    def test_rupert_same_as_robert(self):
        self.assertEqual(soundex("Rupert"), "R163")
        self.assertTrue(same_soundex("Robert", "Rupert"))

    def test_ashcraft(self):
        self.assertEqual(soundex("Ashcraft"), "A261")

    def test_jackson(self):
        self.assertEqual(soundex("Jackson"), "J250")

    def test_pfister(self):
        self.assertEqual(soundex("Pfister"), "P236")

    def test_tymczak(self):
        self.assertEqual(soundex("Tymczak"), "T522")

    def test_euler(self):
        self.assertEqual(soundex("Euler"), "E460")

    def test_gauss(self):
        self.assertEqual(soundex("Gauss"), "G200")

    def test_lloyd(self):
        # The second L shares the first letter's code and is not coded.
        self.assertEqual(soundex("Lloyd"), "L300")

    def test_case_insensitive(self):
        self.assertEqual(soundex("robert"), "R163")
        self.assertEqual(soundex("ROBERT"), "R163")

    def test_short_word_padded(self):
        self.assertEqual(soundex("Lee"), "L000")
        self.assertEqual(soundex("A"), "A000")

    def test_h_and_w_do_not_break_adjacency(self):
        # "Ashcraft": S and C (both code 2) separated only by H count once.
        self.assertEqual(soundex("Ashcraft"), "A261")
        # "BB" with H between the Bs still codes the second B once only.
        self.assertEqual(soundex("BHB"), "B000")

    def test_vowel_breaks_adjacency(self):
        # "Bab": B, then A (vowel) resets, then B is coded as 1.
        self.assertEqual(soundex("Bab"), "B100")

    def test_different_words_differ(self):
        self.assertFalse(same_soundex("Robert", "Ashcraft"))

    def test_no_letters_raises(self):
        with self.assertRaises(ValueError):
            soundex("123")
        with self.assertRaises(ValueError):
            soundex("")


if __name__ == "__main__":
    unittest.main()
