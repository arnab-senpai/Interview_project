class Gate:
    def __init__(self, name, counter):
        self.name = name
        self.counter = counter

    def enter(self):
        return f"{self.name} {self.counter.next()}"


def open_park(names):
    counter = TicketCounter()
    return [Gate(name, counter) for name in names]
