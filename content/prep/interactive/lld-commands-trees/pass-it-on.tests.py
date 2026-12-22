def _who(chain, amount, want, *plate):
    got = chain.handle(amount, *plate)
    assert got == want, f"For {amount} rupees it returned {got!r}, expected {want!r}"

def _three(*plate):
    return Approver("attendant", 100, Approver("supervisor", 1000, Approver("manager", 50000)))

def test_who_approves():
    """Exactly at the limit still counts"""
    for amount, want in ((60, "attendant"), (100, "attendant"), (101, "supervisor"), (1000, "supervisor"), (9000, "manager")):
        _who(_three(), amount, want)

def test_nobody():
    """More than even the manager may approve"""
    try:
        got = _three().handle(50001)
    except ValueError:
        return
    raise AssertionError(f"For 50001 rupees it returned {got!r}, expected a ValueError")

def test_fraud():
    """A bad plate is refused, and nobody else is asked"""
    asked = []
    class Next:
        def handle(self, amount, plate):
            asked.append(plate)
            return "asked"
    check = FraudCheck({"KA-13"}, Next())
    _who(check, 50, "refused", "KA-13")
    assert asked == [], "The next one was asked about a bad plate"
    _who(check, 50, "asked", "KA-01")

def test_day_shift():
    """Fraud check, attendant, supervisor, manager"""
    for amount, plate, want in ((60, "KA-01", "attendant"), (450, "KA-01", "supervisor"), (2000, "KA-01", "manager"), (60, "KA-66", "refused")):
        _who(day_shift(), amount, want, plate)

def test_night_shift():
    """At night, the manager does the supervisor's work"""
    for amount, plate, want in ((60, "KA-01", "attendant"), (450, "KA-01", "manager"), (60, "KA-66", "refused")):
        _who(night_shift(), amount, want, plate)
