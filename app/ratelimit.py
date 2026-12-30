import math
import os
import time
from collections import defaultdict, deque
from typing import Optional


class RateLimiter:
    def __init__(self, limit: int, window_seconds: float):
        self.limit = limit
        self.window = window_seconds
        self.hits = defaultdict(deque)

    def allow(self, client: str, now: Optional[float] = None) -> bool:
        if now is None:
            now = time.monotonic()
        recent = self.hits[client]
        while recent and recent[0] <= now - self.window:
            recent.popleft()
        if len(recent) >= self.limit:
            return False
        recent.append(now)
        return True

    def retry_after(self, client:str, now: Optional[float] = None) -> int:
        if now is None:
            now = time.monotonic()
        recent = self.hits[client]
        if not recent:
            return 1
        return max(1, math.ceil(recent[0] + self.window - now))

    def reset(self) -> None:
        self.hits.clear()


limiter = RateLimiter(
    limit=int(os.environ.get("FLAKERADAR_RATE_LIMIT", "60")),
    window_seconds=60,
)