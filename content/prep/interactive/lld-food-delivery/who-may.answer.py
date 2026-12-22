MOVES = {
    ("placed", "accepted"): {"restaurant"},
    ("accepted", "cooking"): {"restaurant"},
    ("cooking", "ready"): {"restaurant"},
    ("ready", "delivered"): {"rider"},
    ("placed", "cancelled"): {"customer", "restaurant"},
    ("accepted", "cancelled"): {"customer", "restaurant"},
    ("cooking", "cancelled"): {"restaurant"},
}


class NotAllowed(Exception):
    pass


class Order:
    def __init__(self, customer):
        self.customer = customer
        self.status = "placed"
        self.history = [("placed", "customer")]

    def move(self, to, who):
        if who not in MOVES.get((self.status, to), set()):
            raise NotAllowed(f"{who}: from {self.status} to {to}")
        self.status = to
        self.history.append((to, who))
