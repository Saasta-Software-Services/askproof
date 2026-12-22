"""Upper limit on the number of false closures, from secret random audits.

For one closure, F = 1 if it is false and X = 1 if an audit catches it. The audit is
drawn after F is fixed, so a false closure is caught with probability at least
p = audit_rate * (1 - auditor_miss_rate), whatever happened before. For any theta > 0,

    exp(-theta * sum(X) + kappa * sum(F)),   kappa = -log(1 - p + p*exp(-theta))

is a supermartingale that starts at 1, whatever rule decides F. An average of such
processes over a fixed set of theta values is one too. Ville's inequality then says the
average stays below 1/delta at all times at once, with probability at least 1 - delta.
The limit is the largest number of false closures that keeps it below 1/delta.

An audit without a result yet counts as caught. That can only raise the limit, so it
still holds, and it comes down as clean results arrive.
"""

from __future__ import annotations

import math
from functools import lru_cache

# Fixed before any data is seen. Changing this after looking at audits breaks the limit.
# 24 values from 0.05 to 8, evenly spaced on a log scale.
THETAS = tuple(0.05 * 160 ** (k / 23) for k in range(24))


def check_delta(delta: float) -> None:
    if not 0 < delta < 1:
        raise ValueError("delta must be in (0, 1)")


@lru_cache(maxsize=65536)
def _most_false(caught: int, p: float, delta: float) -> int:
    """Largest whole number of false closures still consistent with `caught`."""
    kappas = [-math.log1p(p * math.expm1(-theta)) for theta in THETAS]
    threshold = math.log(len(THETAS) / delta)

    def consistent(false: int) -> bool:
        logs = [kappa * false - theta * caught for theta, kappa in zip(THETAS, kappas)]
        top = max(logs)
        return top + math.log(sum(math.exp(x - top) for x in logs)) < threshold

    low, high = 0, 1
    while consistent(high):
        low, high = high, 2 * high
    while high - low > 1:
        middle = (low + high) // 2
        low, high = (middle, high) if consistent(middle) else (low, middle)
    return low


def false_closure_limit(
    closed: int,
    audited_false: int,
    audit_rate: float,
    delta: float = 0.05,
    *,
    audits_pending: int,
    auditor_miss_rate: float = 0.0,
) -> float:
    """Highest false-closure rate still consistent with the audits.

    closed             closures so far, audited or not; a job closed twice counts twice
    audited_false      audited closures that turned out to be false
    audit_rate         chance that each closure is audited; must stay constant
    audits_pending     closures picked for audit with no result, including audits that
                       could not be done; counted as false
    auditor_miss_rate  highest chance that an auditor passes a false closure. Set it
                       before the period starts. 0 means auditors never miss one
    """
    if closed < 1:
        raise ValueError("closed must be at least 1")
    if not 0 <= audited_false <= closed:
        raise ValueError("audited_false must be between 0 and closed")
    if not 0 <= audits_pending <= closed - audited_false:
        raise ValueError("audits_pending must be between 0 and closed - audited_false")
    if not 0 < audit_rate <= 1:
        raise ValueError("audit_rate must be in (0, 1]")
    check_delta(delta)
    if not 0 <= auditor_miss_rate < 1:
        raise ValueError("auditor_miss_rate must be in [0, 1)")
    p = audit_rate * (1 - auditor_miss_rate)
    return min(_most_false(audited_false + audits_pending, p, delta), closed) / closed
