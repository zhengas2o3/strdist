"""Command-line interface for strdist."""

from __future__ import annotations

import argparse
import json
import sys

from . import __version__
from .metrics import (
    DISTANCE_METRICS,
    SIMILARITY_METRICS,
    align,
    all_distances,
    all_similarities,
    damerau_levenshtein,
    edit_script,
    hamming,
    jaccard_ngrams,
    jaro,
    jaro_winkler,
    levenshtein,
    normalized_similarity,
)
from .soundex import soundex

_DISTANCE_FUNCS = {
    "levenshtein": levenshtein,
    "damerau": damerau_levenshtein,
    "hamming": hamming,
}

_SIMILARITY_FUNCS = {
    "normalized": normalized_similarity,
    "jaro": jaro,
    "jaro_winkler": jaro_winkler,
    "jaccard": jaccard_ngrams,
}


def _fail(message):
    print("strdist: %s" % message, file=sys.stderr)
    return 2


def _print_json(payload):
    print(json.dumps(payload, indent=2, ensure_ascii=False))


def _format_similarity(value):
    return "%.4f" % value


def build_parser():
    parser = argparse.ArgumentParser(
        prog="strdist",
        description="String distance and similarity from the command line.",
    )
    parser.add_argument("--version", action="version",
                        version="strdist %s" % __version__)
    sub = parser.add_subparsers(dest="command", required=True)

    p_dist = sub.add_parser("dist", help="distance metrics between two strings")
    p_dist.add_argument("a", help="first string")
    p_dist.add_argument("b", help="second string")
    p_dist.add_argument("--metric", choices=DISTANCE_METRICS, default=None,
                        help="show only this distance metric (default: all)")
    p_dist.add_argument("--align", action="store_true",
                        help="show the Levenshtein alignment / edit script")
    p_dist.add_argument("--json", action="store_true",
                        help="print machine-readable JSON output")

    p_sim = sub.add_parser("sim", help="similarity scores (0..1) between two strings")
    p_sim.add_argument("a", help="first string")
    p_sim.add_argument("b", help="second string")
    p_sim.add_argument("--metric", choices=SIMILARITY_METRICS, default=None,
                       help="show only this similarity metric (default: all)")
    p_sim.add_argument("--ngram", type=int, default=2, metavar="N",
                       help="n-gram size for jaccard (default: 2)")
    p_sim.add_argument("--json", action="store_true",
                       help="print machine-readable JSON output")

    p_match = sub.add_parser("match", help="rank candidates by similarity to a query")
    p_match.add_argument("query", help="query string")
    p_match.add_argument("candidates", nargs="+",
                         help="candidate strings to rank")
    p_match.add_argument("--metric", choices=SIMILARITY_METRICS,
                         default="jaro_winkler",
                         help="similarity metric (default: jaro_winkler)")
    p_match.add_argument("--ngram", type=int, default=2, metavar="N",
                         help="n-gram size for jaccard (default: 2)")
    p_match.add_argument("--top", type=int, default=None, metavar="N",
                         help="show only the top N candidates")
    p_match.add_argument("--threshold", type=float, default=None, metavar="X",
                         help="drop candidates scoring below X (0..1)")
    p_match.add_argument("--json", action="store_true",
                         help="print machine-readable JSON output")

    p_soundex = sub.add_parser("soundex", help="American Soundex codes")
    p_soundex.add_argument("words", nargs="+", help="words to encode")
    p_soundex.add_argument("--json", action="store_true",
                           help="print machine-readable JSON output")
    return parser


def _cmd_dist(args):
    if args.metric is not None:
        func = _DISTANCE_FUNCS[args.metric]
        try:
            value = func(args.a, args.b)
        except ValueError as exc:
            return _fail(str(exc))
        distances = {args.metric: value}
    else:
        distances = all_distances(args.a, args.b)
    if args.json:
        payload = {"a": args.a, "b": args.b, "distances": distances}
        if args.align:
            payload["alignment"] = align(args.a, args.b)
            payload["edit_script"] = [
                list(op) for op in edit_script(args.a, args.b)]
        _print_json(payload)
        return 0
    for name, value in distances.items():
        if value is None:
            print("%-12s n/a (strings have different lengths)" % name)
        else:
            print("%-12s %d" % (name, value))
    if args.align:
        top, middle, bottom = align(args.a, args.b)
        print()
        print("Alignment (Levenshtein, %d edit%s):"
              % (levenshtein(args.a, args.b),
                 "" if levenshtein(args.a, args.b) == 1 else "s"))
        print(top)
        print(middle)
        print(bottom)
        for op in edit_script(args.a, args.b):
            if op[0] == "match":
                continue
            if op[0] == "substitute":
                print("  substitute %r -> %r" % (op[1], op[2]))
            elif op[0] == "delete":
                print("  delete %r" % op[1])
            else:
                print("  insert %r" % op[1])
    return 0


def _cmd_sim(args):
    if args.ngram < 1:
        return _fail("--ngram must be at least 1")
    if args.metric is not None:
        func = _SIMILARITY_FUNCS[args.metric]
        if args.metric == "jaccard":
            value = func(args.a, args.b, n=args.ngram)
        else:
            value = func(args.a, args.b)
        similarities = {args.metric: value}
    else:
        similarities = all_similarities(args.a, args.b, ngram_n=args.ngram)
    if args.json:
        _print_json({"a": args.a, "b": args.b,
                     "similarities": similarities})
        return 0
    for name, value in similarities.items():
        print("%-12s %s" % (name, _format_similarity(value)))
    return 0


def _cmd_match(args):
    if args.ngram < 1:
        return _fail("--ngram must be at least 1")
    if args.top is not None and args.top < 1:
        return _fail("--top must be at least 1")
    if args.threshold is not None and not 0.0 <= args.threshold <= 1.0:
        return _fail("--threshold must be between 0 and 1")
    func = _SIMILARITY_FUNCS[args.metric]
    scored = []
    for candidate in args.candidates:
        if args.metric == "jaccard":
            score = func(args.query, candidate, n=args.ngram)
        else:
            score = func(args.query, candidate)
        scored.append((candidate, score))
    # Best first; ties broken alphabetically so output is deterministic.
    scored.sort(key=lambda item: (-item[1], item[0]))
    if args.threshold is not None:
        scored = [item for item in scored if item[1] >= args.threshold]
    if args.top is not None:
        scored = scored[:args.top]
    if args.json:
        _print_json({
            "query": args.query,
            "metric": args.metric,
            "results": [{"candidate": c, "score": round(s, 4)}
                        for c, s in scored],
        })
        return 0
    if not scored:
        print("no candidates above the threshold")
        return 0
    width = max(len(c) for c, _ in scored)
    for candidate, score in scored:
        print("%-*s  %s" % (width, candidate, _format_similarity(score)))
    return 0


def _cmd_soundex(args):
    codes = {}
    for word in args.words:
        try:
            codes[word] = soundex(word)
        except ValueError as exc:
            return _fail(str(exc))
    if args.json:
        _print_json(codes)
        return 0
    width = max(len(w) for w in args.words)
    for word in args.words:
        print("%-*s  %s" % (width, word, codes[word]))
    # Point out words that sound alike when more than one was given.
    groups = {}
    for word, code in codes.items():
        groups.setdefault(code, []).append(word)
    collisions = [words for words in groups.values() if len(words) > 1]
    if len(args.words) > 1 and collisions:
        print()
        for words in collisions:
            print("sound alike: %s" % ", ".join(words))
    return 0


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "dist":
        return _cmd_dist(args)
    if args.command == "sim":
        return _cmd_sim(args)
    if args.command == "match":
        return _cmd_match(args)
    if args.command == "soundex":
        return _cmd_soundex(args)
    parser.error("unknown command")  # pragma: no cover
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
