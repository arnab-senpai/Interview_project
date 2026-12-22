class _Parts:
    """All five parts in one object, with a diary of what was called."""
    def __init__(self, works=True):
        self.works, self.diary, self.open = works, [], {"KA-01": 2}

    def read(self, photo):
        self.diary.append("read")
        return "KA-" + photo[1:]

    def hours(self, plate):
        return self.open[plate]

    def close(self, plate):
        self.diary.append("close")
        del self.open[plate]

    def fee(self, vehicle, hours):
        return {"car": 50, "bike": 20}[vehicle] * hours

    def pay(self, fee, plate):
        self.diary.append(f"pay {fee}")
        return self.works

    def lift(self):
        self.diary.append("lift")

def _leave(parts, vehicle="car"):
    return ExitDesk(parts, parts, parts, parts, parts).leave("p01", vehicle)

def test_paid():
    """Two hours by car cost 100"""
    got = _leave(_Parts())
    assert got == "KA-01 paid 100", f"It returned {got!r}, expected 'KA-01 paid 100'"
    got = _leave(_Parts(), "bike")
    assert got == "KA-01 paid 40", f"It returned {got!r}, expected 'KA-01 paid 40'"

def test_the_order():
    """The barrier goes up only after the money is in"""
    parts = _Parts()
    _leave(parts)
    assert parts.diary[:2] == ["read", "pay 100"], f"The calls were {parts.diary}"
    assert sorted(parts.diary[2:]) == ["close", "lift"], f"The calls were {parts.diary}"

def test_payment_fails():
    """No money: the ticket stays open and the barrier stays down"""
    parts = _Parts(works=False)
    got = _leave(parts)
    assert got == "KA-01: payment failed", f"It returned {got!r}"
    assert "lift" not in parts.diary, "The barrier was lifted without a payment"
    assert parts.open == {"KA-01": 2}, "The ticket was closed without a payment"
