class Mode:
    """What happens if a mode has no opinion: nothing."""
    def paid(self, b):
        return self

    def car_passed(self, b):
        return self

    def hold(self, b):
        return self

    def release(self, b):
        return self


class Closed(Mode):
    pass


class Open(Mode):
    pass
