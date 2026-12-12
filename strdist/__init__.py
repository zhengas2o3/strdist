"""strdist: string distance and similarity from the command line."""

from .metrics import (
    DISTANCE_METRICS,
    SIMILARITY_METRICS,
    align,
    damerau_levenshtein,
    edit_script,
    hamming,
    jaccard_ngrams,
    jaro,
    jaro_winkler,
    levenshtein,
    ngrams,
    normalized_similarity,
)
from .soundex import same_soundex, soundex

__version__ = "0.1.0"

__all__ = [
    "__version__",
    "DISTANCE_METRICS",
    "SIMILARITY_METRICS",
    "align",
    "damerau_levenshtein",
    "edit_script",
    "hamming",
    "jaccard_ngrams",
    "jaro",
    "jaro_winkler",
    "levenshtein",
    "ngrams",
    "normalized_similarity",
    "same_soundex",
    "soundex",
]
