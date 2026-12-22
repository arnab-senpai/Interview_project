def _middle(values, want):
    got = middle(chain(*values))
    got = got and got.val
    assert got == want, f"The middle of {list(values)} is {got}, expected {want}"

def _loop(head, want):
    got = has_loop(head)
    assert got is want, f"It returned {got}, expected {want}"

def test_odd():
    """The middle of five and of three"""
    _middle("ABCDE", "C")
    _middle("ABC", "B")

def test_even():
    """With four stops, it's the third"""
    _middle("ABCD", "C")
    _middle("AB", "B")

def test_very_short():
    """One stop, and none"""
    _middle("A", "A")
    _middle("", None)
    _middle("AB", "B")

def test_a_loop():
    """The last stop points back into the route"""
    _loop(looped("ABCDE", 1), True)
    _loop(looped("ABCD", 0), True)

def test_no_loop():
    """Routes that end"""
    for values in ("ABCD", "ABC", "A", ""):
        _loop(chain(*values), False)

def test_same_values():
    """Four stops at the same address, and no loop"""
    _loop(chain("A", "A", "A", "A"), False)

def test_points_to_itself():
    """One stop whose arrow points to itself"""
    _loop(looped("A", 0), True)
