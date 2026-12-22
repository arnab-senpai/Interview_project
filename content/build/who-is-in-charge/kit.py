"""What your code runs on. You can use everything here; you don't need to change it.

There are three workers, one on each machine, and one of them pays the riders. `now` is always the time in seconds,
on the machine that is asking.
"""


class Failed(Exception):
    """The other machine didn't answer. It may be dead, asleep, or out of reach. You can't tell."""


class Refused(Exception):
    """The payout book takes nothing from you any more, because it has seen a higher number."""


class Link:
    """Another worker, as seen over the network. Every call may raise Failed."""

    def __init__(self, worker, reachable=lambda: True):
        self._worker, self._reachable = worker, reachable
        self.name = worker.name

    def vote(self, number, who, now):
        """Asks the other worker for its vote. Returns True or False."""
        if not self._reachable():
            raise Failed(f"{self.name} doesn't answer")
        return self._worker.vote(number, who, now)


class Book:
    """The payout book: a table in our database. Whatever is written here is sent to the bank."""

    def __init__(self, riders):
        self.riders, self.payments = list(riders), []  # payments: (rider, who paid, number)
        self.number = 0  # the highest number it has seen

    def _check(self, number):
        if number is not None:
            if number < self.number:
                raise Refused(f"number {number} is too old, the book has seen {self.number}")
            self.number = number

    def open(self, number=None):
        """Which riders aren't paid yet? With a number, the book also remembers it, and refuses everybody below."""
        self._check(number)
        paid = {rider for rider, _, _ in self.payments}
        return [r for r in self.riders if r not in paid]

    def pay(self, rider, who, number=None):
        """Writes one payment. With a number, it is refused if the book has seen a higher one."""
        self._check(number)
        self.payments.append((rider, who, number))
