MOVES = {
    ("placed", "accepted"): {"restaurant"},
    ("placed", "cancelled"): {"customer", "restaurant"},
}


class NotAllowed(Exception):
    pass


class Order:
    def __init__(self, customer):
        self.customer = customer
        self.status = "placed"
        self.history = [("placed", "customer")]

    def move(self, to, who):
        self.status = to
