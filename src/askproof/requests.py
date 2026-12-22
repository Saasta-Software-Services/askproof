"""Issue single-use proof requests with a short code and a time limit."""

from __future__ import annotations

import secrets
import time
from dataclasses import dataclass
from typing import Callable

# No 0/O or 1/I, so a handwritten code is easy to read.
_ALPHABET = "23456789ABCDEFGHJKLMNPQRSTUVWXYZ"


@dataclass(frozen=True)
class ProofRequest:
    request_id: str
    job_id: str
    kind: str
    code: str
    expires_at: float
    attempt: int = 1  # how many requests this job has had since its type was drawn


class RequestBook:
    """In-memory book of open requests. Use a database with the same rules in production."""

    def __init__(self, seconds: float = 180, clock: Callable[[], float] = time.time):
        if seconds <= 0:
            raise ValueError("seconds must be positive")
        self._seconds = seconds
        self._clock = clock
        self._open: dict[str, ProofRequest] = {}
        self._drawn: dict[str, tuple[str, int]] = {}  # job_id -> (kind, attempts)

    def issue(self, job_id: str, kinds: list[str], probabilities) -> ProofRequest:
        """Pick a request type at random, once per job. A new request cancels the job's old one.

        Asking again gives a new code and time limit but the same type, so a worker cannot
        repeat until an easy type comes up. Only clear() allows a new type.
        """
        weights = [float(x) for x in probabilities]
        if not kinds or len(kinds) != len(weights):
            raise ValueError("give one probability per request type")
        if not all(w >= 0 for w in weights) or abs(sum(weights) - 1) > 1e-6:
            raise ValueError("probabilities must be non-negative and add up to 1")
        if job_id in self._drawn:
            kind, attempts = self._drawn[job_id]
            if kind not in kinds:
                raise ValueError(f"job already has request type {kind!r}; call clear() to draw again")
        else:
            kind, attempts = secrets.SystemRandom().choices(kinds, weights)[0], 0
        request = ProofRequest(
            request_id=secrets.token_urlsafe(16),
            job_id=job_id,
            kind=kind,
            code="".join(secrets.choice(_ALPHABET) for _ in range(4)),
            expires_at=self._clock() + self._seconds,
            attempt=attempts + 1,
        )
        self._drawn[job_id] = (kind, request.attempt)
        self._open[job_id] = request
        return request

    def clear(self, job_id: str) -> None:
        """Cancel the job's request and let the next one draw a new type.

        Call this only after a person has accepted a skip or reopened the job. Never let the
        worker trigger it directly, or they can shop for the easiest type.
        """
        self._open.pop(job_id, None)
        self._drawn.pop(job_id, None)

    def redeem(self, job_id: str, request_id: str) -> ProofRequest | None:
        """Return the request once, if it is the job's current one and still in time.

        This checks freshness only. Whether the video satisfies the request is a separate check.
        """
        request = self._open.get(job_id)
        if request is None or not secrets.compare_digest(request.request_id.encode(), request_id.encode()):
            return None
        del self._open[job_id]
        return request if self._clock() <= request.expires_at else None
