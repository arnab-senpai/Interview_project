def _check(days, want):
    got = longest_streak(days)
    assert got == want, f"It returned {got}, expected {want}"

def test_four_in_a_row():
    """Days 1 to 4, in a jumbled list"""
    _check([100, 4, 200, 1, 3, 2], 4)

def test_repeats_count_once():
    """Two orders on day 2 don't make the run longer"""
    _check([1, 2, 2, 3], 3)

def test_no_orders():
    """No orders, and then one"""
    _check([], 0)
    _check([42], 1)

def test_two_runs():
    """The longer of two runs"""
    _check([10, 11, 1, 2, 3, 12, 13, 14, 15], 6)

def test_big_history():
    """200,000 days with one gap"""
    days = list(range(200_000, 0, -1))
    days.remove(150_000)
    _check(days, 149_999)
