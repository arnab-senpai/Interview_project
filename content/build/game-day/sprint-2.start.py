class Dinner:
    WAIT = 1  # seconds to wait for a part
    WINDOW = 10  # for the alarm, only the last 10 seconds count
    IN_A_ROW, REST = 10, 5  # after 10 failures, leave it alone for 5 s

    def __init__(self, parts):
        self.parts = parts
        self.notes = []  # (time, part, True if it worked)
        self.failures = {}  # part -> failures in a row
        self.rests = {}  # part -> don't ask before this time

    def ask(self, part, order):
        """All calls to a part go through here."""
        # 2. If the part is resting, raise Failed(part) at once.
        try:
            answer = self.parts.ask(part, order, self.WAIT)
        except Failed:
            self.notes.append((self.parts.now, part, False))
            # 3. Count it. After IN_A_ROW failures, the part gets a rest.
            raise
        self.notes.append((self.parts.now, part, True))
        # 4. It works, so the counter goes back to 0.
        return answer

    def place(self, order):
        """A customer orders. An error goes to their phone."""
        self.ask("menu", order)
        self.ask("payment", order)
        self.ask("orders", order)
        self.ask("kitchen", order)
        # 1. Nobody needs the tips to eat. They may fail.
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
            # a part that rests is still broken
            resting = self.rests.get(part, 0) > self.parts.now
            if resting or failed >= 5 and failed > len(results) / 20:
                broken.append(part)
        return broken
