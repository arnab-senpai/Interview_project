import itertools


class Show:
    def __init__(self, names):
        self.seats = {name: None for name in names}
        self.holds = {}                     # number -> Hold, not yet paid
        self.numbers = itertools.count(1)   # 1, 2, 3, ...

    def hold(self, user, names):
        """Returns the number of the hold."""
        hold = Hold(next(self.numbers), user, tuple(names))
        for name in names:
            if self.seats[name] is not None:
                raise SeatTaken(name)
            self.seats[name] = hold
        return hold.number

    def confirm(self, number, paid):
        """The payment company has answered: paid is True or False."""
        pass
