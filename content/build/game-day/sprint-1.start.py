class Dinner:
    WAIT = 1  # seconds to wait for a part
    WINDOW = 10  # for the alarm, only the last 10 seconds count

    def __init__(self, parts):
        self.parts = parts
        self.notes = []  # (time, part, True if it worked)

    def ask(self, part, order):
        """All calls to a part go through here."""
        # 1. Wait at most WAIT seconds.
        # 2. Add a note: the time, the part, and if it worked.
        #    If it failed, the error still has to go on to the caller.
        return self.parts.ask(part, order)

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
            # 3. At least 5 failures, and more than 5% of all?
            #    Then the part belongs into the list.
        return broken
