class Saga:
    def __init__(self, steps):
        self.steps = steps
        self.stuck = []       # names of steps that couldn't be undone

    def run(self, order):
        """Returns "confirmed" or "cancelled"."""
        for step in self.steps:
            step.do(order)

    def undo(self, step, order):
        step.undo(order)
