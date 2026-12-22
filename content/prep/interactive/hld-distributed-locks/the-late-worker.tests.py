def _take(lock, who, now, free, seconds=30):
    got = lock.take(who, now, seconds)
    what = "the lock is free, so it should get a number" if free else "somebody else has the lock, so it should get None"
    assert (got is not None) == free, f"{who} at second {now}: it returned {got}, but {what}"
    return got

def test_only_one_has_it():
    """A has the lock for 30 seconds. B gets it at second 30, and not at 29"""
    lock = Lock()
    _take(lock, "A", 0, True)
    _take(lock, "B", 1, False)
    _take(lock, "B", 29, False)
    _take(lock, "B", 30, True)
    _take(lock, "A", 40, False)

def test_the_owner_can_stay():
    """A takes it again at second 20. Now it's A's until second 50"""
    lock = Lock()
    _take(lock, "A", 0, True)
    _take(lock, "A", 20, True)
    _take(lock, "B", 45, False)
    _take(lock, "B", 50, True)

def test_every_owner_has_a_higher_number():
    """A gets 1, B gets 2, and then A gets 3"""
    lock = Lock()
    got = [lock.take("A", 0, 30), lock.take("B", 30, 30), lock.take("A", 60, 30)]
    assert got == [1, 2, 3], f"The numbers are {got}, expected [1, 2, 3]"

def test_staying_keeps_the_number():
    """If the owner stays, the number stays. A refused try doesn't use one up"""
    lock = Lock()
    got = [lock.take("A", 0, 30), lock.take("A", 20, 30), lock.take("B", 25, 30), lock.take("B", 50, 30)]
    assert got == [1, 1, None, 2], f"It returned {got}, expected [1, 1, None, 2]"

def test_own_lock_but_too_late():
    """A comes back at second 40, and nobody had it in between. It's still a new start, with a new number"""
    lock = Lock()
    got = [lock.take("A", 0, 30), lock.take("A", 40, 30)]
    assert got == [1, 2], f"It returned {got}, expected [1, 2]"

def test_tuesday():
    """B has paid with number 2. When A wakes up with number 1, nothing is paid"""
    payouts = Payouts()
    got = [payouts.pay(1, "ravi"), payouts.pay(2, "meena"), payouts.pay(1, "meena")]
    assert payouts.paid == ["ravi", "meena"], f"Paid: {payouts.paid}, expected Ravi and Meena once each"
    assert got == [True, True, False], f"It returned {got}, expected [True, True, False]"

def test_the_owner_pays_many():
    """The same number may pay as often as it likes"""
    payouts = Payouts()
    got = [payouts.pay(2, r) for r in ("ravi", "meena", "anil")]
    assert got == [True, True, True], f"It returned {got}, expected three times True"
