import itertools


class HourlyPricing:
    def __init__(self, rates):
        self.rates = rates    # size -> rupees an hour

    def fee(self, minutes, size):
        pass


class Board:
    def __init__(self, floor, spots):
        self.floor = floor
        self.free = 0         # how many are free on this floor?

    def spot_changed(self, spot):
        pass


class Lot:
    def __init__(self, spots, pricing):
        self.spots = spots
        self.pricing = pricing
        self.boards = []
        self.active = {}
        self.numbers = itertools.count(1)

    def enter(self, plate, size):
        for spot in self.spots:
            if spot.plate is None and spot.size >= size:
                spot.plate = plate
                ticket = Ticket(next(self.numbers), plate, spot)
                self.active[ticket.number] = ticket
                self.tell(spot)
                return ticket
        raise ValueError("the lot is full")

    def leave(self, number, minutes):
        ticket = self.active.pop(number)
        ticket.spot.plate = None
        self.tell(ticket.spot)
        return self.pricing.fee(minutes, ticket.spot.size)

    def tell(self, spot):
        for board in self.boards:
            board.spot_changed(spot)
