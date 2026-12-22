class Mode:
    """What happens if a mode has no opinion: nothing."""
    def paid(self, b):
        return self

    def car_passed(self, b):
        return self

    def hold(self, b):
        b.log.append("hold")
        return Held()

    def release(self, b):
        return self


class Closed(Mode):
    def paid(self, b):
        b.log.append("lift")
        return Open()


class Open(Mode):
    def car_passed(self, b):
        b.log.append("lower")
        return Closed()


class Held(Mode):
    def hold(self, b):
        return self

    def release(self, b):
        b.log.append("lower")
        return Closed()
