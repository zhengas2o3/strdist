# strdist

[![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Tests](https://img.shields.io/badge/tests-92%20passing-brightgreen.svg)](#testing)
[![No dependencies](https://img.shields.io/badge/dependencies-none-brightgreen.svg)](#installation)

A small, dependency-free command-line tool for string distance and
similarity. Compare two strings with Levenshtein, Damerau-Levenshtein,
Jaro, Jaro-Winkler, Hamming and character n-gram Jaccard; rank
candidates against a query for fuzzy matching; or encode names with
American Soundex. It is useful for typo-tolerant search, record
linkage and deduplication, spelling suggestions, and quick "how close
are these two strings?" checks.

## Features

- **Seven metrics**: Levenshtein distance (with an edit script and
  alignment view), Damerau-Levenshtein (optimal string alignment),
  Jaro similarity, Jaro-Winkler similarity, Hamming distance,
  Jaccard similarity over character n-grams, and normalized
  Levenshtein similarity.
- **American Soundex**: phonetic encoding, so `Robert` and `Rupert`
  both come out as `R163`.
- **Four subcommands**: `dist`, `sim`, `match`, `soundex`.
- **Fuzzy matching**: rank candidates by similarity, with `--top`
  and `--threshold` to cut the list down.
- **JSON output**: `--json` on every subcommand for scripting.
- **Zero dependencies**: pure Python 3.9+ standard library.

## Installation

```bash
pip install .
```

Or, to keep it isolated:

```bash
pipx install .
```

No third-party packages are required. Clone the repository and run the
tests with:

```bash
python3 -m unittest discover -s tests
```

## Quickstart

```bash
$ python3 -m strdist dist kitten sitting
levenshtein  3
damerau      3
hamming      n/a (strings have different lengths)

$ python3 -m strdist sim MARTHA MARHTA
normalized   0.6667
jaro         0.9444
jaro_winkler 0.9611
jaccard      0.2500

$ python3 -m strdist match color colour colur collar
colour  0.9667
colur   0.9067
collar  0.8756

$ python3 -m strdist soundex Robert Rupert Ashcraft
Robert    R163
Rupert    R163
Ashcraft  A261

sound alike: Robert, Rupert
```

`kitten` → `sitting` is the textbook Levenshtein example (3 edits:
substitute `k` → `s`, substitute `e` → `i`, insert `g`), and
`MARTHA` / `MARHTA` is the classic Jaro-Winkler example (0.9611).
`match` ranks `colour` above `colur` above `collar`, which is the
ordering you would expect for the query `color`.

## Usage

### `dist` — distance metrics between two strings

```bash
python3 -m strdist dist kitten sitting
```

```
levenshtein  3
damerau      3
hamming      n/a (strings have different lengths)
```

Options: `--metric {levenshtein,damerau,hamming}` to show only one
metric, `--align` to show the Levenshtein alignment and edit script,
`--json` for machine-readable output.

```bash
$ python3 -m strdist dist flaw lawn --align
levenshtein  2
damerau      2
hamming      4

Alignment (Levenshtein, 2 edits):
flaw-
 |||
-lawn
  delete 'f'
  insert 'n'
```

Hamming distance needs equal-length strings and exits with an error
otherwise; it is reported as `n/a` when all metrics are shown for
unequal-length strings.

### `sim` — similarity scores (0..1) between two strings

```bash
python3 -m strdist sim DWAYNE DUANE
```

```
normalized   0.6667
jaro         0.8222
jaro_winkler 0.8400
jaccard      0.1250
```

Options: `--metric {normalized,jaro,jaro_winkler,jaccard}`,
`--ngram N` for the Jaccard n-gram size (default: 2), `--json`.

### `match` — rank candidates by similarity to a query

```bash
python3 -m strdist match color colour colur collar --top 2
```

```
colour  0.9667
colur   0.9067
```

Options: `--metric {normalized,jaro,jaro_winkler,jaccard}` (default:
`jaro_winkler`), `--ngram N`, `--top N`, `--threshold X` (drop
candidates scoring below X), `--json`. Ties are broken alphabetically
so the output is deterministic.

### `soundex` — American Soundex codes

```bash
python3 -m strdist soundex Jackson Pfister Tymczak
```

```
Jackson   J250
Pfister   P236
Tymczak   T522
```

Words that share a code are called out with a `sound alike:` line.
Add `--json` for a `{"word": "code"}` mapping.

## How the metrics work

| Metric | Range | What it measures |
| ------ | ----- | ---------------- |
| `levenshtein` | 0..∞ | Fewest insertions, deletions and substitutions to turn one string into the other. |
| `damerau` | 0..∞ | Levenshtein plus one adjacent transposition per edit (`ab` → `ba` costs 1, not 2). |
| `hamming` | 0..∞ | Positions at which two equal-length strings differ. |
| `normalized` | 0..1 | `1 - levenshtein / max(len(a), len(b))`. |
| `jaro` | 0..1 | Matching characters within a sliding window, penalized by transpositions. |
| `jaro_winkler` | 0..1 | Jaro boosted by the shared prefix (up to 4 characters), applied when Jaro exceeds 0.7. |
| `jaccard` | 0..1 | Overlap of the two strings' character n-gram sets (`\|A ∩ B\| / \|A ∪ B\|`). |

**Jaro-Winkler caveat.** The prefix boost rewards strings that
*start* alike, so it is the best default for names and search queries
but a poor choice when the shared part is at the end — use `jaro` or
`jaccard` there.

**Damerau-Levenshtein caveat.** This is the *optimal string
alignment* (restricted) variant: each substring is edited at most
once, so a transposition cannot be combined with an insertion in the
same pass (`ca` → `abc` costs 3, not the unrestricted distance 2).
For typo correction and fuzzy matching this is the variant most
libraries implement.

**Soundex caveat.** Soundex is coarse by design — it was built for
surname lookup in census records. It is a good first pass for name
matching, but always confirm candidates with a finer metric such as
Jaro-Winkler.

## Project structure

```
strdist/
├── strdist/
│   ├── __init__.py      # public API: levenshtein, jaro, soundex, ...
│   ├── __main__.py      # `python -m strdist`
│   ├── cli.py           # argparse CLI (dist/sim/match/soundex)
│   ├── metrics.py       # Levenshtein, Damerau, Jaro, Hamming, Jaccard
│   └── soundex.py       # American Soundex encoding
├── tests/
│   ├── test_metrics.py  # hand-checked reference values per metric
│   ├── test_soundex.py  # textbook Soundex examples
│   └── test_cli.py      # CLI smoke tests incl. `python -m strdist`
├── LICENSE
├── README.md
└── pyproject.toml
```

## Testing

```bash
python3 -m unittest discover -s tests
```

92 tests, all passing. They include hand-checked reference values for
every metric (e.g. Levenshtein("kitten", "sitting") = 3,
Hamming("karolin", "kathrin") = 3, Jaro("MARTHA", "MARHTA") ≈ 0.944,
Jaro-Winkler("DWAYNE", "DUANE") ≈ 0.84, Soundex("Ashcraft") = "A261"),
symmetry and identity properties (sim(x, x) = 1, dist(a, b) =
dist(b, a)), edit-script reconstruction (applying the script to `a`
yields `b`), the triangle inequality for Levenshtein, Soundex edge
cases (H/W do not break code runs, vowels do), and CLI smoke tests
including ranking order, `--top` / `--threshold`, JSON output and
error exits.

## Roadmap

- True (unrestricted) Damerau-Levenshtein as an opt-in metric.
- More similarities: Sørensen-Dice, cosine over n-grams, longest
  common subsequence.
- Batch mode: score a query against a file of candidates, one per line.
- Unicode normalization option (`--normalize`) for accented input.
- A `diff` view showing the alignment with colour when output is a TTY.

## License

MIT — see [LICENSE](LICENSE).
