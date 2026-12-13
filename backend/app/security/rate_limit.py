"""In-process / Redis-backed sliding-window rate limiter."""

from __future__ import annotations

import time
from collections import defaultdict, deque

from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.responses import Response

from app.core.config import settings


class RateLimiter:
    """Sliding-window limiter.

    Uses Redis when reachable so limits are shared across workers, otherwise
    falls back to a per-process in-memory window (documented limitation).
    """

    def __init__(self, limit: int, window_seconds: int = 60) -> None:
        self.limit = limit
        self.window = window_seconds
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._redis = None
        try:  # pragma: no cover - depends on environment
            import redis

            client = redis.Redis.from_url(settings.redis_url, socket_connect_timeout=0.2)
            client.ping()
            self._redis = client
        except Exception:
            self._redis = None

    def allow(self, key: str) -> bool:
        now = time.time()
        if self._redis is not None:  # pragma: no cover - requires Redis
            redis_key = f"ratelimit:{key}:{int(now // self.window)}"
            count = self._redis.incr(redis_key)
            if count == 1:
                self._redis.expire(redis_key, self.window)
            return bool(count <= self.limit)
        bucket = self._hits[key]
        while bucket and bucket[0] <= now - self.window:
            bucket.popleft()
        if len(bucket) >= self.limit:
            return False
        bucket.append(now)
        return True


class RateLimitMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, limit: int | None = None) -> None:  # type: ignore[no-untyped-def]
        super().__init__(app)
        self.limiter = RateLimiter(limit or settings.rate_limit_per_minute)

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        if request.url.path.endswith("/health"):
            return await call_next(request)
        client = request.client.host if request.client else "unknown"
        if not self.limiter.allow(client):
            return JSONResponse(
                status_code=429,
                content={
                    "error": {
                        "code": "rate_limit_exceeded",
                        "message": "Too many requests. Retry later.",
                    }
                },
            )
        return await call_next(request)
