def _run(events, log, mode):
    b = Barrier()
    for e in events.split():
        getattr(b, e)()
        assert b.mode is not None, f"After {e} the barrier has no mode. Each method has to return one"
    assert b.log == log, f"For {events}, the log is {b.log}, expected {log}"
    got = type(b.mode).__name__
    assert got == mode, f"For {events}, the mode is {got}, expected {mode}"

def test_a_normal_exit():
    """Paid, driven through, and the next one"""
    _run("paid", ["lift"], "Open")
    _run("paid car_passed paid", ["lift", "lower", "lift"], "Open")

def test_ignored_events():
    """A second payment, and a car at a closed barrier"""
    _run("paid paid", ["lift"], "Open")
    _run("car_passed release paid car_passed", ["lift", "lower"], "Closed")

def test_hold_and_release():
    """Hold a closed barrier, then let go"""
    _run("hold", ["hold"], "Held")
    _run("hold release paid", ["hold", "lower", "lift"], "Open")

def test_hold_when_open():
    """Hold also works when the barrier is open"""
    _run("paid hold", ["lift", "hold"], "Held")

def test_held_ignores_cars():
    """While it's held, payments and cars change nothing"""
    _run("hold paid car_passed car_passed", ["hold"], "Held")

def test_hold_twice():
    """The button is pressed twice"""
    _run("hold hold release", ["hold", "lower"], "Closed")
