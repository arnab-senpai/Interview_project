from dataclasses import dataclass


class Spot:
    def __init__(self, name, floor, size):
        self.name = name
        self.floor = floor
        self.size = size
        self.plate = None


@dataclass
class Ticket:
    number: int
    plate: str
    spot: Spot


class NearestFirst:
    def pick(self, spots, size):
        fits = [s for s in spots if s.plate is None and s.size >= size]
        return min(fits, key=lambda s: (s.floor, s.size), default=None)


class Board:
    def __init__(self):
        self.changes = 0

    def spot_changed(self, spot):
        self.changes += 1


class Lock:
    """Works like threading.Lock, and shows whether it's closed."""
    def __init__(self):
        self.closed = False

    def __enter__(self):
        if self.closed:
            raise RuntimeError("you hold this lock already, so you would wait for ever")
        self.closed = True

    def __exit__(self, *error):
        self.closed = False
