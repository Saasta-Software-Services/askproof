"""Secret audit draw that can be checked by anyone afterwards.

1. Before the period starts, make a key and publish its commitment.
2. After each closure, call selected(job_id, closure). closure is 1 the first time the job
   is closed, 2 if it is reopened and closed again, and so on. Keep the result secret from the field team.
3. After the period ends, publish the key. Anyone can recompute every draw.

This only works if job ids and closure numbers are fixed by people who do not know the key.
"""

from __future__ import annotations

import hashlib
import hmac
import secrets


def _check_rate(rate: float) -> None:
    if not 0 < rate <= 1:
        raise ValueError("rate must be in (0, 1]")


class SecretDraw:
    def __init__(self, rate: float, key: bytes | None = None):
        _check_rate(rate)
        if key is not None and len(key) < 32:
            raise ValueError("key must be at least 32 bytes")
        self.rate = float(rate)  # so 1 and 1.0 give the same commitment
        self._key = key if key is not None else secrets.token_bytes(32)

    @property
    def commitment(self) -> str:
        """Publish this before the first job. It fixes the key and the rate."""
        return hashlib.sha256(f"askproof-audit-v2|{self.rate!r}|".encode() + self._key).hexdigest()

    def selected(self, job_id: str, closure: int) -> bool:
        """Draw for one closure. Each closure of a reopened job gets its own fresh draw."""
        if isinstance(closure, bool) or not isinstance(closure, int) or closure < 1:
            raise ValueError("closure must be a whole number, starting at 1")
        message = f"{closure}|{job_id}".encode()
        number = int.from_bytes(hmac.new(self._key, message, hashlib.sha256).digest(), "big")
        return number < int(self.rate * 2**256)

    def reveal(self) -> bytes:
        """Return the key. Publish it only after the period is over."""
        return self._key


def verify_draw(commitment: str, key: bytes, rate: float, job_id: str, closure: int, claimed: bool) -> bool:
    """True if the revealed key matches the commitment and gives the claimed draw."""
    draw = SecretDraw(rate, key)
    return hmac.compare_digest(draw.commitment, commitment) and draw.selected(job_id, closure) == claimed
