"""Optimal assignment via the installed `lap` solver, plus an exhaustive oracle.

`maximise` is the production path. `brute_force_maximise` enumerates every
partial one-to-one assignment and exists only to verify `maximise` in tests.
"""

from __future__ import annotations

import itertools

import lap
import numpy as np

from .errors import ScoringError


def maximise(score: np.ndarray) -> tuple[list[tuple[int, int]], float]:
    """Pairs (row, col) maximising the total score; only positive pairs kept.

    Rows and columns may stay unassigned. Pairs with score <= 0 are never
    returned, so callers encode "not allowed" as 0.
    """
    score = np.asarray(score, dtype=np.float64)
    if score.ndim != 2:
        raise ScoringError("score matrix must be 2-D")
    if not np.all(np.isfinite(score)):
        raise ScoringError("score matrix contains non-finite values")
    rows, cols = score.shape
    if rows == 0 or cols == 0:
        return [], 0.0
    clipped = np.where(score > 0, score, 0.0)
    # Square padding with zero-score dummies lets any row or column go unused.
    size = rows + cols
    cost = np.zeros((size, size), dtype=np.float64)
    cost[:rows, :cols] = -clipped
    _, row_to_col, _ = lap.lapjv(cost, extend_cost=False)
    pairs = [
        (r, int(c)) for r, c in enumerate(row_to_col[:rows])
        if 0 <= c < cols and clipped[r, c] > 0
    ]
    return pairs, float(sum(clipped[r, c] for r, c in pairs))


def brute_force_maximise(score: np.ndarray) -> float:
    """Exact optimum by enumeration. Test oracle only: exponential cost."""
    score = np.asarray(score, dtype=np.float64)
    rows, cols = score.shape
    if rows > 7 or cols > 7:
        raise ScoringError("brute force limited to 7x7")
    best = 0.0
    for k in range(0, min(rows, cols) + 1):
        for chosen_rows in itertools.combinations(range(rows), k):
            for chosen_cols in itertools.permutations(range(cols), k):
                total = sum(max(0.0, score[r, c]) for r, c in zip(chosen_rows, chosen_cols))
                best = max(best, total)
    return best
