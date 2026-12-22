"""What your code runs on. You can use everything here; you don't need to change it.

A rider's phone reports every delivery that was paid: a Sale. Times are hours since the start of day 1, so 26.5 is
2:30 am on day 2. Sales arrive one after the other, and some of them long after they have happened.
"""
from collections import namedtuple

# at: when it was paid, by the phone's clock. arrived: when we got it, by our clock.
Sale = namedtuple("Sale", "number at arrived amount tip")


def day_of(hours):
    """The day to which a time belongs. The first one is day 1."""
    return int(hours // 24) + 1


def end_of(day):
    """The time at which a day is over."""
    return day * 24


def with_tips(sale):
    """The rule until now: everything that the customer has paid."""
    return sale.amount


def without_tips(sale):
    """The new rule: tips belong to the rider, and aren't our revenue."""
    return sale.amount - sale.tip


class Log:
    """All sales that have ever arrived, in the order in which they came. Nothing is changed or deleted."""

    def __init__(self):
        self.sales = []

    def read(self, start, count):
        """Up to `count` sales, beginning at position `start`."""
        return self.sales[start:start + count]
