class Payments:
    def __init__(self, bank):
        self.bank = bank
        self.answers = {}   # key -> what we answered
        self.amounts = {}   # key -> the amount it was made for

    def pay(self, key, amount):
        if key in self.answers:
            if self.amounts[key] != amount:
                raise ValueError("this key belongs to another payment")
            if self.answers[key] == "running":
                return "try again in a moment"
            return self.answers[key]
        self.amounts[key] = amount
        self.answers[key] = "running"
        self.answers[key] = self.bank.charge(amount)
        return self.answers[key]
