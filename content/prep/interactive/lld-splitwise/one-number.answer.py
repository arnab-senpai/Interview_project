class Group:
    def __init__(self, *people):
        self.balance = {name: 0 for name in people}

    def add(self, payer, amount, split):
        """payer has paid amount. split knows who bears how much."""
        shares = split.shares(amount)
        if sum(shares.values()) != amount:
            raise ValueError("the shares don't add up to the bill")
        for name in [payer, *shares]:
            if name not in self.balance:
                raise ValueError(f"{name} isn't in the group")
        self.balance[payer] += amount
        for name, share in shares.items():
            self.balance[name] -= share


class Parts:
    def __init__(self, parts):
        self.parts = parts      # {name: how many parts}

    def shares(self, amount):
        """Returns {name: paise}."""
        total = sum(self.parts.values())
        shares = {}
        for name, part in self.parts.items():
            shares[name] = amount * part // total
        left = amount - sum(shares.values())
        for name in list(self.parts)[:left]:
            shares[name] += 1
        return shares
