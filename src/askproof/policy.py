"""Choose how often to use each proof request, against the strongest attack."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.optimize import linprog
from scipy.stats import beta


@dataclass(frozen=True)
class RequestMix:
    probabilities: np.ndarray
    worst_attack: int
    worst_pass_rate: float
    mean_cost: float


def pass_rate_limits(passes, trials, delta: float = 0.05) -> np.ndarray:
    """Upper limits on every pass rate at once, from counted attack attempts.

    passes[c, a]  attempts where attack a passed request c
    trials[c, a]  attempts made; fix this number before testing. 0 gives a limit of 1

    With probability at least 1 - delta, no true pass rate is above its limit. Give the
    result to solve_request_mix, and its worst_pass_rate is then a limit too, for the
    attacks in the table. Attempts must be independent.
    """
    x, n = np.asarray(passes, dtype=float), np.asarray(trials, dtype=float)
    if x.ndim != 2 or x.size == 0 or x.shape != n.shape:
        raise ValueError("passes and trials must be non-empty tables of the same shape")
    if not np.all((x >= 0) & (x <= n) & np.isfinite(n) & (x == np.floor(x)) & (n == np.floor(n))):
        raise ValueError("counts must be whole numbers with 0 <= passes <= trials")
    if not 0 < delta < 1:
        raise ValueError("delta must be in (0, 1)")
    # Clopper-Pearson, with delta split over the cells.
    limits = np.ones(x.shape)
    open_ = x < n
    limits[open_] = beta.ppf(1 - delta / x.size, x[open_] + 1, n[open_] - x[open_])
    return limits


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
