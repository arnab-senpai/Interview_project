class Pump:
    def __init__(self, bank, price, most):
        self.bank = bank
        self.price = price
        self.most = most
        self.hold = None        # None means that the pump is free
        self.taken = 0          # millilitres
        self.untold = []        # (hold, cost) for the bank

    def insert(self, card):
        if self.hold is not None:
            raise ValueError("somebody is filling up")
        self.hold = self.bank.hold(card, self.most)
        self.taken = 0

    def flow(self, millilitres):
        self.need_card()
        left = self.most // self.price - self.taken
        out = min(millilitres, left)
        self.taken += out
        return out

    def hang_up(self):
        self.need_card()
        cost = self.taken * self.price
        hold, self.hold = self.hold, None
        self.tell(hold, cost)
        return cost

    def tidy_up(self):
        again, self.untold = self.untold, []
        for hold, cost in again:
            self.tell(hold, cost)

    def tell(self, hold, cost):
        try:
            if cost:
                self.bank.commit(hold, cost)
            else:
                self.bank.release(hold)
        except NoLine:
            self.untold.append((hold, cost))

    def need_card(self):
        if self.hold is None:
            raise ValueError("no card")
