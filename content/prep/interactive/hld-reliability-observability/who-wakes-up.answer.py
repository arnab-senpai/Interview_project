class Alarm:
    def __init__(self, allowed):
        self.allowed = allowed      # the share that may go wrong
        self.minutes = []           # (requests, errors), the newest last

    def minute(self, requests, errors):
        self.minutes.append((requests, errors))

    def burn(self, last):
        """1 is just as fast as allowed, 10 is ten times too fast."""
        part = self.minutes[-last:]
        requests = sum(r for r, _ in part)
        errors = sum(e for _, e in part)
        if requests == 0:
            return 0
        return errors / requests / self.allowed

    def rings(self):
        return self.burn(60) >= 10 and self.burn(5) >= 10
