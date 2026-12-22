class Barrier:
    """Passes each event to its mode, and stores the mode that comes back."""
    def __init__(self):
        self.mode = Closed()
        self.log = []

    def paid(self):
        self.mode = self.mode.paid(self)

    def car_passed(self):
        self.mode = self.mode.car_passed(self)

    def hold(self):
        self.mode = self.mode.hold(self)

    def release(self):
        self.mode = self.mode.release(self)
