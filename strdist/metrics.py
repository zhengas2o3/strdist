"""String distance and similarity metrics.

All functions are pure Python standard library, operate on plain
``str`` values, and treat inputs as sequences of Unicode code points.

Distance metrics (lower is more similar):

- :func:`levenshtein` — classic edit distance (insert/delete/substitute).
- :func:`damerau_levenshtein` — optimal string alignment distance:
  Levenshtein plus one adjacent transposition per pair of characters.

Similarity metrics (0.0 to 1.0, higher is more similar):

- :func:`jaro` and :func:`jaro_winkler` — Jaro and Jaro-Winkler
  similarities, the workhorses of record linkage and deduplication.
- :func:`jaccard_ngrams` — Jaccard similarity over character n-gram sets.
- :func:`normalized_similarity` — ``1 - levenshtein / max(len(a), len(b))``.
"""

from __future__ import annotations

__all__ = [
    "levenshtein",
    "levenshtein_table",
    "edit_script",
    "align",
    "damerau_levenshtein",
    "jaro",
    "jaro_winkler",
    "hamming",
    "jaccard_ngrams",
    "ngrams",
    "normalized_similarity",
    "DISTANCE_METRICS",
    "SIMILARITY_METRICS",
]


def levenshtein(a: str, b: str) -> int:
    """Levenshtein edit distance between ``a`` and ``b``.

    The minimum number of single-character insertions, deletions and
    substitutions needed to turn ``a`` into ``b``. Runs in O(len(a) *
    len(b)) time and O(min(len(a), len(b))) space.
    """
    if a == b:
        return 0
    if not a:
        return len(b)
    if not b:
        return len(a)
    # Keep the shorter string on the inner loop.
    if len(a) < len(b):
        a, b = b, a
    previous = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        current = [i]
        for j, cb in enumerate(b, 1):
            cost = 0 if ca == cb else 1
            current.append(min(
                previous[j] + 1,        # deletion
                current[j - 1] + 1,     # insertion
                previous[j - 1] + cost,  # substitution / match
            ))
        previous = current
    return previous[-1]


def levenshtein_table(a: str, b: str):
    """Full dynamic-programming table for :func:`levenshtein`.

    ``table[i][j]`` is the distance between ``a[:i]`` and ``b[:j]``.
    Used by :func:`edit_script` to reconstruct an alignment.
    """
    table = [[0] * (len(b) + 1) for _ in range(len(a) + 1)]
    for i in range(len(a) + 1):
        table[i][0] = i
    for j in range(len(b) + 1):
        table[0][j] = j
    for i in range(1, len(a) + 1):
        for j in range(1, len(b) + 1):
            cost = 0 if a[i - 1] == b[j - 1] else 1
            table[i][j] = min(
                table[i - 1][j] + 1,
                table[i][j - 1] + 1,
                table[i - 1][j - 1] + cost,
            )
    return table


def edit_script(a: str, b: str):
    """One minimal edit script turning ``a`` into ``b``.

    Returns a list of operations, each a tuple whose first element is
    one of ``"match"``, ``"substitute"``, ``"delete"`` or ``"insert"``:

    - ``("match", ch)`` — ``ch`` is kept unchanged.
    - ``("substitute", old, new)`` — ``old`` is replaced by ``new``.
    - ``("delete", ch)`` — ``ch`` is removed from ``a``.
    - ``("insert", ch)`` — ``ch`` is added from ``b``.

    The number of non-match operations equals
    :func:`levenshtein(a, b)`. When several minimal scripts exist the
    one returned is deterministic: matches and substitutions are
    preferred over deletions, which are preferred over insertions.
    """
    table = levenshtein_table(a, b)
    ops = []
    i, j = len(a), len(b)
    while i > 0 or j > 0:
        if i > 0 and j > 0:
            cost = 0 if a[i - 1] == b[j - 1] else 1
            if table[i][j] == table[i - 1][j - 1] + cost:
                if cost == 0:
                    ops.append(("match", a[i - 1]))
                else:
                    ops.append(("substitute", a[i - 1], b[j - 1]))
                i -= 1
                j -= 1
                continue
        if i > 0 and table[i][j] == table[i - 1][j] + 1:
            ops.append(("delete", a[i - 1]))
            i -= 1
            continue
        # Remaining case: insertion (j > 0 is guaranteed here).
        ops.append(("insert", b[j - 1]))
        j -= 1
    ops.reverse()
    return ops


def align(a: str, b: str):
    """Aligned pair of strings for a minimal Levenshtein edit script.

    Returns ``(top, middle, bottom)`` where ``top`` is ``a`` with gaps,
    ``bottom`` is ``b`` with gaps and ``middle`` marks matches (``|``),
    substitutions (``*``) and gaps (`` ``). Gaps are rendered as ``-``.
    """
    top, middle, bottom = [], [], []
    for op in edit_script(a, b):
        if op[0] == "match":
            top.append(op[1])
            middle.append("|")
            bottom.append(op[1])
        elif op[0] == "substitute":
            top.append(op[1])
            middle.append("*")
            bottom.append(op[2])
        elif op[0] == "delete":
            top.append(op[1])
            middle.append(" ")
            bottom.append("-")
        else:  # insert
            top.append("-")
            middle.append(" ")
            bottom.append(op[1])
    return "".join(top), "".join(middle), "".join(bottom)


def damerau_levenshtein(a: str, b: str) -> int:
    """Optimal string alignment (restricted Damerau-Levenshtein) distance.

    Like :func:`levenshtein`, but an adjacent transposition counts as a
    single edit. "Restricted" means each substring is edited at most
    once, which is the variant implemented by most libraries and is
    enough for typo correction and fuzzy matching.
    """
    if a == b:
        return 0
    if not a:
        return len(b)
    if not b:
        return len(a)
    m, n = len(a), len(b)
    table = [[0] * (n + 1) for _ in range(m + 1)]
    for i in range(m + 1):
        table[i][0] = i
    for j in range(n + 1):
        table[0][j] = j
    for i in range(1, m + 1):
        for j in range(1, n + 1):
            cost = 0 if a[i - 1] == b[j - 1] else 1
            best = min(
                table[i - 1][j] + 1,
                table[i][j - 1] + 1,
                table[i - 1][j - 1] + cost,
            )
            if (i > 1 and j > 1 and a[i - 1] == b[j - 2]
                    and a[i - 2] == b[j - 1]):
                best = min(best, table[i - 2][j - 2] + 1)
            table[i][j] = best
    return table[m][n]


def _jaro_matches(a: str, b: str):
    """Matching characters for Jaro, in order of appearance.

    Returns ``(matches_a, matches_b, m)`` where ``matches_a`` is the
    list of characters of ``a`` that match a character of ``b`` within
    the match window, ``matches_b`` the same for ``b``, and ``m`` the
    number of matches. Two characters match when they are equal and
    their positions differ by at most ``max(len(a), len(b)) // 2 - 1``.
    """
    len_a, len_b = len(a), len(b)
    if len_a == 0 or len_b == 0:
        return [], [], 0
    window = max(len_a, len_b) // 2 - 1
    window = max(window, 0)
    used_b = [False] * len_b
    matches_a = []
    for i, ca in enumerate(a):
        lo = max(0, i - window)
        hi = min(len_b, i + window + 1)
        for j in range(lo, hi):
            if not used_b[j] and b[j] == ca:
                used_b[j] = True
                matches_a.append(ca)
                break
    matches_b = [b[j] for j in range(len_b) if used_b[j]]
    return matches_a, matches_b, len(matches_a)


def jaro(a: str, b: str) -> float:
    """Jaro similarity between ``a`` and ``b``, in [0.0, 1.0].

    1.0 means the strings are identical (including two empty strings);
    0.0 means no character of one appears within the match window of
    the other. Symmetric: ``jaro(a, b) == jaro(b, a)``.
    """
    if a == b:
        return 1.0
    if not a or not b:
        return 0.0
    matches_a, matches_b, m = _jaro_matches(a, b)
    if m == 0:
        return 0.0
    transpositions = sum(1 for x, y in zip(matches_a, matches_b)
                         if x != y) // 2
    return (m / len(a) + m / len(b) + (m - transpositions) / m) / 3.0


def jaro_winkler(a: str, b: str, prefix_scale: float = 0.1) -> float:
    """Jaro-Winkler similarity between ``a`` and ``b``, in [0.0, 1.0].

    Jaro similarity boosted by the length of the common prefix (up to
    4 characters), so strings that share a beginning score higher than
    strings that only share a middle or an end. The boost is applied
    only when the Jaro similarity exceeds 0.7, following Winkler's
    original definition.
    """
    score = jaro(a, b)
    if score <= 0.7:
        return score
    prefix = 0
    for ca, cb in zip(a, b):
        if ca == cb and prefix < 4:
            prefix += 1
        else:
            break
    return score + prefix * prefix_scale * (1.0 - score)


def hamming(a: str, b: str) -> int:
    """Hamming distance between two equal-length strings.

    The number of positions at which the strings differ. Raises
    :class:`ValueError` when the lengths differ.
    """
    if len(a) != len(b):
        raise ValueError(
            "hamming distance requires equal-length strings: "
            "got lengths %d and %d" % (len(a), len(b)))
    return sum(1 for ca, cb in zip(a, b) if ca != cb)


def ngrams(s: str, n: int = 2):
    """Set of character n-grams of ``s``.

    A string shorter than ``n`` contributes the whole string as its
    single n-gram (so short strings still compare meaningfully); the
    empty string contributes no n-grams.
    """
    if n < 1:
        raise ValueError("n must be at least 1, got %d" % n)
    if not s:
        return set()
    if len(s) < n:
        return {s}
    return {s[i:i + n] for i in range(len(s) - n + 1)}


def jaccard_ngrams(a: str, b: str, n: int = 2) -> float:
    """Jaccard similarity over character n-gram sets, in [0.0, 1.0].

    ``|A ∩ B| / |A ∪ B|`` where A and B are the n-gram sets of ``a``
    and ``b``. Two empty strings score 1.0; an empty string against a
    non-empty one scores 0.0.
    """
    set_a, set_b = ngrams(a, n), ngrams(b, n)
    if not set_a and not set_b:
        return 1.0
    union = set_a | set_b
    if not union:
        return 1.0
    return len(set_a & set_b) / len(union)


def normalized_similarity(a: str, b: str) -> float:
    """Normalized Levenshtein similarity, in [0.0, 1.0].

    ``1 - levenshtein(a, b) / max(len(a), len(b))``. Two empty strings
    score 1.0.
    """
    if a == b:
        return 1.0
    longest = max(len(a), len(b))
    if longest == 0:
        return 1.0
    return 1.0 - levenshtein(a, b) / longest


DISTANCE_METRICS = ("levenshtein", "damerau", "hamming")
SIMILARITY_METRICS = ("normalized", "jaro", "jaro_winkler", "jaccard")


def all_distances(a: str, b: str, ngram_n: int = 2):
    """All distance metrics for ``a`` and ``b`` as a dict.

    ``hamming`` is included only when the strings have equal length;
    otherwise its value is ``None``.
    """
    result = {
        "levenshtein": levenshtein(a, b),
        "damerau": damerau_levenshtein(a, b),
        "hamming": hamming(a, b) if len(a) == len(b) else None,
    }
    return result


def all_similarities(a: str, b: str, ngram_n: int = 2):
    """All similarity metrics for ``a`` and ``b`` as a dict."""
    return {
        "normalized": normalized_similarity(a, b),
        "jaro": jaro(a, b),
        "jaro_winkler": jaro_winkler(a, b),
        "jaccard": jaccard_ngrams(a, b, n=ngram_n),
    }
