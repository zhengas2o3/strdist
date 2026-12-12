"""CLI smoke tests: drive main() with argv and check real output."""

import io
import json
import subprocess
import sys
import unittest
from contextlib import redirect_stdout

from strdist.cli import main


class CliTestCase(unittest.TestCase):
    def _run(self, argv):
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = main(argv)
        return code, buf.getvalue()


class TestDistCli(CliTestCase):
    def test_dist_all(self):
        code, out = self._run(["dist", "kitten", "sitting"])
        self.assertEqual(code, 0)
        self.assertIn("levenshtein  3", out)
        self.assertIn("damerau      3", out)
        self.assertIn("hamming", out)  # different lengths -> n/a line

    def test_dist_single_metric(self):
        code, out = self._run(["dist", "kitten", "sitting",
                               "--metric", "levenshtein"])
        self.assertEqual(code, 0)
        self.assertIn("levenshtein  3", out)
        self.assertNotIn("damerau", out)

    def test_dist_hamming_equal_length(self):
        code, out = self._run(["dist", "karolin", "kathrin",
                               "--metric", "hamming"])
        self.assertEqual(code, 0)
        self.assertIn("hamming      3", out)

    def test_dist_hamming_unequal_length_fails(self):
        code, out = self._run(["dist", "abc", "ab",
                               "--metric", "hamming"])
        self.assertEqual(code, 2)

    def test_dist_align(self):
        code, out = self._run(["dist", "cat", "cut", "--align"])
        self.assertEqual(code, 0)
        self.assertIn("cat", out)
        self.assertIn("|*|", out)
        self.assertIn("substitute 'a' -> 'u'", out)

    def test_dist_json(self):
        code, out = self._run(["dist", "kitten", "sitting", "--json"])
        self.assertEqual(code, 0)
        payload = json.loads(out)
        self.assertEqual(payload["distances"]["levenshtein"], 3)
        self.assertIsNone(payload["distances"]["hamming"])


class TestSimCli(CliTestCase):
    def test_sim_all(self):
        code, out = self._run(["sim", "MARTHA", "MARHTA"])
        self.assertEqual(code, 0)
        self.assertIn("jaro         0.9444", out)
        self.assertIn("jaro_winkler 0.9611", out)

    def test_sim_single_metric(self):
        code, out = self._run(["sim", "DWAYNE", "DUANE",
                               "--metric", "jaro_winkler"])
        self.assertEqual(code, 0)
        self.assertIn("0.8400", out)

    def test_sim_json(self):
        code, out = self._run(["sim", "kitten", "sitting", "--json"])
        self.assertEqual(code, 0)
        payload = json.loads(out)
        self.assertAlmostEqual(payload["similarities"]["jaro_winkler"],
                               0.7460, places=3)


class TestMatchCli(CliTestCase):
    def test_match_ranks_best_first(self):
        code, out = self._run(["match", "color", "colour", "colur",
                               "collar"])
        self.assertEqual(code, 0)
        lines = [line for line in out.splitlines() if line.strip()]
        # jaro-winkler: colour 0.9667, colur 0.9067, collar 0.8756.
        self.assertTrue(lines[0].startswith("colour"))
        self.assertTrue(lines[1].startswith("colur"))
        self.assertTrue(lines[2].startswith("collar"))

    def test_match_top(self):
        code, out = self._run(["match", "color", "colour", "colur",
                               "collar", "--top", "1"])
        self.assertEqual(code, 0)
        self.assertEqual(len(out.splitlines()), 1)
        self.assertIn("colour", out)

    def test_match_threshold(self):
        code, out = self._run(["match", "color", "colour", "collar",
                               "--threshold", "0.965"])
        self.assertEqual(code, 0)
        self.assertIn("colour", out)
        self.assertNotIn("collar", out)

    def test_match_json(self):
        code, out = self._run(["match", "color", "colour", "collar",
                               "--json"])
        self.assertEqual(code, 0)
        payload = json.loads(out)
        self.assertEqual(payload["results"][0]["candidate"], "colour")

    def test_match_bad_threshold(self):
        code, out = self._run(["match", "color", "colour",
                               "--threshold", "1.5"])
        self.assertEqual(code, 2)


class TestSoundexCli(CliTestCase):
    def test_soundex_words(self):
        code, out = self._run(["soundex", "Robert", "Rupert", "Ashcraft"])
        self.assertEqual(code, 0)
        self.assertIn("Robert", out)
        self.assertIn("R163", out)
        self.assertIn("A261", out)
        self.assertIn("sound alike: Robert, Rupert", out)

    def test_soundex_json(self):
        code, out = self._run(["soundex", "Robert", "--json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out), {"Robert": "R163"})

    def test_soundex_no_letters_fails(self):
        code, out = self._run(["soundex", "123"])
        self.assertEqual(code, 2)


class TestModuleEntryPoint(unittest.TestCase):
    def test_python_m_strdist(self):
        proc = subprocess.run(
            [sys.executable, "-m", "strdist", "dist", "kitten", "sitting"],
            capture_output=True, text=True, cwd=".")
        self.assertEqual(proc.returncode, 0)
        self.assertIn("levenshtein  3", proc.stdout)


if __name__ == "__main__":
    unittest.main()
