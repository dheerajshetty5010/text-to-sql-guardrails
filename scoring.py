"""Decides whether a query's result matches the reference result."""
from collections import Counter
from itertools import permutations

MAX_EXTRA_COLUMNS = 2


def _clean(value):
    if isinstance(value, (int, float)):
        return round(float(value), 2) + 0.0
    return value


def same_result(expected, actual, ordered: bool = False) -> bool:
    """Compares values, not SQL text. Column names and column order don't matter, and up to two
    extra columns are fine. Row order matters only when the question asks for an order."""
    want = [tuple(map(_clean, r)) for r in expected.rows]
    got = [tuple(map(_clean, r)) for r in actual.rows]
    if expected.truncated or actual.truncated or len(want) != len(got):
        return False
    width, have = len(expected.columns), len(actual.columns)
    if not width <= have <= width + MAX_EXTRA_COLUMNS:
        return False
    for cols in permutations(range(have), width):
        picked = [tuple(r[c] for c in cols) for r in got]
        if picked == want if ordered else Counter(picked) == Counter(want):
            return True
    return False
