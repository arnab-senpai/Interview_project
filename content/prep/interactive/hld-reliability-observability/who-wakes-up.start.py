class Alarm:
    def __init__(self, allowed):
        self.allowed = allowed      # the share that may go wrong
        self.minutes = []           # (requests, errors), the newest last

    def minute(self, requests, errors):
        self.minutes.append((requests, errors))

    def burn(self, last):
        """1 is just as fast as allowed, 10 is ten times too fast."""
        return 0

    def rings(self):
        return self.minutes[-1][1] > 0
