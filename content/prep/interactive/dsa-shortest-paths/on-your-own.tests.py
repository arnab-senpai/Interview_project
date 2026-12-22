def _is(heights, want):
    got = easiest_way(heights)
    assert got == want, f"For {heights if len(heights) < 6 else 'the big map'} it returned {got}, expected {want}"

def test_small_map():
    """Over 1, 3, 5, 3, 5"""
    _is([[1, 2, 2], [3, 8, 2], [5, 3, 5]], 2)

def test_a_long_way_round():
    """All blocks on the long way are flat"""
    _is([[1, 9, 1, 1, 1], [1, 9, 1, 9, 1], [1, 9, 1, 9, 1], [1, 1, 1, 9, 1]], 0)

def test_not_the_sum():
    """Many small steps are better than one big one"""
    _is([[1, 2, 3], [9, 9, 4], [9, 9, 5]], 1)

def test_one_block():
    """You're there already. And one row leaves no choice"""
    _is([[7]], 0)
    _is([[1, 10, 6]], 9)

def test_has_to_go_back():
    """The way also leads up and to the left"""
    _is([[1, 5, 1, 1, 1], [1, 5, 1, 5, 1], [1, 1, 1, 5, 1], [9, 9, 9, 9, 1]], 0)

def test_big_map():
    """100 × 100 blocks"""
    _is([[(r * 7 + c * 13) % 10 for c in range(100)] for r in range(100)], 3)
