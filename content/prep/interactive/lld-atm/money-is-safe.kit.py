class Refused(Exception):
    """Not enough money in the account."""


class Jammed(Exception):
    """The notes are stuck, and none came out."""


class NoLine(Exception):
    """The bank can't be reached."""


class Bank:
    def __init__(self, accounts):
        self.accounts = accounts    # card -> what can be spent
        self.holds = {}             # hold -> (card, amount)
        self.line = True

    def take(self, card, amount):
        self.accounts[card] -= amount

    def hold(self, card, amount):
        if self.accounts[card] < amount:
            raise Refused(card)
        self.accounts[card] -= amount
        name = f"H{len(self.holds) + 1}"
        self.holds[name] = (card, amount)
        return name

    def commit(self, hold):
        if not self.line:
            raise NoLine()
        self.holds[hold] = "taken"

    def release(self, hold):
        card, amount = self.holds[hold]
        self.accounts[card] += amount
        self.holds[hold] = "released"


class Drawer:
    def __init__(self, jams=False):
        self.jams = jams
        self.paid = []

    def pay_out(self, amount):
        if self.jams:
            raise Jammed()
        self.paid.append(amount)
