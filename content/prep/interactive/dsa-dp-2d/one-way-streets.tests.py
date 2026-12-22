def _is(delay, want):
    got = least_delay(delay)
    assert got == want, f"For {delay if len(delay) < 6 else 'the big map'} it returned {got}, expected {want}"

def test_least():
    """The cheapest next block isn't always right"""
    _is([[3, 1, 4], [6, 8, 1], [2, 5, 2]], 11)
    _is([[1, 9, 1], [1, 1, 9], [9, 1, 1]], 5)
    _is([[1, 1, 50], [2, 90, 1], [2, 2, 1]], 8)

def test_one_row_or_column():
    """There's only one way"""
    _is([[1, 2, 3]], 6)
    _is([[1], [2], [3]], 6)
    _is([[7]], 7)

def test_big_map():
    """200 × 200 blocks with one minute each"""
    _is([[1] * 200 for _ in range(200)], 399)

def test_closed():
    """Round the closed blocks"""
    _is([[1, None, 1], [1, 5, 1], [1, None, 1]], 9)
    _is([[1, 1, 1], [None, None, 1], [1, 1, 1]], 5)

def test_no_way():
    """A wall right across, or a closed start"""
    _is([[1, 1], [None, None], [1, 1]], -1)
    _is([[None, 1], [1, 1]], -1)
    _is([[1, None], [None, 1]], -1)
