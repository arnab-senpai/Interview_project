class Saga:
    def __init__(self, steps):
        self.steps = steps
        self.stuck = []       # names of steps that couldn't be undone

    def run(self, order):
        """Returns "confirmed" or "cancelled"."""
        done = []
        for step in self.steps:
            try:
                step.do(order)
            except No:
                for earlier in reversed(done):
                    self.undo(earlier, order)
                return "cancelled"
            done.append(step)
        return "confirmed"

    def undo(self, step, order):
        for _ in range(3):
            try:
                step.undo(order)
                return
            except ConnectionError:
                pass
        self.stuck.append(step.name)
