"""American Soundex phonetic encoding.

Soundex maps a word to a four-character code — one letter followed by
three digits — so that words that sound alike share a code. It was
designed for surnames in census records and is still a handy first
pass for name matching and deduplication.

Rules (American Soundex, as used by the U.S. National Archives):

1. Keep the first letter of the word.
2. Drop A, E, I, O, U, Y, H and W, except that H and W do not break
   the adjacency of two letters with the same code, while vowels do.
3. Replace consonants with digits: B, F, P, V → 1; C, G, J, K, Q, S,
   X, Z → 2; D, T → 3; L → 4; M, N → 5; R → 6.
4. Adjacent letters (or letters separated only by H or W) with the
   same code are coded once.
5. Pad with zeros or truncate to exactly three digits.
"""

from __future__ import annotations

__all__ = ["soundex", "same_soundex"]

_CODES = {
    "B": "1", "F": "1", "P": "1", "V": "1",
    "C": "2", "G": "2", "J": "2", "K": "2",
    "Q": "2", "S": "2", "X": "2", "Z": "2",
    "D": "3", "T": "3",
    "L": "4",
    "M": "5", "N": "5",
    "R": "6",
}

_VOWELS = set("AEIOUY")
_HW = set("HW")


def soundex(word: str) -> str:
    """American Soundex code for ``word`` (e.g. ``"Robert"`` → ``"R163"``).

    Only ASCII letters are considered; other characters are ignored.
    Raises :class:`ValueError` when the word contains no letters.
    """
    letters = [ch for ch in word.upper() if "A" <= ch <= "Z"]
    if not letters:
        raise ValueError("soundex needs at least one letter: %r" % word)
    first = letters[0]
    # The first letter's code counts as the "previous" code, so a
    # second letter with the same code is not coded twice.
    previous = _CODES.get(first)
    digits = []
    for ch in letters[1:]:
        if ch in _HW:
            # H and W are ignored and do not break adjacency.
            continue
        if ch in _VOWELS:
            # A vowel breaks the run of equal codes.
            previous = None
            continue
        code = _CODES[ch]
        if code == previous:
            continue
        digits.append(code)
        previous = code
    return (first + "".join(digits) + "000")[:4]


def same_soundex(a: str, b: str) -> bool:
    """True when ``a`` and ``b`` share a Soundex code."""
    return soundex(a) == soundex(b)
