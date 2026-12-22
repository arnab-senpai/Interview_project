class TokenBucket:
    def __init__(self, rate, capacity):
        self.rate = rate            # tokens that come back each second
        self.capacity = capacity    # the most it can hold
        self.tokens = capacity      # it starts full
        self.last = 0               # when we last looked

    def _refill(self, now):
        pass  # add what came back since self.last

    def allow(self, now):
        pass  # True if the request may pass
