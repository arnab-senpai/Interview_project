class Stage:
    name = ""

    def refuse(self, event):
        raise ValueError(f"can't {event} an order that is {self.name}")

    def cook(self, order):
        self.refuse("cook")

    def deliver(self, order):
        self.refuse("deliver")

    def cancel(self, order):
        self.refuse("cancel")


class Placed(Stage):
    name = "placed"

    def cook(self, order):
        order.stage = Cooking()

    def cancel(self, order):
        order.stage = Cancelled()
        return 100


class Cooking(Stage):
    name = "cooking"

    def deliver(self, order):
        order.stage = Delivered()

    def cancel(self, order):
        order.stage = Cancelled()
        return 50


class Delivered(Stage):
    name = "delivered"


class Cancelled(Stage):
    name = "cancelled"


class Order:
    def __init__(self):
        self.stage = Placed()

    def status(self):
        return self.stage.name

    def cook(self):
        return self.stage.cook(self)

    def deliver(self):
        return self.stage.deliver(self)

    def cancel(self):
        return self.stage.cancel(self)
