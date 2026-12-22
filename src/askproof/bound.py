"""Upper limit on the number of false closures, from secret random audits.

For a closed job, F = 1 if it is false and D = 1 if it was audited. D is drawn
with probability q after F is already fixed. For any lam > 0,

    exp(-lam * sum(D*F)/q + kappa * sum(F)),   kappa = -log(1 - q + q*exp(-lam/q))

is a martingale that starts at 1, whatever rule decides F. Ville's inequality
then gives, for all times at once with probability at least 1 - delta,

    sum(F) <= (lam * sum(D*F)/q + log(1/delta)) / kappa.

A small fixed set of lam values is tried and delta is split between them.

An audit without a result yet counts as false. That can only raise sum(D*F), so the
limit still holds, and it comes down as clean results arrive.
"""

from __future__ import annotations

import math

# Fixed before any data is seen. Changing this after looking at audits breaks the limit.
LAMBDAS = (0.02, 0.05, 0.1, 0.2, 0.4)


def false_closure_limit(
    closed: int,
    audited_false: int,
    audit_rate: float,
    delta: float = 0.05,
    lambdas: tuple[float, ...] = LAMBDAS,
    *,
    audits_pending: int,
) -> float:
    """Highest false-closure rate still consistent with the audits.

    closed          closures so far, audited or not; a job closed twice counts twice
    audited_false   audited closures that turned out to be false
    audit_rate      chance that each closure is audited; must stay constant
    audits_pending  closures picked for audit with no result, including audits that
                    could not be done; counted as false
    """
    if closed < 1:
        raise ValueError("closed must be at least 1")
    if not 0 <= audited_false <= closed:
        raise ValueError("audited_false must be between 0 and closed")
    if not 0 <= audits_pending <= closed - audited_false:
        raise ValueError("audits_pending must be between 0 and closed - audited_false")
    if not 0 < audit_rate <= 1:
        raise ValueError("audit_rate must be in (0, 1]")
    if not 0 < delta < 1:
        raise ValueError("delta must be in (0, 1)")
    if not lambdas or min(lambdas) <= 0:
        raise ValueError("lambdas must be positive")

    log_term = math.log(len(lambdas) / delta)
    best = float(closed)
    for lam in lambdas:
        kappa = -math.log(1 - audit_rate + audit_rate * math.exp(-lam / audit_rate))
        best = min(best, (lam * (audited_false + audits_pending) / audit_rate + log_term) / kappa)
    return best / closed
