class NotNow(Exception):
    pass


class Bank:
    def __init__(self, pins):
        self._pins = pins

    def check(self, card, code):
        return self._pins.get(card) == code

    def balance(self, card):
        return 1000


class State:
    def __init__(self, atm):
        self.atm = atm

    def insert(self, card):
        raise NotNow("insert")

    def pin(self, code):
        raise NotNow("pin")

    def balance(self):
        raise NotNow("balance")

    def cancel(self):
        raise NotNow("cancel")


class Idle(State):
    def insert(self, card):
        self.atm.card = card
        self.atm.state = CardIn(self.atm)


class Atm:
    def __init__(self, bank):
        self.bank = bank
        self.card = None
        self.kept = []
        self.state = Idle(self)

    def insert(self, card):
        return self.state.insert(card)

    def pin(self, code):
        return self.state.pin(code)

    def balance(self):
        return self.state.balance()

    def cancel(self):
        return self.state.cancel()

    def return_card(self):
        self.card = None
        self.state = Idle(self)

    def keep_card(self):
        self.kept.append(self.card)
        self.return_card()
