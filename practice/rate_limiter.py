from dataclasses import dataclass
import math
from threading import Lock
from time import monotonic
from typing import Callable


class LimiterCapacityError(RuntimeError):
    pass


@dataclass
class Bucket:
    tokens: float
    updated_at: float
    last_seen: float


class TokenBucketLimiter:
    def __init__(
        self, capacity: int, refill_per_second: float, max_keys: int = 10_000,
        clock: Callable[[], float] = monotonic,
    ) -> None:
        if type(capacity) is not int or capacity <= 0:
            raise ValueError("capacity must be a positive integer")
        if (not isinstance(refill_per_second, (int, float))
                or isinstance(refill_per_second, bool)
                or not math.isfinite(refill_per_second)
                or refill_per_second <= 0):
            raise ValueError("refill must be finite and positive")
        if type(max_keys) is not int or max_keys <= 0:
            raise ValueError("max_keys must be a positive integer")
        self.capacity = capacity
        self.refill_per_second = refill_per_second
        self.max_keys = max_keys
        self._clock = clock
        self._buckets: dict[str, Bucket] = {}
        self._lock = Lock()
        self._last_time: float | None = None

    def _now(self) -> float:
        now = self._clock()
        if (not isinstance(now, (int, float)) or isinstance(now, bool)
                or not math.isfinite(now)
                or (self._last_time is not None and now < self._last_time)):
            raise ValueError("clock must be finite and monotonic")
        self._last_time = now
        return now

    def allow(self, key: str, cost: int = 1) -> bool:
        if not isinstance(key, str) or not key:
            raise ValueError("key must be a nonempty string")
        if type(cost) is not int or not 0 < cost <= self.capacity:
            raise ValueError("cost must be between one and capacity")
        with self._lock:
            now = self._now()
            bucket = self._buckets.get(key)
            if bucket is None:
                if len(self._buckets) >= self.max_keys:
                    raise LimiterCapacityError("key capacity reached; prune safe idle keys")
                bucket = Bucket(float(self.capacity), now, now)
                self._buckets[key] = bucket
            bucket.tokens = min(
                float(self.capacity),
                bucket.tokens + (now - bucket.updated_at) * self.refill_per_second,
            )
            bucket.updated_at = bucket.last_seen = now
            if bucket.tokens < cost:
                return False
            bucket.tokens -= cost
            return True

    def prune(self) -> int:
        with self._lock:
            now = self._now()
            # After this idle interval every bucket would refill completely.
            safe_idle = self.capacity / self.refill_per_second
            expired = [key for key, bucket in self._buckets.items()
                       if now - bucket.last_seen >= safe_idle]
            for key in expired:
                del self._buckets[key]
            return len(expired)
