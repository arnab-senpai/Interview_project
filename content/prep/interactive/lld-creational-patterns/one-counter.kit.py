class TicketCounter:
    """Gives out 1, 2, 3 and so on."""
    def __init__(self):
        self.last = 0

    def next(self):
        self.last += 1
        return self.last
