def _show():
    return Show(["C1", "C2", "C3"])

def _refuses(error, call, when):
    try:
        call()
    except error:
        return
    raise AssertionError(f"{when}, it should raise a {error.__name__}")

def _free(show, name, now, want):
    got = show.is_free(name, now)
    assert bool(got) == want, f"At second {now}, is_free says {got} for {name}, expected {want}"

def test_free_again_after_ten_minutes():
    """Held at second 0. At 599 it's still taken, and at 600 it's free"""
    show = _show()
    show.hold("asha", ["C1"], 0)
    _free(show, "C1", 599, False)
    _free(show, "C1", 600, True)
    show.hold("ravi", ["C1"], 600)
    _free(show, "C1", 700, False)

def test_paid_seats_stay():
    """Asha has paid. The seat is hers, also an hour later"""
    show = _show()
    show.confirm(show.hold("asha", ["C1"], 0), True, 300)
    _free(show, "C1", 3600, False)

def test_paid_too_late():
    """The money comes at second 600. The hold is over, so there's no booking"""
    show = _show()
    number = show.hold("asha", ["C1"], 0)
    _refuses(SeatTaken, lambda: show.confirm(number, True, 600), "If the hold is over")
    _free(show, "C1", 600, True)

def test_the_next_one_keeps_the_seat():
    """Asha is too late, and Ravi holds the seat now. Whatever comes for Asha, Ravi keeps it"""
    for paid in (True, False):
        show = _show()
        asha = show.hold("asha", ["C1"], 0)
        ravi = show.hold("ravi", ["C1"], 650)
        try:
            show.confirm(asha, paid, 660)
        except SeatTaken:
            pass
        assert show.seats["C1"] is not None and show.seats["C1"].user == "ravi", f"An answer for Asha came (paid={paid}), and Ravi lost the seat"
        show.confirm(ravi, True, 700)
        assert show.seats["C1"].paid, "Ravi paid in time, so the seat should be Ravi's"
