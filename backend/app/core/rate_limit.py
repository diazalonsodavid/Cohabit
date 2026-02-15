from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone
from threading import Lock

from fastapi import HTTPException, Request, status

from app.core.config import get_settings


class InMemoryRateLimiter:
    def __init__(self, max_requests_per_minute: int):
        self.max_requests_per_minute = max_requests_per_minute
        self._hits: dict[str, deque[datetime]] = defaultdict(deque)
        self._lock = Lock()

    def check(self, key: str) -> None:
        now = datetime.now(timezone.utc)
        window_start = now - timedelta(minutes=1)

        with self._lock:
            queue = self._hits[key]
            while queue and queue[0] < window_start:
                queue.popleft()

            if len(queue) >= self.max_requests_per_minute:
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Rate limit exceeded. Try again in a minute.",
                )
            queue.append(now)


_limiter = InMemoryRateLimiter(get_settings().rate_limit_per_minute)


def rate_limit(request: Request) -> None:
    client = request.client.host if request.client else "unknown"
    path = request.url.path
    _limiter.check(f"{client}:{path}")
