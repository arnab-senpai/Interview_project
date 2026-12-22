class Counter:
    """All gates share one number."""
    def __init__(self, number):
        self.number = number
        self.lock = Lock()

    def car_entered(self):
        cars = self.number.read()
        self.number.write(cars + 1)


class Tallies:
    """Each gate has a number of its own."""
    def __init__(self, gates):
        self.numbers = {}       # name of the gate -> its Number

    def car_entered(self, gate):
        pass

    def total(self):
        pass
