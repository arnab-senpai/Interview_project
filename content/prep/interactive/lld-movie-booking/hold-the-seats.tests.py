def _show():
    return Show(["C1", "C2", "C3", "C4", "C5"])

def _who(show, names, want):
    got = [show.seats[n].user if show.seats[n] else None for n in names]
    assert got == want, f"The seats {', '.join(names)} belong to {got}, expected {want}"

def _refuses(error, call, when):
    try:
        call()
    except error:
        return
    raise AssertionError(f"{when}, it should raise a {error.__name__}")

def test_hold_two():
    """Asha holds two seats, and the others stay free"""
    show = _show()
    number = show.hold("asha", ["C1", "C2"])
    _who(show, ["C1", "C2", "C3"], ["asha", "asha", None])
    assert show.holds.get(number) is show.seats["C1"], "The hold should be in self.holds under its number"

def test_all_or_nothing():
    """Ravi has C3. Asha wants C1, C2 and C3. Then she gets none, and C1 and C2 stay free"""
    show = _show()
    show.hold("ravi", ["C3"])
    _refuses(SeatTaken, lambda: show.hold("asha", ["C1", "C2", "C3"]), "If one seat is taken")
    _who(show, ["C1", "C2", "C3"], [None, None, "ravi"])
    show.hold("meena", ["C1", "C2"])

def test_paid():
    """The money is there: the seats are Asha's, and nobody else can hold them"""
    show = _show()
    show.confirm(show.hold("asha", ["C1"]), True)
    seat = show.seats["C1"]
    assert seat and seat.paid, "The seat should belong to a hold that is paid"
    _refuses(SeatTaken, lambda: show.hold("ravi", ["C1"]), "For a paid seat")

def test_not_paid():
    """The card was refused: the seats are free again at once"""
    show = _show()
    show.confirm(show.hold("asha", ["C1", "C2"]), False)
    _who(show, ["C1", "C2"], [None, None])

def test_confirm_works_once():
    """The payment company answers twice, or for a hold that doesn't exist"""
    show = _show()
    number = show.hold("asha", ["C1"])
    show.confirm(number, True)
    _refuses(ValueError, lambda: show.confirm(number, False), "For a hold that was confirmed already")
    _who(show, ["C1"], ["asha"])
    _refuses(ValueError, lambda: show.confirm(99, True), "For an unknown hold")
