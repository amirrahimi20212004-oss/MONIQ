"""Paired comparisons over independent units (sequences or recording sessions).

Frames inside one video are correlated, so the resampling unit is always a
whole sequence or session. Ratio metrics are recomputed from resampled unit
totals (numerator and denominator), never averaged per frame.
"""

from __future__ import annotations

import random
from typing import Mapping

from .errors import ScoringError

MIN_UNITS = 2
WARN_UNITS = 10


def paired_bootstrap(
    a: Mapping[str, tuple[float, float]],
    b: Mapping[str, tuple[float, float]],
    *,
    seed: int,
    resamples: int = 10000,
    confidence: float = 0.95,
) -> dict:
    """Difference (b - a) in a ratio metric sum(num)/sum(den) over units.

    `a` and `b` map unit id -> (numerator, denominator) for the same inputs.
    """
    if set(a) != set(b):
        raise ScoringError("paired comparison needs identical units in both conditions")
    units = sorted(a)
    if len(units) < MIN_UNITS:
        raise ScoringError(f"need at least {MIN_UNITS} independent units, got {len(units)}")
    for u in units:
        for side in (a[u], b[u]):
            if side[1] < 0 or side[0] < 0:
                raise ScoringError(f"unit {u}: negative counts")

    def ratio(sample: list[str], table) -> float:
        den = sum(table[u][1] for u in sample)
        if den == 0:
            raise ScoringError("resample with zero denominator")
        return sum(table[u][0] for u in sample) / den

    observed = ratio(units, b) - ratio(units, a)
    rng = random.Random(seed)
    diffs = []
    for _ in range(resamples):
        sample = [units[rng.randrange(len(units))] for _ in units]
        diffs.append(ratio(sample, b) - ratio(sample, a))
    diffs.sort()
    lo_index = int((1 - confidence) / 2 * resamples)
    hi_index = min(resamples - 1, int((1 + confidence) / 2 * resamples))
    return {
        "units": len(units),
        "unit_type_note": "independent sequences or sessions; frames are never resampled individually",
        "observed_difference": observed,
        "ci": [diffs[lo_index], diffs[hi_index]],
        "confidence": confidence,
        "resamples": resamples,
        "seed": seed,
        "excludes_zero": diffs[lo_index] > 0 or diffs[hi_index] < 0,
        "warning": None if len(units) >= WARN_UNITS else f"only {len(units)} units: interval is unreliable",
    }
