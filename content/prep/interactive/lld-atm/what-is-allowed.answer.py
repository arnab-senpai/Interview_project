class CardIn(State):
    def __init__(self, atm):
        super().__init__(atm)
        self.wrong = 0

    def pin(self, code):
        if self.atm.bank.check(self.atm.card, code):
            self.atm.state = Ready(self.atm)
            return
        self.wrong += 1
        if self.wrong == 3:
            self.atm.keep_card()

    def cancel(self):
        self.atm.return_card()


class Ready(State):
    def balance(self):
        return self.atm.bank.balance(self.atm.card)

    def cancel(self):
        self.atm.return_card()
