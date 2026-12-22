class Gate:
    def __init__(self, name):
        self.name = name
        self.counter = TicketCounter()   # its own counter

    def enter(self):
        return f"{self.name} {self.counter.next()}"


def open_park(names):
    pass
