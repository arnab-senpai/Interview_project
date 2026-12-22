class Dinner:
    WAIT = 1  # seconds to wait for a part
    WINDOW = 10  # for the alarm, only the last 10 seconds count
    IN_A_ROW, REST = 10, 5  # after 10 failures, leave it alone for 5 s
    TRIES = 6  # for a payment

    def __init__(self, parts):
        self.parts = parts
        self.notes = []  # (time, part, True if it worked)
        self.failures = {}  # part -> failures in a row
        self.rests = {}  # part -> don't ask before this time
        self.later = []  # (part, order): what we still have to do

    def ask(self, part, order, key=None):
        """All calls to a part go through here."""
        if self.parts.now < self.rests.get(part, 0):
            raise Failed(part)
        try:
            answer = self.parts.ask(part, order, self.WAIT, key)
        except Failed:
            self.notes.append((self.parts.now, part, False))
            self.failures[part] = self.failures.get(part, 0) + 1
            if self.failures[part] >= self.IN_A_ROW:
                self.rests[part] = self.parts.now + self.REST
            raise
        self.notes.append((self.parts.now, part, True))
        self.failures[part] = 0
        return answer

    def place(self, order):
        """A customer orders. An error goes to their phone."""
        self.ask("menu", order)
        self.pay(order)
        for part in ("orders", "kitchen"):
            try:
                self.ask(part, order)
            except Failed:
                self.later.append((part, order))
        try:
            self.ask("tips", order)
        except Failed:
            pass  # then there are no tips

    def pay(self, order):
        """Takes the money, once."""
        for tries in range(1, self.TRIES + 1):
            try:
                return self.ask("payment", order, key=order.number)
            except Failed:
                if tries == self.TRIES:
                    raise

    def tick(self):
        """Runs once a second."""
        for part, order in list(self.later):
            try:
                self.ask(part, order)
            except Failed:
                continue
            self.later.remove((part, order))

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
