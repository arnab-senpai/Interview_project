class Dinner:
    def __init__(self, parts):
        self.parts = parts

    def place(self, order):
        """A customer orders. An error goes to their phone."""
        self.parts.ask("menu", order)
        self.parts.ask("payment", order)
        self.parts.ask("orders", order)
        self.parts.ask("kitchen", order)
        self.parts.ask("tips", order)

    def tick(self):
        """Runs once a second."""

    def alarm(self):
        """The broken parts, for the person on call."""
        return []
