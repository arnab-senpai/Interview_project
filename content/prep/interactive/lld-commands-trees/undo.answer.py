class Block:
    def __init__(self, spot):
        self.spot = spot

    def execute(self):
        self.before = self.spot.status
        self.spot.status = "blocked"

    def undo(self):
        self.spot.status = self.before


class Console:
    def __init__(self):
        self.done = []
        self.undone = []

    def run(self, command):
        command.execute()
        self.done.append(command)
        self.undone.clear()

    def undo(self):
        if self.done:
            command = self.done.pop()
            command.undo()
            self.undone.append(command)

    def redo(self):
        if self.undone:
            command = self.undone.pop()
            command.execute()
            self.done.append(command)
