class Job:
    def __init__(self, what):
        self.what = what
        self.worker = None      # who has it
        self.until = 0          # and until which second
        self.percent = 0
        self.done = False

    @property
    def shown(self):
        return f"{self.what}, {self.percent}%"
