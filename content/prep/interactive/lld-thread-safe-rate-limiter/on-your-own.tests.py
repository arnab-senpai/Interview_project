def _play(tries, max_wrong=3, within=600, locked_for=900):
    """tries: (user, correct, second, what we expect)"""
    guard = LoginGuard(max_wrong, within, locked_for)
    for user, correct, now, want in tries:
        got = guard.login(user, correct, now)
        assert got == want, f"{user} at second {now} with a {'right' if correct else 'wrong'} password: it returned {got}, expected {want}"

def test_right_and_wrong():
    """A wrong try, and then the right password"""
    _play([("asha", False, 0, "wrong"), ("asha", True, 5, "in")])

def test_locked_after_three():
    """After three wrong tries even the right password doesn't help"""
    _play([("asha", False, 0, "wrong"), ("asha", False, 1, "wrong"), ("asha", False, 2, "wrong"),
           ("asha", True, 3, "locked"), ("asha", False, 4, "locked")])

def test_the_lock_ends():
    """Locked at second 2 for 900 seconds. At 901 still locked, and at 902 not any more"""
    _play([("asha", False, t, "wrong") for t in (0, 1, 2)]
          + [("asha", True, 901, "locked"), ("asha", True, 902, "in")])

def test_start_again_at_zero():
    """After the lock, there are three new tries, even if the old ones are recent"""
    _play([("asha", False, t, "wrong") for t in (0, 1, 2)]
          + [("asha", False, t, "wrong") for t in (12, 13, 14)] + [("asha", True, 15, "locked")], locked_for=10)

def test_old_tries_do_not_count():
    """Two wrong ones at the start, and one ten minutes later: that isn't three within ten minutes"""
    _play([("asha", False, 0, "wrong"), ("asha", False, 1, "wrong"), ("asha", False, 600, "wrong"),
           ("asha", True, 600, "in")])

def test_success_forgets():
    """Two wrong, one right, two wrong: not locked"""
    _play([("asha", False, 0, "wrong"), ("asha", False, 1, "wrong"), ("asha", True, 2, "in"),
           ("asha", False, 3, "wrong"), ("asha", False, 4, "wrong"), ("asha", True, 5, "in")])

def test_other_users():
    """Asha is locked, and Ravi isn't"""
    _play([("asha", False, t, "wrong") for t in (0, 1, 2)] + [("ravi", True, 3, "in"), ("asha", True, 3, "locked")])
