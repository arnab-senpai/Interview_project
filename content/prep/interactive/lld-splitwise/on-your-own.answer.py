import itertools


class Carpool:
    def __init__(self):
        self.balances = {}
        self.changes = {}     # number of the ride -> {name: change}
        self.numbers = itertools.count(1)

    def ride(self, driver, price, riders):
        if not riders or driver in riders or min(riders.values()) < 1:
            raise ValueError("this ride can't be right")
        change = {name: 0 for name in riders}
        for km in range(1, max(riders.values()) + 1):
            inside = [name for name, end in riders.items() if km <= end]
            share = price // (len(inside) + 1)      # and the driver
            for name in inside:
                change[name] -= share
        change[driver] = -sum(change.values())
        number = next(self.numbers)
        self.changes[number] = change
        for name, amount in change.items():
            self.balances[name] = self.balance(name) + amount
        return number

    def undo(self, ride):
        if ride not in self.changes:
            raise ValueError("unknown ride")
        for name, amount in self.changes.pop(ride).items():
            self.balances[name] -= amount

    def balance(self, name):
        return self.balances.get(name, 0)

    def settle(self):
        left = dict(self.balances)
        payments = []
        while any(left.values()):
            debtor = min(left, key=left.get)
            lender = max(left, key=left.get)
            amount = min(-left[debtor], left[lender])
            left[debtor] += amount
            left[lender] -= amount
            payments.append((debtor, lender, amount))
        return payments
