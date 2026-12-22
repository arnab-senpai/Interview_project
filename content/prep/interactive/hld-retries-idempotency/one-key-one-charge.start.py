class Payments:
    def __init__(self, bank):
        self.bank = bank
        self.answers = {}   # key -> what we answered

    def pay(self, key, amount):
        return self.bank.charge(amount)   # every tap takes money
