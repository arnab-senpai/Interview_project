"""What your code runs on. You can use everything here; you don't need to change it.

An order is a row: (customer, order number, amount). A machine can keep its orders in several parts.
In sprint 1 you don't need parts, and everything goes into part 0.
"""
import hashlib


def number_of(text):
    """Turns a name into a big number. The same name always gives the same number, on every machine."""
    return int(hashlib.sha256(text.encode()).hexdigest()[:8], 16)


class Closed(Exception):
    """This machine takes no new orders for this part, because the part is moving to another machine."""


class Machine:
    """One database machine. It stores orders in parts, and each part keeps them oldest first."""

    def __init__(self, name):
        self.name = name
        self.clock = 0.0  # milliseconds of moving work done so far
        self._parts, self._closed = {}, set()

    def add(self, order, part=0):
        """Stores one new order."""
        if part in self._closed:
            raise Closed(f"part {part} is moving away from machine {self.name}")
        self._parts.setdefault(part, []).append(order)

    def find(self, customer, part=0):
        """A customer's orders in this part, oldest first."""
        return [o for o in self._parts.get(part, ()) if o[0] == customer]

    def size(self):
        """How many orders it stores, in all its parts together."""
        return sum(len(orders) for orders in self._parts.values())

    # For moving a part to another machine

    def read(self, part, start=0, count=1_000_000):
        """Up to `count` orders of a part, beginning with number `start`. An empty list at the end."""
        orders = self._parts.get(part, [])[start:start + count]
        self.clock += 0.1 * len(orders)
        return orders

    def add_all(self, orders, part):
        """Stores many orders in one go. The machine does nothing else in that time."""
        self._closed.discard(part)
        self._parts.setdefault(part, []).extend(orders)
        self.clock += 0.4 * len(orders)

    def close(self, part):
        """From now on, it takes no new orders for this part. Reading still works."""
        self._closed.add(part)

    def drop(self, part):
        """Deletes a part that lives somewhere else now."""
        self._closed.add(part)
        self._parts.pop(part, None)
        self.clock += 20
