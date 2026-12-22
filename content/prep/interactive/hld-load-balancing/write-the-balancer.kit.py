class Server:
    def __init__(self, name, open=0, broken=False):
        self.name = name
        self.open = open
        self.broken = broken

    def answer(self):
        """True for a good answer, False for an error."""
        return not self.broken
