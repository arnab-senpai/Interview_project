class Breaker:
    def __init__(self):
        self.failures = 0        # in a row
        self.opened_at = None    # None means closed

    def allow(self, now):
        return True              # always calls, however bad it is

    def record(self, ok, now):
        pass
