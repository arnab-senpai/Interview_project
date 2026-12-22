import itertools
from dataclasses import dataclass


class SeatTaken(Exception):
    pass


class Lock:
    """Works like threading.Lock, and shows whether it's closed."""
    def __init__(self):
        self.closed = False
        self.used = 0

    def __enter__(self):
        if self.closed:
            raise RuntimeError("you hold this lock already, so you would wait for ever")
        self.closed = True
        self.used += 1

    def __exit__(self, *error):
        self.closed = False


@dataclass(eq=False)
class Hold:
    number: int
    user: str
    seats: tuple
    until: int
    paid: bool = False

    @property
    def shown(self):
        return self.user + (" (paid)" if self.paid else "")


class Seats:
    """hold and confirm from the last step. Only call them while the show's lock is closed."""
    def __init__(self, names):
        self.by_name = {name: None for name in names}
        self._holds = {}
        self._numbers = itertools.count(1)

    def hold(self, user, names, now):
        for name in names:
            hold = self.by_name[name]
            if hold is not None and (hold.paid or hold.until > now):
                raise SeatTaken(name)
        hold = Hold(next(self._numbers), user, tuple(names), now + 600)
        for name in names:
            self.by_name[name] = hold
        self._holds[hold.number] = hold
        return hold.number

    def confirm(self, number, paid, now):
        hold = self._holds.pop(number)
        if hold.until <= now:
            raise SeatTaken("the ten minutes are over")
        hold.paid = paid
        if not paid:
            for name in hold.seats:
                self.by_name[name] = None


class Clock:
    def __init__(self):
        self.now = 0

    def time(self):
        return self.now


class Bank:
    """The payment company. It takes three minutes."""
    def __init__(self, clock, says=True):
        self.clock, self.says, self.asked = clock, says, 0

    def pay(self, user):
        self.asked += 1
        self.clock.now += 180
        return self.says
