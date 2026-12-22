"""What your code runs on. You can use everything here; you don't need to change it.

The order service has its own database, `shop`. The kitchen has its own one, `kitchen`. Between them is a `stream`:
a few lanes, and in each lane, events are stored one after the other. A program can crash before or after every single
call. What is in the databases and in the stream survives that.
"""
import hashlib
from collections import namedtuple

Event = namedtuple("Event", "number order state")  # for example Event(12, "order 7", "cancelled")


class Failed(Exception):
    """The stream didn't take the event. A moment later, it may work again."""


class BadEvent(Exception):
    """The kitchen can't work with this event. Trying again doesn't help."""


def number_of(text):
    """Turns a name into a big number, always the same one for the same name."""
    return int(hashlib.sha256(text.encode()).hexdigest()[:8], 16)


class Tx:
    """A transaction: nothing happens until commit, and then everything at once."""

    def __init__(self, db):
        self._db, self._changes = db, []

    def commit(self):
        for change in self._changes:
            change()
        self._changes = []


class ShopTx(Tx):
    def set_order(self, order, state):
        """Saves the state of an order, "placed" or "cancelled"."""
        self._changes.append(lambda: self._db.orders.__setitem__(order, state))

    def add_event(self, order, state):
        """Puts an event into the outbox. It gets the next number by itself."""
        self._changes.append(lambda: self._db.outbox.append(Event(self._db.new_number(), order, state)))


class Shop:
    """The database of the order service."""

    def __init__(self):
        self.orders, self.outbox, self._number = {}, [], 0

    def begin(self):
        return ShopTx(self)

    def new_number(self):
        self._number += 1
        return self._number

    def unsent(self, count=20):
        """The oldest events in the outbox."""
        return self.outbox[:count]

    def mark_sent(self, event):
        """Takes an event out of the outbox."""
        self.outbox.remove(event)


class Stream:
    """Stores events in lanes. Nothing is ever taken out, so everybody can read at their own speed."""

    def __init__(self, lanes=4):
        self.lanes = [[] for _ in range(lanes)]

    def publish(self, event, lane):
        """Adds an event at the end of a lane. May raise Failed."""
        self.lanes[lane].append(event)

    def read(self, lane, position):
        """The event at this position, or None if there is none yet."""
        return self.lanes[lane][position] if position < len(self.lanes[lane]) else None


class KitchenTx(Tx):
    def apply(self, event):
        """The kitchen does what the event says. Raises BadEvent if it can't."""
        self._db.check(event)
        self._changes.append(lambda: self._db.do(event))

    def set_position(self, lane, position):
        """From which position to read this lane next."""
        self._changes.append(lambda: self._db.positions.__setitem__(lane, position))

    def remember(self, number):
        """Writes down that the event with this number is done."""
        self._changes.append(lambda: self._db.done.add(number))

    def park(self, event):
        """Puts an event aside, for a person to look at."""
        self._changes.append(lambda: self._db.parked.append(event))


class Kitchen:
    """The database of the kitchen."""

    def __init__(self):
        self.orders, self.cooked, self.positions = {}, {}, {}
        self.done, self.parked, self.tries = set(), [], {}

    def begin(self):
        return KitchenTx(self)

    def position(self, lane):
        return self.positions.get(lane, 0)

    def seen(self, number):
        """Has the event with this number been done?"""
        return number in self.done

    def count_try(self, event):
        """Counts one more failed try for this event, and returns how many there were."""
        self.tries[event.number] = self.tries.get(event.number, 0) + 1
        return self.tries[event.number]

    def check(self, event):
        if "broken" in event.order:
            raise BadEvent(f"{event.order} has a dish that the kitchen's tablet can't show")

    def do(self, event):
        self.orders[event.order] = event.state
        if event.state == "placed":
            self.cooked[event.order] = self.cooked.get(event.order, 0) + 1
