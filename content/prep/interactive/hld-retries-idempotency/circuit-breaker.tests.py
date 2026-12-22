def _broken(at=4):
    """A breaker that has just seen its fifth failure, at second `at`."""
    breaker = Breaker()
    for k in range(5):
        breaker.record(False, at - 4 + k)
    return breaker

def _allows(breaker, now, want):
    got = breaker.allow(now)
    assert got is want, f"At second {now}, allow returned {got}, expected {want}"

def test_opens_after_five():
    """Four failures: still closed. Five: open"""
    breaker = Breaker()
    for k in range(4):
        breaker.record(False, k)
    _allows(breaker, 4, True)
    breaker.record(False, 4)
    _allows(breaker, 5, False)

def test_success_resets():
    """Four failures, a success, four failures: never five in a row"""
    breaker = Breaker()
    for ok in [False] * 4 + [True] + [False] * 4:
        breaker.record(ok, 1)
    _allows(breaker, 2, True)
    breaker.record(False, 2)
    _allows(breaker, 3, False)

def test_one_test_call():
    """Open since second 4: refused at 18, one test at 19, and nobody else"""
    breaker = _broken()
    _allows(breaker, 18, False)
    _allows(breaker, 19, True)
    _allows(breaker, 19, False)
    _allows(breaker, 20, False)

def test_closes_again():
    """The test works, so everyone may call again"""
    breaker = _broken()
    _allows(breaker, 10, False)
    _allows(breaker, 19, True)
    breaker.record(True, 20)
    _allows(breaker, 20, True)
    breaker.record(False, 21)
    _allows(breaker, 21, True)

def test_failed_test_waits_again():
    """The test fails at second 20, so the next one is at 35"""
    breaker = _broken()
    _allows(breaker, 19, True)
    breaker.record(False, 20)
    _allows(breaker, 34, False)
    _allows(breaker, 35, True)
