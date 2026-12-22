"""What your code runs on. You can use everything here; you don't need to change it.

Customers use our app. For each thing they do, the app sends a Request to the order service. The service has a few
workers, and each of them does one request at a time. All others wait in a line. Times are in seconds.
"""
import random
from collections import deque, namedtuple

# kind: "checkout" or "menu". about: the order or the restaurant.
# deadline: after this time, the app no longer waits for the answer.
Request = namedtuple("Request", "number kind about deadline")

_dice = random.Random(7)


def between(low, high):
    """A random number between the two."""
    return _dice.uniform(low, high)
