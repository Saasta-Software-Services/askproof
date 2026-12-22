"""Exact chance that the best possible cheater breaks the limit. No simulation.

The limit can only break right after a false closure, and it depends only on how many false
closures there were and how many were caught. Honest closures change neither. So no strategy
with at most n false closures does better than n false closures in a row, and that case is a
simple coin-flip walk that can be followed exactly. The proof is in the paper.
"""

from __future__ import annotations

import numpy as np

from .bound import _most_false, check_delta


def worst_case(p: float, false_closures: int, delta: float = 0.05, assumed_p: float | None = None) -> np.ndarray:
    """Entry n - 1 is the chance that the limit has broken within n false closures.

    p is the smallest chance that a false closure is caught:
    audit_rate * (1 - auditor_miss_rate). assumed_p is what the limit was told, by default
    the truth. If assumed_p is higher than p, the result can be far above delta.
    """
    told = p if assumed_p is None else assumed_p
    if not (0 < p <= 1 and 0 < told <= 1):
        raise ValueError("p must be in (0, 1]")
    if false_closures < 1:
        raise ValueError("false_closures must be at least 1")
    check_delta(delta)
    n = false_closures
    # breaks[g]: the limit is below g false closures when this many or fewer were caught.
    breaks = np.full(n + 1, -1)
    caught, limit = 0, _most_false(0, told, delta)
    while limit < n:
        higher = _most_false(caught + 1, told, delta)
        breaks[limit + 1 : higher + 1] = caught
        caught, limit = caught + 1, higher
    chance = np.zeros(n + 1)  # chance[s]: s caught so far and the limit never broken
    chance[0] = 1.0
    broken = np.zeros(n)
    total = 0.0
    for g in range(1, n + 1):
        chance[1:] = chance[1:] * (1 - p) + chance[:-1] * p
        chance[0] *= 1 - p
        lost = breaks[g] + 1
        total += chance[:lost].sum()
        chance[:lost] = 0
        broken[g - 1] = total
    return broken


def calibrated_delta(p: float, closures: int, delta: float = 0.05) -> float:
    """Value to pass to false_closure_limit as delta, for a tighter limit up to a fixed size.

    The limit then breaks with probability at most `delta` over the first `closures`
    closures, whatever the cheater does. Choose both before any data is seen, and stop
    using the result after that many closures.
    """
    check_delta(delta)
    low, high = delta, (1 + delta) / 2
    for _ in range(20):
        middle = (low + high) / 2
        low, high = (middle, high) if worst_case(p, closures, middle)[-1] <= delta else (low, middle)
    return low
