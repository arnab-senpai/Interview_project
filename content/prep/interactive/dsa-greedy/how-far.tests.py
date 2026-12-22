def _is(power, want):
    got = can_arrive(power)
    assert got is want, f"For {power[:8]} it returned {got}, expected {want}"

def test_arrives():
    """From hub 1 it gets straight to the end"""
    _is([2, 3, 1, 1, 4], True)
    _is([5, 0, 0, 0, 0], True)
    _is([1, 0, 4], False)

def test_gets_stuck():
    """Every route ends at hub 3, and its battery is empty"""
    _is([3, 2, 1, 0, 4, 1], False)
    _is([0, 1], False)

def test_zero_is_no_problem():
    """A zero that you can jump over, a zero at the end, and only one hub"""
    _is([2, 0, 1, 0], True)
    _is([0], True)
    _is([1, 1, 0, 1], False)

def test_long_route():
    """50,000 hubs"""
    _is([1] * 50000, True)
    _is([1] * 49998 + [0, 1], False)
