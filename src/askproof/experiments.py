"""Simulated experiments behind docs/results.md. Run: python -m askproof.experiments"""

from __future__ import annotations

import math

import numpy as np
from scipy.stats import beta

from .bound import false_closure_limit
from .policy import pass_rate_limits, solve_request_mix
from .simulate import PATTERNS, run


def usual_interval(false_rate: float = 0.03, audit_rate: float = 0.10, jobs: int = 3000, cities: int = 2000,
                   every: int = 50, delta: float = 0.05, seed: int = 1) -> dict:
    """How often a standard 95% limit and ours are broken: at the last look only, and at any look."""
    rng = np.random.default_rng(seed)
    f = rng.random((cities, jobs)) < false_rate
    d = rng.random((cities, jobs)) < audit_rate
    looks = np.arange(every, jobs + 1, every)
    false, audits, caught = (np.cumsum(x, axis=1)[:, looks - 1] for x in (f, d, f & d))
    truth = false / looks
    usual = np.ones(truth.shape)  # Clopper-Pearson on the audited jobs
    some = caught < audits
    usual[some] = beta.ppf(1 - delta, caught[some] + 1, audits[some] - caught[some])
    ours = np.array([[false_closure_limit(int(t), int(c), audit_rate, delta, audits_pending=0)
                      for t, c in zip(looks, row)] for row in caught])
    return {name: {"last": float((x[:, -1] < truth[:, -1]).mean()), "any": float((x < truth).any(axis=1).mean()),
                   "limit": float(x[:, -1].mean())} for name, x in (("usual", usual), ("ours", ours))}


def small_samples(trials: int, tables: int = 1000, requests: int = 4, attacks: int = 5, seed: int = 1) -> dict:
    """Solve the mix from a few counted attempts, then score it on the true pass rates.

    True pass rates are random numbers from 0 to 1, not measurements.
    """
    rng = np.random.default_rng(seed)
    out = {name: {"claimed": [], "true": []} for name in ("raw", "limits")}
    uniform, single = [], []
    for _ in range(tables):
        truth = rng.random((requests, attacks))
        passes = rng.binomial(trials, truth)
        for name, table in (("raw", passes / trials), ("limits", pass_rate_limits(passes, np.full(truth.shape, trials)))):
            mix = solve_request_mix(table)
            out[name]["claimed"].append(mix.worst_pass_rate)
            out[name]["true"].append((mix.probabilities @ truth).max())
        uniform.append(truth.mean(axis=0).max())
        single.append(truth[(passes / trials).max(axis=1).argmin()].max())
    result = {}
    for name, r in out.items():
        claimed, true = np.array(r["claimed"]), np.array(r["true"])
        result[name] = {"claimed": claimed.mean(), "true": true.mean(), "too_low": (claimed < true - 1e-9).mean()}
    return result | {"uniform": float(np.mean(uniform)), "single": float(np.mean(single))}


def redraws(draws: int, tables: int = 1000, requests: int = 4, attacks: int = 5, seed: int = 1) -> float:
    """Mean pass rate of the strongest attack when a worker may see up to `draws` request types.

    The worker keeps a type or draws again, whichever is better for them. Made-up tables.
    """
    rng = np.random.default_rng(seed)
    total = 0.0
    for _ in range(tables):
        truth = rng.random((requests, attacks))
        mix = solve_request_mix(truth).probabilities
        value = mix @ truth
        for _ in range(draws - 1):
            value = mix @ np.maximum(truth, value)
        total += value.max()
    return total / tables


def closures_needed(target: float, audit_rate: float, miss: float = 0.0) -> int:
    """Closures needed before the limit reaches target, if every audit comes back clean."""
    big = 10**7
    most = round(false_closure_limit(big, 0, audit_rate, audits_pending=0, auditor_miss_rate=miss) * big)
    return max(1, math.ceil(most / target - 1e-9))


def _header(*columns: str) -> None:
    print("| " + " | ".join(columns) + " |")
    print("| " + " | ".join(["---"] * len(columns)) + " |")


def main() -> None:
    print("### Checking the result again and again\n")
    _header("True false rate", "Method", "Broken at the last look", "Broken at any look", "Mean limit at the end")
    for rate in (0.01, 0.03, 0.10):
        for name, r in usual_interval(rate).items():
            label = "Standard interval" if name == "usual" else "AskProof"
            print(f"| {rate:.0%} | {label} | {r['last']:.1%} | {r['any']:.1%} | {r['limit']:.1%} |")

    print("\n### Auditors who miss false closures\n")
    _header("Cheating", "Auditor misses", "Limit is told", "True false rate", "Reported limit", "Limit broken at any time")
    for pattern in PATTERNS:
        for told in (0.0, 0.3):
            r = run(pattern, 0.10, miss=0.3, assumed_miss=told)
            print(f"| {pattern} | 30% | {told:.0%} | {r['true_rate']:.1%} | {r['limit']:.1%} | {r['broken']:.1%} |")

    print("\n### Picking requests from a small number of attack attempts\n")
    _header("Attempts per cell", "Input", "Claimed worst pass rate", "True worst pass rate", "Claim was too low")
    for trials in (10, 30, 100):
        r = small_samples(trials)
        for name, label in (("raw", "raw rates"), ("limits", "`pass_rate_limits`")):
            x = r[name]
            print(f"| {trials} | {label} | {x['claimed']:.1%} | {x['true']:.1%} | {x['too_low']:.1%} |")
        print(f"| {trials} | equal use of all requests | - | {r['uniform']:.1%} | - |")
        print(f"| {trials} | single best request | - | {r['single']:.1%} | - |")

    print("\n### How many closures before the limit is low enough\n")
    _header("Audit rate", "Auditor misses up to", "Limit 5%", "Limit 2%", "Limit 1%")
    for rate in (0.05, 0.10, 0.20):
        for miss in (0.0, 0.2):
            cells = " | ".join(f"{closures_needed(t, rate, miss):,}" for t in (0.05, 0.02, 0.01))
            print(f"| {rate:.0%} | {miss:.0%} | {cells} |")


if __name__ == "__main__":
    main()
