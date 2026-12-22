class Car:
    def __init__(self, name, floor, last=None):
        self.name = name
        self.floor = floor
        self.last = last        # the last stop in its direction, or None

    @property
    def up(self):
        return self.last is not None and self.last >= self.floor

    @property
    def shown(self):
        return self.name
