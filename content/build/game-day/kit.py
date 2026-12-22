"""What your code runs on. You can use everything here; you don't need to change it.

An order needs five parts of our system, and each is a program of its own:
"menu" knows the prices, "payment" takes the money, "orders" is our database, "kitchen" tells the restaurant,
and "tips" suggests what else you might like. Times are in seconds.
"""
from collections import namedtuple

Order = namedtuple("Order", "number customer amount")


class Failed(Exception):
    """A part has said no, or hasn't answered in time."""


class Parts:
    """The five parts. `now` is the clock, and it moves on while you wait for an answer."""

    def __init__(self):
        self.now = 0.0
        self.paid = {}  # order number -> how often the money was taken
        self.keys = set()
        self.has = {"orders": set(), "kitchen": set()}  # which orders they know

    def ask(self, part, order, wait=30, key=None):
        """Sends an order to one part, and waits at most `wait` seconds. Raises Failed.

        A payment with a key is only taken once, however often you send it."""
        takes, works, heard = self.behaves(part)
        if part == "payment" and heard and (key is None or key not in self.keys):
            self.paid[order.number] = self.paid.get(order.number, 0) + 1
            self.keys.add(key)
        if part in self.has and heard:
            self.has[part].add(order.number)
        self.now += min(takes, wait)
        if takes > wait or not works:
            raise Failed(part)
        return f"{part}: ok"

    def behaves(self, part):
        """How long it takes, if you get an answer, and if it has done the work. On a good day, all is well."""
        return 0.05, True, True
