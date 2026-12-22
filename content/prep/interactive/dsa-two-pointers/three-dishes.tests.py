def _check(prices, target, want):
    got = combos(prices, target)
    assert sorted(got) == want, f"It returned {got}, expected {want}"

def test_two_combos():
    """Two ways to spend 600"""
    _check([300, 100, 200, 150, 350], 600, [[100, 150, 350], [100, 200, 300]])

def test_no_combo():
    """Nothing fits 5, and then two dishes are not enough"""
    _check([1, 2, 3], 6, [[1, 2, 3]])
    _check([1, 2, 3], 5, [])
    _check([300, 300], 600, [])

def test_equal_first_prices():
    """Two dishes at 100: the combo is listed once"""
    _check([100, 100, 200, 300], 600, [[100, 200, 300]])

def test_equal_second_prices():
    """Equal prices in the middle and at the end"""
    _check([100, 200, 200, 200, 300, 300], 600, [[100, 200, 300], [200, 200, 200]])

def test_a_big_menu():
    """600 dishes"""
    got = combos(list(range(600)), 30)
    assert len(got) == 75 and len({tuple(c) for c in got}) == 75, f"It found {len(got)} combos, expected 75"
