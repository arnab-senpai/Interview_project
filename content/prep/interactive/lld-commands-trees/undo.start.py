class Block:
    def __init__(self, spot):
        self.spot = spot

    def execute(self):
        pass

    def undo(self):
        self.spot.status = "free"     # was it really free?


class Console:
    def __init__(self):
        self.done = []
        self.undone = []

    def run(self, command):
        pass

    def undo(self):
        pass

    def redo(self):
        pass
