SEVERITIES = ["yellow", "orange", "red"]


class Warnings:
    REPEAT = 600      # seconds

    def __init__(self, clock):
        self.clock = clock
        self.subscriptions = []     # (region, lowest, channel)
        self.sent = {}              # (region, severity, text) -> second
        self.failed = 0

    def subscribe(self, region, lowest, channel):
        wanted = SEVERITIES.index(lowest)
        self.subscriptions.append((region, wanted, channel))

    def warn(self, region, severity, text):
        how_bad = SEVERITIES.index(severity)
        if self.is_repeat((region, severity, text)):
            return 0
        line = f"{severity.upper()} {region}: {text}"
        reached = 0
        for place, lowest, channel in self.subscriptions:
            if how_bad >= lowest and self.covers(place, region):
                try:
                    channel(line)
                    reached += 1
                except Exception:
                    self.failed += 1
        return reached

    def is_repeat(self, key):
        now = self.clock()
        if key in self.sent and now - self.sent[key] < self.REPEAT:
            return True
        self.sent[key] = now
        return False

    def covers(self, place, region):
        return region == place or region.startswith(place + ".")
