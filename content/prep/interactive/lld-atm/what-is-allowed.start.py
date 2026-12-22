class CardIn(State):
    def __init__(self, atm):
        super().__init__(atm)
        self.wrong = 0

    def pin(self, code):
        pass

    def cancel(self):
        self.atm.return_card()


class Ready(State):
    pass
