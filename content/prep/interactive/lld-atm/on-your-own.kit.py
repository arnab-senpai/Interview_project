class Refused(Exception):
    """Not enough money in the account."""


class NoLine(Exception):
    """The bank can't be reached."""


class Bank:
    def __init__(self, accounts):
        self.accounts = accounts    # card -> what can be spent
        self.holds = {}             # hold -> (card, amount), while it's open
        self.line = True
        self._count = 0

    def hold(self, card, amount):
        if self.accounts[card] < amount:
            raise Refused(card)
        self.accounts[card] -= amount
        self._count += 1
        name = f"H{self._count}"
        self.holds[name] = (card, amount)
        return name

    def commit(self, hold, amount):
        if not self.line:
            raise NoLine()
        card, held = self.holds.pop(hold)
        assert 0 < amount <= held, f"commit was called with {amount}, but {held} was held"
        self.accounts[card] += held - amount

    def release(self, hold):
        if not self.line:
            raise NoLine()
        card, held = self.holds.pop(hold)
        self.accounts[card] += held
