"""Tests for string distance and similarity metrics.

Reference values are hand-checked against the standard definitions:
Levenshtein("kitten", "sitting") = 3, Levenshtein("flaw", "lawn") = 2,
Hamming("karolin", "kathrin") = 3, Jaro("MARTHA", "MARHTA") = 0.9444,
Jaro-Winkler("MARTHA", "MARHTA") = 0.9611 and
Jaro-Winkler("DWAYNE", "DUANE") = 0.84.
"""

import unittest

from strdist.metrics import (
    align,
    damerau_levenshtein,
    edit_script,
    hamming,
    jaccard_ngrams,
    jaro,
    jaro_winkler,
    levenshtein,
    levenshtein_table,
    ngrams,
    normalized_similarity,
)


class TestLevenshtein(unittest.TestCase):
    def test_classic_kitten_sitting(self):
        self.assertEqual(levenshtein("kitten", "sitting"), 3)

    def test_classic_flaw_lawn(self):
        self.assertEqual(levenshtein("flaw", "lawn"), 2)

    def test_identical(self):
        self.assertEqual(levenshtein("abc", "abc"), 0)

    def test_empty_both(self):
        self.assertEqual(levenshtein("", ""), 0)

    def test_empty_one(self):
        self.assertEqual(levenshtein("", "abc"), 3)
        self.assertEqual(levenshtein("abc", ""), 3)

    def test_single_substitution(self):
        self.assertEqual(levenshtein("a", "b"), 1)

    def test_gumbo_gambol(self):
        self.assertEqual(levenshtein("gumbo", "gambol"), 2)

    def test_saturday_sunday(self):
        self.assertEqual(levenshtein("saturday", "sunday"), 3)

    def test_book_back(self):
        self.assertEqual(levenshtein("book", "back"), 2)

    def test_symmetric(self):
        for a, b in [("kitten", "sitting"), ("flaw", "lawn"),
                     ("hello", "world"), ("", "abc")]:
            self.assertEqual(levenshtein(a, b), levenshtein(b, a))

    def test_triangle_inequality(self):
        # lev(a, c) <= lev(a, b) + lev(b, c) for a small sample.
        words = ["kitten", "sitting", "bitten", "mitten", "smitten"]
        for a in words:
            for b in words:
                for c in words:
                    self.assertLessEqual(
                        levenshtein(a, c),
                        levenshtein(a, b) + levenshtein(b, c))

    def test_table_corner(self):
        table = levenshtein_table("kitten", "sitting")
        self.assertEqual(table[6][7], 3)
        self.assertEqual(table[0][7], 7)
        self.assertEqual(table[6][0], 6)


class TestEditScript(unittest.TestCase):
    def _apply(self, a, ops):
        """Apply an edit script to ``a`` and return the result."""
        out = []
        i = 0
        for op in ops:
            if op[0] == "match":
                self.assertEqual(a[i], op[1])
                out.append(op[1])
                i += 1
            elif op[0] == "substitute":
                self.assertEqual(a[i], op[1])
                out.append(op[2])
                i += 1
            elif op[0] == "delete":
                self.assertEqual(a[i], op[1])
                i += 1
            else:  # insert
                out.append(op[1])
        self.assertEqual(i, len(a))
        return "".join(out)

    def test_kitten_sitting_reconstructs(self):
        ops = edit_script("kitten", "sitting")
        self.assertEqual(self._apply("kitten", ops), "sitting")
        edits = [op for op in ops if op[0] != "match"]
        self.assertEqual(len(edits), 3)

    def test_flaw_lawn_reconstructs(self):
        ops = edit_script("flaw", "lawn")
        self.assertEqual(self._apply("flaw", ops), "lawn")
        edits = [op for op in ops if op[0] != "match"]
        self.assertEqual(len(edits), 2)

    def test_single_substitution(self):
        self.assertEqual(edit_script("a", "b"), [("substitute", "a", "b")])

    def test_insert_only(self):
        self.assertEqual(edit_script("", "ab"),
                         [("insert", "a"), ("insert", "b")])

    def test_delete_only(self):
        self.assertEqual(edit_script("ab", ""),
                         [("delete", "a"), ("delete", "b")])

    def test_identical_is_all_matches(self):
        self.assertEqual(edit_script("abc", "abc"),
                         [("match", "a"), ("match", "b"), ("match", "c")])

    def test_align_cat_cut(self):
        top, middle, bottom = align("cat", "cut")
        self.assertEqual((top, middle, bottom), ("cat", "|*|", "cut"))

    def test_align_deletion(self):
        top, middle, bottom = align("ab", "a")
        self.assertEqual((top, middle, bottom), ("ab", "| ", "a-"))

    def test_align_reconstructs(self):
        for a, b in [("kitten", "sitting"), ("flaw", "lawn"),
                     ("gumbo", "gambol")]:
            top, _, bottom = align(a, b)
            self.assertEqual(top.replace("-", ""), a)
            self.assertEqual(bottom.replace("-", ""), b)


class TestDamerauLevenshtein(unittest.TestCase):
    def test_transposition_costs_one(self):
        self.assertEqual(damerau_levenshtein("ab", "ba"), 1)
        self.assertEqual(levenshtein("ab", "ba"), 2)

    def test_adjacent_swap_inside_word(self):
        self.assertEqual(damerau_levenshtein("abc", "acb"), 1)

    def test_ca_abc(self):
        # "ca" -> "ac" is one transposition, but optimal string
        # alignment cannot combine it with the insertion of "b",
        # so the restricted (OSA) distance is 3, not 2.
        self.assertEqual(damerau_levenshtein("ca", "ac"), 1)
        self.assertEqual(damerau_levenshtein("ca", "abc"), 3)

    def test_two_transpositions(self):
        self.assertEqual(damerau_levenshtein("abcd", "badc"), 2)

    def test_no_benefit_without_transposition(self):
        self.assertEqual(damerau_levenshtein("kitten", "sitting"), 3)

    def test_identical_and_empty(self):
        self.assertEqual(damerau_levenshtein("abc", "abc"), 0)
        self.assertEqual(damerau_levenshtein("", "abc"), 3)

    def test_never_exceeds_levenshtein(self):
        pairs = [("ab", "ba"), ("ca", "abc"), ("kitten", "sitting"),
                 ("hello", "hallo"), ("abcd", "badc")]
        for a, b in pairs:
            self.assertLessEqual(damerau_levenshtein(a, b),
                                 levenshtein(a, b))


class TestJaro(unittest.TestCase):
    def test_martha_marhta(self):
        self.assertAlmostEqual(jaro("MARTHA", "MARHTA"), 0.9444, places=3)

    def test_dwayne_duane(self):
        self.assertAlmostEqual(jaro("DWAYNE", "DUANE"), 0.8222, places=3)

    def test_dixon_dicksonx(self):
        self.assertAlmostEqual(jaro("dixon", "dicksonx"), 0.7667, places=3)

    def test_identical(self):
        self.assertEqual(jaro("abc", "abc"), 1.0)
        self.assertEqual(jaro("", ""), 1.0)

    def test_no_match(self):
        self.assertEqual(jaro("abc", "xyz"), 0.0)

    def test_empty_one_side(self):
        self.assertEqual(jaro("", "abc"), 0.0)
        self.assertEqual(jaro("abc", ""), 0.0)

    def test_symmetric(self):
        for a, b in [("MARTHA", "MARHTA"), ("DWAYNE", "DUANE"),
                     ("dixon", "dicksonx"), ("hello", "world")]:
            self.assertAlmostEqual(jaro(a, b), jaro(b, a))

    def test_range(self):
        for a, b in [("a", "b"), ("kitten", "sitting"),
                     ("colour", "color"), ("night", "nacht")]:
            self.assertGreaterEqual(jaro(a, b), 0.0)
            self.assertLessEqual(jaro(a, b), 1.0)


class TestJaroWinkler(unittest.TestCase):
    def test_martha_marhta(self):
        self.assertAlmostEqual(jaro_winkler("MARTHA", "MARHTA"),
                               0.9611, places=3)

    def test_dwayne_duane(self):
        self.assertAlmostEqual(jaro_winkler("DWAYNE", "DUANE"), 0.84,
                               places=2)

    def test_dixon_dicksonx(self):
        self.assertAlmostEqual(jaro_winkler("dixon", "dicksonx"), 0.8133,
                               places=3)

    def test_prefix_boost_beats_jaro(self):
        self.assertGreater(jaro_winkler("MARTHA", "MARHTA"),
                           jaro("MARTHA", "MARHTA"))

    def test_no_boost_when_jaro_low(self):
        # Jaro below the 0.7 boost threshold: Winkler equals Jaro.
        self.assertEqual(jaro_winkler("abc", "xyz"), jaro("abc", "xyz"))

    def test_identical(self):
        self.assertEqual(jaro_winkler("abc", "abc"), 1.0)

    def test_symmetric(self):
        for a, b in [("MARTHA", "MARHTA"), ("DWAYNE", "DUANE")]:
            self.assertAlmostEqual(jaro_winkler(a, b), jaro_winkler(b, a))

    def test_prefix_capped_at_four(self):
        # A longer shared prefix must not push the score past the
        # four-character cap: "abcdefgh" vs "abcdezzz" scores the same
        # as if only the first four characters matched.
        self.assertAlmostEqual(
            jaro_winkler("abcdefgh", "abcdezzz"),
            jaro_winkler("abcdwxyz", "abcdezzz"), places=6)


class TestHamming(unittest.TestCase):
    def test_karolin_kathrin(self):
        self.assertEqual(hamming("karolin", "kathrin"), 3)

    def test_binary_strings(self):
        self.assertEqual(hamming("1011101", "1001001"), 2)

    def test_identical(self):
        self.assertEqual(hamming("abc", "abc"), 0)

    def test_empty(self):
        self.assertEqual(hamming("", ""), 0)

    def test_unequal_length_raises(self):
        with self.assertRaises(ValueError):
            hamming("abc", "ab")


class TestJaccardNgrams(unittest.TestCase):
    def test_ngrams(self):
        self.assertEqual(ngrams("abc", 2), {"ab", "bc"})
        self.assertEqual(ngrams("aaa", 2), {"aa"})

    def test_ngrams_shorter_than_n(self):
        self.assertEqual(ngrams("ab", 5), {"ab"})
        self.assertEqual(ngrams("", 2), set())

    def test_ngrams_bad_n(self):
        with self.assertRaises(ValueError):
            ngrams("abc", 0)

    def test_night_nacht_bigrams(self):
        # night: {ni, ig, gh, ht}; nacht: {na, ac, ch, ht} -> 1/7.
        self.assertAlmostEqual(jaccard_ngrams("night", "nacht", n=2),
                               1 / 7, places=4)

    def test_unigram(self):
        self.assertAlmostEqual(jaccard_ngrams("abc", "abd", n=1), 0.5)

    def test_identical(self):
        self.assertEqual(jaccard_ngrams("abc", "abc"), 1.0)

    def test_empty(self):
        self.assertEqual(jaccard_ngrams("", ""), 1.0)
        self.assertEqual(jaccard_ngrams("", "abc"), 0.0)


class TestNormalizedSimilarity(unittest.TestCase):
    def test_kitten_sitting(self):
        self.assertAlmostEqual(normalized_similarity("kitten", "sitting"),
                               1 - 3 / 7, places=4)

    def test_identical(self):
        self.assertEqual(normalized_similarity("abc", "abc"), 1.0)
        self.assertEqual(normalized_similarity("", ""), 1.0)

    def test_completely_different(self):
        self.assertEqual(normalized_similarity("abc", "xyz"), 0.0)


if __name__ == "__main__":
    unittest.main()
