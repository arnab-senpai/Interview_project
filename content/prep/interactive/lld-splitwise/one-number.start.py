class Group:
    def __init__(self, *people):
        self.balance = {name: 0 for name in people}

    def add(self, payer, amount, split):
        """payer has paid amount. split knows who bears how much."""
        pass


class Parts:
    def __init__(self, parts):
        self.parts = parts      # {name: how many parts}

    def shares(self, amount):
        """Returns {name: paise}."""
        pass
