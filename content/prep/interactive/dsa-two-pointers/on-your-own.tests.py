def _check(poles, want):
    got = biggest_banner(poles)
    assert got == want, f"It returned {got}, expected {want}"

def test_nine_poles():
    """The street from the example"""
    _check([1, 8, 6, 2, 5, 4, 8, 3, 7], 49)

def test_two_poles():
    """Two poles, and then only one"""
    _check([4, 4], 4)
    _check([9], 0)

def test_tall_neighbours():
    """Two tall poles side by side beat a wide, low banner"""
    _check([1, 1, 50, 50, 1, 1], 50)

def test_stairs():
    """Heights that only go up"""
    _check([1, 2, 3, 4, 5, 6], 9)

def test_a_long_street():
    """100,000 poles"""
    _check([5] * 100_000, 5 * 99_999)
