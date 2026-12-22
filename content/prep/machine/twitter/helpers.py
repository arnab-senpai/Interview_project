from time import perf_counter


class Clock:
    """The time in whole seconds. Tests move it by hand."""

    def __init__(self):
        self.at = 1000

    def __call__(self):
        return self.at


class _Entry:
    """Your class, with a clear message for a method that is not there yet."""

    def __init__(self, target):
        self.__dict__["_target"] = target

    def __getattr__(self, name):
        if not hasattr(self._target, name):
            raise AssertionError(f"{type(self._target).__name__} has no method {name}() yet")
        return getattr(self._target, name)


def new_app(*people):
    """An app with these people registered, and its clock."""
    if "Twitter" not in globals():
        raise AssertionError("Your file has no class named Twitter yet")
    clock = Clock()
    app = _Entry(Twitter(clock))
    for p in people:
        app.register(p)
    return app, clock


def say(app, clock, user, text):
    """Post one second later than the last thing that happened."""
    clock.at += 1
    return app.post(user, text)


def texts(app, user, limit=10):
    rows = app.timeline(user, limit)
    assert rows is not None, "timeline() returned None, expected a list"
    return [r["text"] for r in rows]


def expect(what, got, wanted):
    assert got == wanted, f"{what}: got {got!r}, expected {wanted!r}"


def refused(why, action):
    """The action must raise TwitterError."""
    if "TwitterError" not in globals():
        raise AssertionError("Your file has no class named TwitterError yet")
    try:
        action()
    except TwitterError:
        return
    raise AssertionError(f"This should be refused with TwitterError: {why}")
