"""Test the false-closure limit against simulated cheating. Run: python -m askproof.simulate"""

from __future__ import annotations

import argparse

import numpy as np

from .bound import false_closure_limit

PATTERNS = ("steady", "bursts", "hides")


def run(
    pattern: str,
    audit_rate: float,
    jobs: int = 3000,
    cities: int = 2000,
    delta: float = 0.05,
    seed: int = 1,
    miss: float = 0.0,
    assumed_miss: float | None = None,
) -> dict:
    """steady: 3% false. bursts: honest, then 30% false. hides: 12%, then 0.5% for 100 jobs after being caught.

    miss is how often auditors really pass a false closure. assumed_miss is what the limit
    is told; by default it is told the truth.
    """
    if pattern not in PATTERNS:
        raise ValueError(f"pattern must be one of {PATTERNS}")
    told = miss if assumed_miss is None else assumed_miss
    rng = np.random.default_rng(seed)
    false = np.zeros(cities)
    caught = np.zeros(cities, dtype=int)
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
        found = f & (rng.random(cities) < audit_rate * (1 - miss))
        false += f
        caught += found
        hiding = np.where(found, 100, np.maximum(hiding - 1, 0))
        # Call the real function, once for each different count.
        counts, city = np.unique(caught, return_inverse=True)
        limit = np.array(
            [false_closure_limit(t, int(c), audit_rate, delta, audits_pending=0, auditor_miss_rate=told) for c in counts]
        )[city]
        broken |= limit < false / t
    return {
        "pattern": pattern,
        "audit_rate": audit_rate,
        "true_rate": float(false.mean() / jobs),
        "limit": float(limit.mean()),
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
