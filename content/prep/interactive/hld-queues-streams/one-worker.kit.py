class Log:
    """The messages, and a bookmark. The bookmark survives when a worker dies."""
    _power_cuts = 0

    def __init__(self, *events):
        self.events = list(events)
        self.bookmark = 0

    def next(self):
        if self.bookmark < len(self.events):
            return self.events[self.bookmark]
        return None

    def done(self):
        if self._power_cuts:
            self._power_cuts -= 1
            raise ConnectionError("the power failed just before the bookmark moved")
        self.bookmark += 1


class Phones:
    """Sends messages. A phone called "???" doesn't exist."""
    def __init__(self):
        self.sent = []

    def send(self, phone, text):
        if phone == "???":
            raise ValueError("there is no such phone")
        self.sent.append(f"{phone}: {text}")
