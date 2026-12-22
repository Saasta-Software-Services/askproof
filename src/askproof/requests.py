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


class RequestBook:
    """In-memory book of open requests. Use a database with the same rules in production."""

    def __init__(self, seconds: float = 180, clock: Callable[[], float] = time.time):
        if seconds <= 0:
            raise ValueError("seconds must be positive")
        self._seconds = seconds
        self._clock = clock
        self._open: dict[str, ProofRequest] = {}

    def issue(self, job_id: str, kinds: list[str], probabilities) -> ProofRequest:
        """Pick a request type at random. A new request cancels the job's old one."""
        weights = [float(x) for x in probabilities]
        if not kinds or len(kinds) != len(weights):
            raise ValueError("give one probability per request type")
        if not all(w >= 0 for w in weights) or abs(sum(weights) - 1) > 1e-6:
            raise ValueError("probabilities must be non-negative and add up to 1")
        kind = secrets.SystemRandom().choices(kinds, weights)[0]
        request = ProofRequest(
            request_id=secrets.token_urlsafe(16),
            job_id=job_id,
            kind=kind,
            code="".join(secrets.choice(_ALPHABET) for _ in range(4)),
            expires_at=self._clock() + self._seconds,
        )
        self._open[job_id] = request
        return request

    def redeem(self, job_id: str, request_id: str) -> ProofRequest | None:
        """Return the request once, if it is the job's current one and still in time.

        This checks freshness only. Whether the video satisfies the request is a separate check.
        """
        request = self._open.get(job_id)
        if request is None or not secrets.compare_digest(request.request_id.encode(), request_id.encode()):
            return None
        del self._open[job_id]
        return request if self._clock() <= request.expires_at else None
