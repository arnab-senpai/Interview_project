class Dinner:
    WAIT = 1  # seconds to wait for a part
    WINDOW = 10  # for the alarm, only the last 10 seconds count

    def __init__(self, parts):
        self.parts = parts
        self.notes = []  # (time, part, True if it worked)

    def ask(self, part, order):
        """All calls to a part go through here."""
        try:
            answer = self.parts.ask(part, order, self.WAIT)
        except Failed:
            self.notes.append((self.parts.now, part, False))
            raise
        self.notes.append((self.parts.now, part, True))
        return answer

    def place(self, order):
        """A customer orders. An error goes to their phone."""
        self.ask("menu", order)
        self.ask("payment", order)
        self.ask("orders", order)
        self.ask("kitchen", order)
        self.ask("tips", order)

    def tick(self):
        """Runs once a second."""

    def alarm(self):
        """The broken parts, for the person on call."""
        since = self.parts.now - self.WINDOW
        self.notes = [note for note in self.notes if note[0] > since]
        broken = []
        for part in ("menu", "payment", "orders", "kitchen", "tips"):
            results = [worked for _, p, worked in self.notes if p == part]
            failed = results.count(False)
            if failed >= 5 and failed > len(results) / 20:
                broken.append(part)
        return broken
