import itertools


class HourlyPricing:
    def __init__(self, rates):
        self.rates = rates    # size -> rupees an hour

    def fee(self, minutes, size):
        hours = max(1, (minutes + 59) // 60)
        return hours * self.rates[size]


class Board:
    def __init__(self, floor, spots):
        self.floor = floor
        self.free = 0
        for spot in spots:
            if spot.floor == floor and spot.plate is None:
                self.free += 1

    def spot_changed(self, spot):
        if spot.floor != self.floor:
            return
        self.free += 1 if spot.plate is None else -1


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
