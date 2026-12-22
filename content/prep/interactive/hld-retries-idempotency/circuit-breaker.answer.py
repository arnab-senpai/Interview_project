class Breaker:
    def __init__(self):
        self.failures = 0        # in a row
        self.opened_at = None    # None means closed

    def allow(self, now):
        if self.opened_at is None:
            return True
        if now - self.opened_at >= 15:
            self.opened_at = now     # this one is the test
            return True
        return False

    def record(self, ok, now):
        if ok:
            self.failures = 0
            self.opened_at = None
            return
        self.failures += 1
        if self.failures >= 5:
            self.opened_at = now
