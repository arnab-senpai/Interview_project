def _people(accounts, want):
    got = people(accounts)
    assert got == want, f"For {accounts} it returned {got}, expected {want}"

def test_two_people():
    """The first and the third account share an email"""
    _people([["98-1", "a@x"], ["98-2"], ["a@x", "b@x"]], [["98-1", "a@x", "b@x"], ["98-2"]])

def test_it_goes_on():
    """The last account brings two groups together"""
    _people([["a", "b"], ["c", "d"], ["e"], ["d", "a"]], [["a", "b", "c", "d"], ["e"]])

def test_nobody_shares():
    """Three accounts and three people"""
    _people([["c"], ["a"], ["b"]], [["a"], ["b"], ["c"]])
    _people([], [])

def test_same_account_twice():
    """Each detail is there only once"""
    _people([["a", "b"], ["b", "a"], ["a"]], [["a", "b"]])

def test_many_accounts():
    """20,000 accounts, and each one shares a detail with the next"""
    got = people([[f"{k:05d}", f"{k + 1:05d}"] for k in range(20000)])
    assert len(got) == 1 and len(got[0]) == 20001, f"It returned {len(got)} people, expected 1"
