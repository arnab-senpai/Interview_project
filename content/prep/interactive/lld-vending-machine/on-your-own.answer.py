class Stage:
    name = ""

    def next(self, order):
        raise ValueError(f"the order is {self.name}")

    def cancel(self, order):
        raise ValueError(f"the order is {self.name}")


class Placed(Stage):
    name = "placed"

    def next(self, order):
        order.stage = Cooking()

    def cancel(self, order):
        order.stage = Cancelled()
        return order.price


class Cooking(Stage):
    name = "cooking"

    def next(self, order):
        order.stage = OnTheWay()

    def cancel(self, order):
        order.stage = Cancelled()
        return order.price // 2


class OnTheWay(Stage):
    name = "on the way"

    def next(self, order):
        order.stage = Delivered()


class Delivered(Stage):
    name = "delivered"


class Cancelled(Stage):
    name = "cancelled"


class Order:
    def __init__(self, price):
        self.price = price
        self.stage = Placed()

    @property
    def status(self):
        return self.stage.name

    def next(self):
        self.stage.next(self)

    def cancel(self):
        return self.stage.cancel(self)
