def _show(says=True):
    clock = Clock()
    seats, bank = Seats(["C3", "C4", "C5"]), Bank(clock, says)
    return Show(seats, bank, clock), seats, bank

def _watch(show, thing, method):
    """Remembers whether the show's lock was closed each time the method was called."""
    seen, real = [], getattr(thing, method)
    def call(*args):
        seen.append(show.lock.closed)
        return real(*args)
    setattr(thing, method, call)
    return seen

def test_hold_and_confirm_locked():
    """The lock is closed while seats are held and while they're confirmed"""
    show, seats, _ = _show()
    held, confirmed = _watch(show, seats, "hold"), _watch(show, seats, "confirm")
    show.book("asha", ["C3", "C4"])
    assert held == [True], "The seats were held while the lock was open"
    assert confirmed == [True], "The seats were confirmed while the lock was open"
    assert not show.lock.closed, "The lock is still closed after book"

def test_booked_or_not():
    """True when the seats are booked. False when one was taken. And then the bank isn't asked"""
    show, seats, bank = _show()
    got = [show.book("asha", ["C3", "C4"]), show.book("ravi", ["C4", "C5"])]
    assert got == [True, False], f"It returned {got}, expected [True, False]"
    assert bank.asked == 1, f"The bank was asked {bank.asked} times. Ravi mustn't pay for a seat that was taken"
    assert not show.lock.closed, "The lock is still closed after an error. Use with self.lock"
    assert seats.by_name["C5"] is None, "Ravi got no booking, and C5 is blocked"

def test_card_refused():
    """The bank says no: it returns False, and the seats are free again"""
    show, seats, _ = _show(says=False)
    got = show.book("asha", ["C3"])
    assert got is False, f"It returned {got}, expected False"
    assert seats.by_name["C3"] is None, "The seat should be free again"

def test_nobody_waits_for_the_bank():
    """While Asha pays, Ravi books other seats, and tries hers"""
    show, seats, bank = _show()
    paying = _watch(show, bank, "pay")
    pay, inner = bank.pay, []
    def busy(user):
        if user == "asha":
            if not show.lock.closed:
                inner.append(show.book("ravi", ["C5"]))
                inner.append(show.book("ravi", ["C4"]))
        return pay(user)
    bank.pay = busy
    got = show.book("asha", ["C3", "C4"])
    assert paying and not any(paying), "The lock was closed while somebody was paying. Everybody waits for three minutes"
    assert inner == [True, False], f"While Asha pays, Ravi gets {inner}, expected [True, False]: C5 is free, and C4 is held"
    assert got is True, f"Asha gets {got}, expected True"
    assert show.lock.used >= 2, "Close the lock twice: once for holding, and once for confirming"
