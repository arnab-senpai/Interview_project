class Idle:
    pass  # insert, select and cancel, each with the machine m


class HasMoney:
    pass


class Machine:
    def __init__(self, price, stock):
        self.price = price
        self.stock = stock
        self.money = 0
        self.state = Idle()

    def insert(self, coin):
        return self.state.insert(self, coin)

    def select(self):
        return self.state.select(self)

    def cancel(self):
        return self.state.cancel(self)
