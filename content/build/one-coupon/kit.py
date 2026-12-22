"""What your code runs on. You can use everything here; you don't need to change it.

Your Store keeps rows: a key like "coupon/17", and a value like "free". Many customers use it at the same time, one
small step at a time: one of them reads, then another one writes, and so on. Each customer has a Tx for the checkout.
"""


class Wait(Exception):
    """Somebody else is using this row. The app waits a moment, and then does the same step again."""


class Tx:
    """One transaction: everything that one customer does from begin to commit."""

    def __init__(self, start=0):
        self.start = start  # the number of the newest commit when it began (for sprint 3)
        self.reads = set()  # the keys that it has read
        self.writes = {}  # its notepad: what it wants to change, key -> value
