"""Test the false-closure limit against simulated cheating. Run: python -m askproof.simulate"""

from __future__ import annotations

import argparse
import math

import numpy as np

from .bound import LAMBDAS

PATTERNS = ("steady", "bursts", "hides")


def run(pattern: str, audit_rate: float, jobs: int = 3000, cities: int = 2000, delta: float = 0.05, seed: int = 1) -> dict:
    """steady: 3% false. bursts: honest, then 30% false. hides: 12%, then 0.5% for 100 jobs after being caught."""
    if pattern not in PATTERNS:
        raise ValueError(f"pattern must be one of {PATTERNS}")
    rng = np.random.default_rng(seed)
    lam = np.array(LAMBDAS)[:, None]
    kappa = -np.log(1 - audit_rate + audit_rate * np.exp(-lam / audit_rate))
    log_term = math.log(len(LAMBDAS) / delta)
    false = np.zeros(cities)
    caught = np.zeros(cities)
    hiding = np.zeros(cities)
    broken = np.zeros(cities, dtype=bool)
    for t in range(1, jobs + 1):
        if pattern == "steady":
            chance = np.full(cities, 0.03)
        elif pattern == "bursts":
            chance = np.full(cities, 0.0 if t % 600 < 450 else 0.30)
        else:
            chance = np.where(hiding > 0, 0.005, 0.12)
        f = rng.random(cities) < chance
        found = f & (rng.random(cities) < audit_rate)
        false += f
        caught += found
        hiding = np.where(found, 100, np.maximum(hiding - 1, 0))
        limit = np.minimum(((lam * caught / audit_rate + log_term) / kappa).min(axis=0), t)
        broken |= limit < false
    return {
        "pattern": pattern,
        "audit_rate": audit_rate,
        "true_rate": float(false.mean() / jobs),
        "limit": float(limit.mean() / jobs),
        "broken": float(broken.mean()),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs", type=int, default=3000)
    parser.add_argument("--cities", type=int, default=2000)
    parser.add_argument("--seed", type=int, default=1)
    args = parser.parse_args()
    print("| Cheating | Audited | True false rate | Reported limit | Limit broken at any time |")
    print("| --- | --- | --- | --- | --- |")
    for rate in (0.05, 0.10, 0.20):
        for pattern in PATTERNS:
            r = run(pattern, rate, args.jobs, args.cities, seed=args.seed)
            print(f"| {pattern} | {rate:.0%} | {r['true_rate']:.1%} | {r['limit']:.1%} | {r['broken']:.1%} |")


if __name__ == "__main__":
    main()
