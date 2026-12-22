"""What your code runs on. You can use everything here; you don't need to change it.

Your class runs on three machines, one Orders object on each. `self.me` is the machine it runs on, and
`self.others` are the two others. An order is a pair, such as (41, "Meera").
"""


class Failed(Exception):
    """The other machine did not do what you asked."""


class Down(Failed):
    """It doesn't answer. It may be broken, or slow, or cut off. You can't tell which."""


class Refused(Failed):
    """It answered no, because it already follows a newer leader."""


class Machine:
    """One machine with its own disk. It keeps a list of orders, oldest first."""

    def __init__(self, name):
        self.name = name
        self.up = True
        self.term = 0       # the number of the newest leader it knows (sprint 3)
        self._orders = []

    def length(self):
        return len(self._orders)

    def read(self):
        """All its orders, as a list."""
        return list(self._orders)

    def append(self, orders, term=None):
        """Adds a list of orders at the end."""
        self._check(term)
        self._orders.extend(orders)

    def cut(self, length, term=None):
        """Keeps the first `length` orders and throws the rest away."""
        self._check(term)
        del self._orders[length:]

    def promise(self, term):
        """From now on, it refuses every leader with a smaller number than this."""
        self._check(term)

    def _check(self, term):
        if term is None:  # nobody gave a number, so there is nothing to check
            return
        if term < self.term:
            raise Refused(f"machine {self.name} follows leader number {self.term}, not {term}")
        self.term = term


class Link:
    """Another machine, reached over the network. It has the same methods as a Machine."""

    def __init__(self, machine, ms=1.0, clock=None):
        self.name, self._machine, self._ms = machine.name, machine, ms
        self._clock = [0.0] if clock is None else clock  # milliseconds spent waiting for answers

    def _ask(self, what, *args):
        self._clock[0] += self._ms
        if not self._machine.up:
            raise Down(f"machine {self.name} doesn't answer")
        return getattr(self._machine, what)(*args)

    def length(self):
        return self._ask("length")

    def read(self):
        return self._ask("read")

    def append(self, orders, term=None):
        self._ask("append", orders, term)

    def cut(self, length, term=None):
        self._ask("cut", length, term)

    def promise(self, term):
        self._ask("promise", term)
