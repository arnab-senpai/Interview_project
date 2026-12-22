class Counter:
    """All gates share one number."""
    def __init__(self, number):
        self.number = number
        self.lock = Lock()

    def car_entered(self):
        with self.lock:
            cars = self.number.read()
            self.number.write(cars + 1)


class Tallies:
    """Each gate has a number of its own."""
    def __init__(self, gates):
        self.numbers = {gate: Number() for gate in gates}

    def car_entered(self, gate):
        mine = self.numbers[gate]
        mine.write(mine.read() + 1)

    def total(self):
        return sum(number.read() for number in self.numbers.values())
