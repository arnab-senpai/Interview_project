class No(Exception):
    """A service can't do its step."""


class Menu:
    def __init__(self, portions=5):
        self.name, self.portions = "menu", portions

    def do(self, order):
        if self.portions == 0:
            raise No("sold out")
        self.portions -= 1

    def undo(self, order):
        self.portions += 1


class Payments:
    def __init__(self, busy=0):
        self.name, self.held, self.busy = "payments", [], busy

    def do(self, order):
        self.held.append(order)

    def undo(self, order):
        if self.busy:                 # the payment company doesn't answer
            self.busy -= 1
            raise ConnectionError("no answer")
        self.held.remove(order)


class Restaurant:
    def __init__(self, open=True):
        self.name, self.open = "restaurant", open

    def do(self, order):
        if not self.open:
            raise No("the kitchen is closed")

    def undo(self, order):
        pass
