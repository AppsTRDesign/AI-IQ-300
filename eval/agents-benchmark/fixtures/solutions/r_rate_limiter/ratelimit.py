import time


class TokenBucket:
    def __init__(self, capacity, refill_per_sec, clock=time.monotonic):
        if capacity <= 0 or refill_per_sec <= 0:
            raise ValueError("capacity and refill_per_sec must be positive")
        self.capacity, self.rate, self.clock = float(capacity), float(refill_per_sec), clock
        self._tokens, self._at = float(capacity), clock()

    def _refill(self):
        now = self.clock()
        self._tokens = min(self.capacity, self._tokens + (now - self._at) * self.rate)
        self._at = now

    def _check(self, cost):
        if cost <= 0 or cost > self.capacity:
            raise ValueError("bad cost")

    @property
    def tokens(self):
        self._refill()
        return self._tokens

    def allow(self, cost=1):
        self._check(cost)
        self._refill()
        if self._tokens >= cost:
            self._tokens -= cost
            return True
        return False

    def retry_after(self, cost=1):
        self._check(cost)
        self._refill()
        return max(0.0, (cost - self._tokens) / self.rate)


class KeyedLimiter:
    def __init__(self, capacity, refill_per_sec, clock=time.monotonic):
        TokenBucket(capacity, refill_per_sec, clock)  # validates
        self.args, self.buckets = (capacity, refill_per_sec, clock), {}

    def allow(self, key, cost=1):
        if key not in self.buckets:
            self.buckets[key] = TokenBucket(*self.args)
        return self.buckets[key].allow(cost)
