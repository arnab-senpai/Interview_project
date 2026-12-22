class Bucket:
    def __init__(self, size, per_second, now):
        self.size = size
        self.per_second = per_second
        self.tokens = size      # a new client starts with a full bucket
        self.last = now         # when we last worked out the tokens

    def _tokens_at(self, now):
        passed = max(0, now - self.last)
        return min(self.size, self.tokens + passed * self.per_second)

    def try_take(self, now):
        """Returns True and takes a token, or returns False."""
        self.tokens = self._tokens_at(now)
        self.last = max(self.last, now)
        if self.tokens < 1:
            return False
        self.tokens -= 1
        return True

    def wait_for(self, now):
        """How many seconds until there's a token? Changes nothing."""
        missing = 1 - self._tokens_at(now)
        return max(0, missing / self.per_second)
