"""Choose how often to use each proof request, against the strongest attack."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.optimize import linprog


@dataclass(frozen=True)
class RequestMix:
    probabilities: np.ndarray
    worst_attack: int
    worst_pass_rate: float
    mean_cost: float


def solve_request_mix(pass_rates, costs=None, cost_weight: float = 0.0, floor: float = 0.0) -> RequestMix:
    """Solve min over mixes, max over attacks, of pass rate + cost_weight * cost.

    pass_rates[c, a]  share of attempts where attack a passes request c
    costs[c]          effort for an honest worker, in any one unit
    floor             smallest probability for every request, so none is ever ruled out
    """
    p = np.asarray(pass_rates, dtype=float)
    if p.ndim != 2 or p.size == 0:
        raise ValueError("pass_rates must be a non-empty requests x attacks table")
    if not np.all((p >= 0) & (p <= 1)):
        raise ValueError("pass_rates must be between 0 and 1")
    n, m = p.shape
    cost = np.zeros(n) if costs is None else np.asarray(costs, dtype=float)
    if cost.shape != (n,) or not np.all(np.isfinite(cost)) or np.any(cost < 0):
        raise ValueError("costs needs one non-negative number per request")
    if cost_weight < 0:
        raise ValueError("cost_weight must not be negative")
    if not 0 <= floor <= 1 / n:
        raise ValueError("floor must be between 0 and 1 / number of requests")

    # Variables: one probability per request, then the worst pass rate v.
    result = linprog(
        c=np.r_[cost_weight * cost, 1.0],
        A_ub=np.c_[p.T, -np.ones(m)],
        b_ub=np.zeros(m),
        A_eq=np.r_[np.ones(n), 0.0][None, :],
        b_eq=[1.0],
        bounds=[(floor, 1)] * n + [(0, 1)],
        method="highs",
    )
    if not result.success:
        raise RuntimeError(f"could not solve the request mix: {result.message}")
    mix = np.clip(result.x[:n], 0, None)
    mix /= mix.sum()
    by_attack = mix @ p
    return RequestMix(mix, int(by_attack.argmax()), float(by_attack.max()), float(mix @ cost))
