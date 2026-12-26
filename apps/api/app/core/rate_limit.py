import time
from collections import defaultdict, deque

from app.core.errors import AppError
from fastapi import Request


class InMemoryRateLimiter:
    def __init__(self) -> None:
        self._buckets: dict[str, deque[float]] = defaultdict(deque)

    def check(self, key: str, limit: int, window_seconds: int = 60) -> None:
        now = time.monotonic()
        q = self._buckets[key]
        cutoff = now - window_seconds
        while q and q[0] < cutoff:
            q.popleft()
        if len(q) >= limit:
            raise AppError(
                code="RATE_LIMITED",
                message="Too many requests. Please slow down and try again shortly.",
                status_code=429,
                details={"retry_after_seconds": window_seconds},
            )
        q.append(now)

    def reset(self) -> None:
        self._buckets.clear()


rate_limiter = InMemoryRateLimiter()


def enforce_rate_limit(request: Request, scope: str, limit: int = 60, window_seconds: int = 60) -> None:
    ip = request.client.host if request.client else "unknown"
    rate_limiter.check(f"{scope}:{ip}", limit=limit, window_seconds=window_seconds)
