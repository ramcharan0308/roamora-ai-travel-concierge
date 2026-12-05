from __future__ import annotations

from collections import defaultdict, deque
import os
import threading
import time
from typing import Deque, Dict, Tuple

from fastapi import HTTPException, Request


class SlidingWindowLimiter:
    """Thread-safe in-memory sliding-window rate limiter.

    Note: Suitable for single-instance deployments. Multi-replica production
    deployments should back rate limiting with shared Redis or API gateway limits.
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._events: Dict[str, Deque[float]] = defaultdict(deque)

    def check(self, key: str, limit: int, window_seconds: int = 60) -> Tuple[bool, int]:
        now = time.monotonic()
        cutoff = now - window_seconds
        with self._lock:
            q = self._events[key]
            while q and q[0] <= cutoff:
                q.popleft()
            if len(q) >= limit:
                retry_after = max(1, int(window_seconds - (now - q[0])))
                return False, retry_after
            q.append(now)
            return True, 0

    def reset(self) -> None:
        with self._lock:
            self._events.clear()


limiter = SlidingWindowLimiter()


def get_client_ip(request: Request) -> str:
    """Resolve client IP without trusting arbitrary X-Forwarded-For headers."""
    direct_ip = request.client.host if request.client else "unknown"
    trusted = {
        ip.strip()
        for ip in os.getenv("TRUSTED_PROXY_IPS", "").split(",")
        if ip.strip()
    }
    if direct_ip in trusted:
        xff = request.headers.get("x-forwarded-for", "")
        if xff:
            return xff.split(",")[0].strip() or direct_ip
    return direct_ip


def enforce_rate_limit(
    request: Request,
    bucket: str,
    *,
    owner_id: str | None = None,
    default_limit: int = 40,
    window_seconds: int = 60,
) -> None:
    if os.getenv("RATE_LIMIT_ENABLED", "true").lower() == "false":
        return
    env_key = f"RATE_LIMIT_{bucket.upper()}"
    limit = int(os.getenv(env_key, str(default_limit)))
    ip = get_client_ip(request)
    keys = [f"{bucket}:ip:{ip}"]
    if owner_id:
        keys.append(f"{bucket}:owner:{owner_id}")

    for k in keys:
        allowed, retry_after = limiter.check(k, limit=limit, window_seconds=window_seconds)
        if not allowed:
            raise HTTPException(
                status_code=429,
                detail=f"Rate limit exceeded for {bucket}. Please retry in {retry_after}s.",
                headers={"Retry-After": str(retry_after)},
            )
