class Idle:
    def insert(self, m, coin):
        m.money += coin
        m.state = HasMoney()
        return m.money

    def select(self, m):
        raise ValueError("insert money first")

    def cancel(self, m):
        return 0


class HasMoney:
    def insert(self, m, coin):
        m.money += coin
        return m.money

    def select(self, m):
        if m.money < m.price:
            raise ValueError(f"it costs {m.price}")
        if m.stock == 0:
            raise ValueError("sold out")
        change = m.money - m.price
        m.stock -= 1
        m.money = 0
        m.state = Idle()
        return change

    def cancel(self, m):
        back = m.money
        m.money = 0
        m.state = Idle()
        return back


class Maintenance:
    def insert(self, m, coin):
        raise ValueError("out of order")

    def select(self, m):
        raise ValueError("out of order")

    def cancel(self, m):
        return 0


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


def key_on(m):
    back = m.cancel()
    m.state = Maintenance()
    return back


def key_off(m):
    m.state = Idle()
