class TokenBucket:
    def __init__(self, rate, capacity):
        self.rate = rate            # tokens that come back each second
        self.capacity = capacity    # the most it can hold
        self.tokens = capacity      # it starts full
        self.last = 0               # when we last looked

    def _refill(self, now):
        back = (now - self.last) * self.rate
        self.tokens = min(self.capacity, self.tokens + back)
        self.last = now

    def allow(self, now):
        self._refill(now)
        if self.tokens < 1:
            return False
        self.tokens -= 1
        return True
