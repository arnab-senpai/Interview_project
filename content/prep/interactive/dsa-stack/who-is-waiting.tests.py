def _check(orders, want):
    got = days_until_busier(orders)
    assert got == want, f"It returned {got}, expected {want}"

def test_eight_days():
    """The eight days from the lesson"""
    _check([73, 74, 75, 71, 69, 72, 76, 73], [1, 1, 4, 2, 1, 1, 0, 0])

def test_equal_is_not_busier():
    """Equal is not busier, but the day after is"""
    _check([5, 5, 6], [2, 1, 0])

def test_always_falling():
    """Every day is quieter, until the last one answers them all"""
    _check([9, 7, 5, 10], [3, 2, 1, 0])

def test_many_days():
    """100,000 days that fall, and then one busy day"""
    n = 100_000
    got = days_until_busier([*range(n, 0, -1), n + 1])
    assert got[0] == n and got[-2:] == [1, 0], f"It starts with {got[0]} and ends with {got[-2:]}"
