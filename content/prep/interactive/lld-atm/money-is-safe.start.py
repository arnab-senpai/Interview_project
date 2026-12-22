class Atm:
    def __init__(self, bank, drawer):
        self.bank = bank
        self.drawer = drawer
        self.open = []      # holds that the bank doesn't know are paid

    def withdraw(self, card, amount):
        self.bank.take(card, amount)
        self.drawer.pay_out(amount)

    def tidy_up(self):
        """Called every hour."""
        pass
