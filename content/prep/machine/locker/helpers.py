DAY = 24 * 60 * 60


class Clock:
    """The time in whole seconds. Tests move it by hand."""

    def __init__(self):
        self.at = 0

    def __call__(self):
        return self.at


class Messages:
    """Remembers the code each parcel was sent. It can fail, or do something else while it sends."""

    def __init__(self):
        self.codes = {}
        self.broken = False
        self.meanwhile = None

    def __call__(self, parcel_id, code):
        if self.meanwhile:
            action, self.meanwhile = self.meanwhile, None
            action()
        if self.broken:
            raise ConnectionError("the message could not be sent")
        self.codes[parcel_id] = code


class _Entry:
    """Your class, with a clear message for a method that is not there yet."""

    def __init__(self, target):
        self.__dict__["_target"] = target

    def __getattr__(self, name):
        if not hasattr(self._target, name):
            raise AssertionError(f"{type(self._target).__name__} has no method {name}() yet")
        return getattr(self._target, name)


def new_station(*sizes, codes=None):
    """A station with one locker for each size given, its clock and its messages."""
    if "LockerStation" not in globals():
        raise AssertionError("Your file has no class named LockerStation yet")
    clock, sent = Clock(), Messages()
    row = iter(codes or (f"{n:06d}" for n in range(100001, 999999)))
    station = _Entry(LockerStation(clock, sent, lambda: next(row)))
    ids = [station.add_locker(s) for s in sizes]
    return station, clock, sent, ids


def expect(what, got, wanted):
    assert got == wanted, f"{what}: got {got!r}, expected {wanted!r}"


def refused(why, action):
    """The action must raise LockerError."""
    if "LockerError" not in globals():
        raise AssertionError("Your file has no class named LockerError yet")
    try:
        action()
    except LockerError:
        return
    raise AssertionError(f"The station should refuse this with LockerError: {why}")
