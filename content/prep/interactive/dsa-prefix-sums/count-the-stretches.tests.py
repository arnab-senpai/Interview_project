def _check(amounts, target, want):
    got = count_stretches(amounts, target)
    assert got == want, f"It returned {got}, expected {want}"

def test_in_the_middle():
    """[1, 2, 3, 9] and 5: only 2 + 3"""
    _check([1, 2, 3, 9], 5, 1)

def test_none():
    """Nothing adds up to 100, but one stretch adds up to 12"""
    _check([1, 2, 3, 9], 100, 0)
    _check([1, 2, 3, 9], 12, 1)

def test_whole_list():
    """[3, 4] and 7: the whole list"""
    _check([3, 4], 7, 1)

def test_refunds():
    """With a refund of 2, there are three ways to get 7"""
    _check([3, 4, -2, 5, 2], 7, 3)

def test_zeros():
    """[0, 0] and 0: each one, and both together"""
    _check([0, 0], 0, 3)

def test_a_long_day():
    """100,000 payments of 1"""
    _check([1] * 100_000, 100, 99_901)
