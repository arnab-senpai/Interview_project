def _is(got, want, what):
    assert got == want, f"For {what} it returned {got}, expected {want}"

def test_best():
    """Not simply every second one"""
    for bonus, want in (([40, 90, 60, 30, 80, 20], 180), ([5, 1, 1, 5], 10), ([10, 100, 10], 100), ([2, 7, 9, 3, 1], 12)):
        _is(best_bonus(bonus), want, bonus)

def test_short_evenings():
    """No slot, one slot, two slots"""
    for bonus, want in (([], 0), ([7], 7), ([3, 8], 8), ([8, 3], 8)):
        _is(best_bonus(bonus), want, bonus)

def test_long_evening():
    """5,000 slots. Trying everything would never end"""
    _is(best_bonus([5] * 5000), 12500, "5,000 slots with 5 each")

def test_circle():
    """The first and the last one are neighbours now"""
    for bonus, want in (([2, 3, 2], 3), ([1, 2, 3, 1], 4), ([90, 10, 10, 80], 100), ([7], 7), ([3, 8], 8)):
        _is(best_circle(bonus), want, bonus)
