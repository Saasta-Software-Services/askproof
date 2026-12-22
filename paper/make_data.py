"""Compute every number and plot file used in the paper. Run from the repo root:

    python paper/make_data.py
"""

import json
import math
from pathlib import Path

import numpy as np
from scipy.stats import beta

from askproof.bound import THETAS, _most_false
from askproof.exact import calibrated_delta, worst_case
from askproof.experiments import closures_needed, redraws, small_samples, usual_interval
from askproof.simulate import PATTERNS, run

OUT = Path(__file__).parent / "data"
OUT.mkdir(exist_ok=True)
DELTA, Q, N, EVERY, CITIES = 0.05, 0.10, 3000, 50, 2000
FIVE = (0.2, 0.5, 1.0, 2.0, 4.0)


def kappa(theta, p):
    return -math.log1p(p * math.expm1(-theta))


def counts_table(limit, most=N):
    """limit(s) for s = 0, 1, ... until it passes `most`."""
    table = [limit(0)]
    while table[-1] < most:
        table.append(limit(len(table)))
    return np.array(table + [most] * (most + 1 - len(table)), dtype=float)


def baselines(false_rate, tuned, seed=1):
    rng = np.random.default_rng(seed)
    f = rng.random((CITIES, N)) < false_rate
    d = rng.random((CITIES, N)) < Q
    looks = np.arange(EVERY, N + 1, EVERY)
    false, audits, caught = (np.cumsum(x, axis=1)[:, looks - 1] for x in (f, d, f & d))

    def interval(level):
        out = np.ones(false.shape)
        some = caught < audits
        out[some] = beta.ppf(1 - level, caught[some] + 1, audits[some] - caught[some])
        return out

    def from_counts(limit):
        return np.minimum(counts_table(limit)[caught], looks) / looks

    one = lambda s: math.floor((1.0 * s + math.log(1 / DELTA)) / kappa(1.0, Q))
    five = lambda s: math.floor(min((t * s + math.log(len(FIVE) / DELTA)) / kappa(t, Q) for t in FIVE))
    methods = {
        "interval": interval(DELTA),
        "interval_split": interval(DELTA / len(looks)),
        "one_theta": from_counts(one),
        "five_theta": from_counts(five),
        "mixture": from_counts(lambda s: _most_false(s, Q, DELTA)),
        "calibrated": from_counts(lambda s: _most_false(s, Q, tuned)),
    }
    truth = false / looks
    return {k: {"any": float((v < truth - 1e-12).any(axis=1).mean()), "last": float((v[:, -1] < truth[:, -1] - 1e-12).mean()),
                "limit": float(v[:, -1].mean())} for k, v in methods.items()}


def floor_zero(p):
    """Smallest zero-catch limit that any valid rule can have."""
    return math.ceil(math.log(1 / DELTA) / -math.log1p(-p) - 1)


def ai_auditor(shares=(0.0, 0.3, 0.6, 0.9), false=50):
    """Value of an AI auditor that flags a share of false closures, and the harm if that share is overstated."""
    p = lambda s: Q + (1 - Q) * s
    worth = {s: {"p": p(s), "needed": [closures_needed(t, p(s)) for t in (0.05, 0.02, 0.01)]} for s in shares}
    trust = {told: [float(worst_case(p(real), false, assumed_p=p(told))[-1]) for real in shares] for told in shares}
    return {"worth": worth, "trust": trust}


tuned = calibrated_delta(Q, N)
result = {
    "calibrated": {n: calibrated_delta(Q, n) for n in (300, 1000, 3000, 10000)},
    "worst_case": {p: {n: float(worst_case(p, 10000)[n - 1]) for n in (100, 300, 1000, 3000, 10000)} for p in (0.05, 0.1, 0.2, 0.5)},
    "limits": {s: [_most_false(s, Q, DELTA), _most_false(s, Q, tuned)] for s in (0, 1, 3, 9, 30, 100)},
    "zero": {p: [floor_zero(p), _most_false(0, p, calibrated_delta(p, N)), _most_false(0, p, DELTA)] for p in (0.05, 0.1, 0.2)},
    "needed": {q: {m: [closures_needed(t, q, m) for t in (0.05, 0.02, 0.01)] for m in (0.0, 0.2)} for q in (0.05, 0.1, 0.2)},
    "baselines": {r: baselines(r, tuned) for r in (0.01, 0.03, 0.10)},
    "check": {r: usual_interval(r) for r in (0.03, 0.10)},
    "adaptive": {p: run(p, Q) for p in PATTERNS},
    "adaptive_large": {p: run(p, Q, cities=20000, seed=11) for p in PATTERNS},
    "pending_example": [_most_false(s, Q, DELTA) / N for s in (30, 10)],
    "ai": ai_auditor(),
    "misses": {p: {told: run(p, Q, miss=0.3, assumed_miss=told) for told in (0.0, 0.3)} for p in PATTERNS},
    "samples": {n: small_samples(n) for n in (10, 30, 100)},
    "redraws": {r: redraws(r) for r in (1, 2, 3, 5, 10)},
}
# The table of baselines and the packaged experiment must agree.
for r, x in result["check"].items():
    assert abs(x["ours"]["limit"] - result["baselines"][r]["mixture"]["limit"]) < 1e-9
    assert abs(x["usual"]["any"] - result["baselines"][r]["interval"]["any"]) < 1e-9
(OUT / "results.json").write_text(json.dumps(result, indent=1, default=float))

grid = np.unique(np.round(np.geomspace(1, 10000, 90)).astype(int))
curves = [worst_case(p, 10000) for p in (0.05, 0.1, 0.5)] + [worst_case(Q, 10000, tuned)]
rows = ["n a b c d"] + [f"{n} " + " ".join(f"{100 * c[n - 1]:.4f}" for c in curves) for n in grid]
(OUT / "worst_case.dat").write_text("\n".join(rows) + "\n")

# One simulated city that turns dishonest half way.
rng = np.random.default_rng(3)
f = rng.random(N) < np.where(np.arange(N) < N // 2, 0.01, 0.12)
x = f & (rng.random(N) < Q)
rows = ["t true limit tuned"]
for t in range(50, N + 1, 25):
    g, s = int(f[:t].sum()), int(x[:t].sum())
    rows.append(f"{t} {100 * g / t:.3f} {100 * min(_most_false(s, Q, DELTA), t) / t:.3f} {100 * min(_most_false(s, Q, tuned), t) / t:.3f}")
(OUT / "city.dat").write_text("\n".join(rows) + "\n")
print(json.dumps(result, indent=1, default=float))
