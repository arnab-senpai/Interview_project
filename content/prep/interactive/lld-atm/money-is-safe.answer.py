class Atm:
    def __init__(self, bank, drawer):
        self.bank = bank
        self.drawer = drawer
        self.open = []      # holds that the bank doesn't know are paid

    def withdraw(self, card, amount):
        hold = self.bank.hold(card, amount)
        try:
            self.drawer.pay_out(amount)
        except Jammed:
            self.bank.release(hold)
            raise
        self.finish(hold)

    def finish(self, hold):
        try:
            self.bank.commit(hold)
        except NoLine:
            self.open.append(hold)

    def tidy_up(self):
        """Called every hour."""
        again, self.open = self.open, []
        for hold in again:
            self.finish(hold)
