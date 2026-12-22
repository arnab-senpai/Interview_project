def _check(menu, target, want):
    got = voucher_pair(menu, target)
    assert got == want, f"It returned {got}, expected {want}"

def test_the_menu():
    """220 + 280 make 500"""
    _check([120, 180, 220, 260, 280, 340], 500, (2, 4))

def test_no_pair():
    """No pair makes 510, but one makes 460"""
    _check([120, 180, 220, 260, 280, 340], 510, None)
    _check([120, 180, 220, 260, 280, 340], 460, (0, 5))

def test_not_the_same_dish():
    """One dish at 250 is not a pair, two are"""
    _check([250, 300], 500, None)
    _check([100, 250, 250], 500, (1, 2))

def test_a_long_menu():
    """100,000 dishes"""
    _check(list(range(0, 200_000, 2)), 199_998 + 199_996, (99_998, 99_999))
