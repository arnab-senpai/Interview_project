import itertools


class Lot:
    def __init__(self, spots, rule):
        self.spots = spots
        self.rule = rule
        self.boards = []
        self.active = {}
        self.numbers = itertools.count(1)
        self.lock = Lock()

    def enter(self, plate, size):
        with self.lock:
            spot = self.rule.pick(self.spots, size)
            if spot is None:
                raise ValueError("the lot is full")
            spot.plate = plate
            ticket = Ticket(next(self.numbers), plate, spot)
            self.active[ticket.number] = ticket
        self.tell(spot)
        return ticket

    def leave(self, number):
        with self.lock:
            ticket = self.active.pop(number, None)
            if ticket is None:
                raise ValueError("unknown or used ticket")
            ticket.spot.plate = None
        self.tell(ticket.spot)
        return ticket

    def tell(self, spot):
        for board in self.boards:
            board.spot_changed(spot)
