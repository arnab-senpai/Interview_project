def _club():
    return Club(["A", "B"], 600)

def _hold(club, person, first, hours, now, want):
    code, court = club.hold(person, first, hours, now)
    assert court == want, f"{person} got court {court} for {hours} hours from {first}, expected {want}"
    return code

def _refuses(call, when):
    try:
        call()
    except ValueError:
        return
    raise AssertionError(f"{when}, it should raise a ValueError")

def test_first_free_court():
    """The first one plays on A, the second on B, and later A is free again"""
    club = _club()
    codes = [_hold(club, "asha", 17, 2, 0, "A"), _hold(club, "ravi", 18, 1, 0, "B"), _hold(club, "meena", 19, 2, 0, "A")]
    assert len(set(codes)) == 3, f"The codes are {codes}, and all should be different"

def test_all_hours_on_one_court():
    """A is taken at 17, and B at 18. Nobody can play from 17 to 19, and nothing is left behind"""
    club = _club()
    _hold(club, "asha", 17, 1, 0, "A")
    _hold(club, "ravi", 17, 2, 0, "B")
    code = _hold(club, "meena", 18, 1, 0, "A")
    _refuses(lambda: club.hold("anil", 16, 3, 0), "If no court is free for all hours")
    _hold(club, "anil", 16, 1, 0, "A")
    _hold(club, "sara", 19, 1, 0, "A")

def test_hold_ends():
    """Held at second 0. At 599 the hour is taken, and at 600 it's free"""
    club = Club(["A"], 600)
    code = _hold(club, "asha", 17, 1, 0, "A")
    _refuses(lambda: club.hold("ravi", 17, 1, 599), "While the hold still counts")
    _refuses(lambda: club.confirm(code, 600), "If the hold is over")
    _hold(club, "ravi", 17, 1, 600, "A")

def test_confirm():
    """Paid at second 300. An hour later it still counts, and the code can't be used again"""
    club = Club(["A"], 600)
    code = _hold(club, "asha", 17, 1, 0, "A")
    club.confirm(code, 300)
    _refuses(lambda: club.hold("ravi", 17, 1, 3600), "For an hour that's paid")
    _refuses(lambda: club.confirm(code, 400), "For a used code")
    _refuses(lambda: club.confirm("nonsense", 400), "For an unknown code")

def test_cancel():
    """The hours are free at once, before and after paying. A second cancel is refused"""
    for pay in (False, True):
        club = Club(["A"], 600)
        code = _hold(club, "asha", 17, 3, 0, "A")
        if pay:
            club.confirm(code, 100)
        club.cancel(code)
        _refuses(lambda: club.cancel(code), "For a booking that was cancelled")
        _refuses(lambda: club.confirm(code, 200), "If you pay after cancelling")
        _hold(club, "ravi", 17, 3, 200, "A")

def test_an_old_cancel_takes_nothing_away():
    """Asha's hold ran out, and Ravi has the hour now. Asha cancels, and Ravi keeps it"""
    club = Club(["A"], 600)
    old = _hold(club, "asha", 17, 1, 0, "A")
    _hold(club, "ravi", 17, 1, 700, "A")
    _refuses(lambda: club.cancel(old), "If somebody else has the hour now")
    _refuses(lambda: club.hold("meena", 17, 1, 800), "Ravi's hold still counts, so")
