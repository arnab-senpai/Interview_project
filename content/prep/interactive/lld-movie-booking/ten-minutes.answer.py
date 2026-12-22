import itertools


class Show:
    HOLD = 600      # seconds

    def __init__(self, names):
        self.seats = {name: None for name in names}
        self.holds = {}
        self.numbers = itertools.count(1)

    def is_free(self, name, now):
        hold = self.seats[name]
        return hold is None or (not hold.paid and hold.until <= now)

    def hold(self, user, names, now):
        for name in names:
            if not self.is_free(name, now):
                raise SeatTaken(name)
        until = now + self.HOLD
        hold = Hold(next(self.numbers), user, tuple(names), until)
        for name in names:
            self.seats[name] = hold
        self.holds[hold.number] = hold
        return hold.number

    def confirm(self, number, paid, now):
        hold = self.holds.pop(number, None)
        if hold is None:
            raise ValueError("unknown or used hold")
        if hold.until <= now:
            raise SeatTaken("the ten minutes are over")
        hold.paid = paid
        if not paid:
            for name in hold.seats:
                self.seats[name] = None
