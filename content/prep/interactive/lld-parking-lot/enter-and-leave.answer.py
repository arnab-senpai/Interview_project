import itertools


class NearestFirst:
    def pick(self, spots, size):
        fits = [s for s in spots if s.plate is None and s.size >= size]
        return min(fits, key=lambda s: (s.floor, s.size), default=None)


class Lot:
    def __init__(self, spots, rule):
        self.spots = spots
        self.rule = rule
        self.active = {}                    # number -> ticket
        self.numbers = itertools.count(1)   # 1, 2, 3, ...

    def enter(self, plate, size):
        spot = self.rule.pick(self.spots, size)
        if spot is None:
            raise ValueError("the lot is full")
        spot.plate = plate
        ticket = Ticket(next(self.numbers), plate, spot)
        self.active[ticket.number] = ticket
        return ticket

    def leave(self, number):
        ticket = self.active.pop(number, None)
        if ticket is None:
            raise ValueError("unknown or used ticket")
        ticket.spot.plate = None
        return ticket
