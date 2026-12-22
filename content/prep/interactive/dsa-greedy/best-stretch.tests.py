def _is(days, want):
    got = best_stretch(days)
    assert got == want, f"For {days[:9]} it returned {got}, expected {want}"

def test_best():
    """40 - 10 + 20 + 10 is 60. One bad day is worth it"""
    _is([-20, 10, -30, 40, -10, 20, 10, -50], 60)
    _is([50, -60, 40, 30], 70)

def test_all_negative():
    """Only bad days: the least bad one"""
    _is([-30, -10, -20], -10)

def test_one_day():
    """One day, good or bad"""
    _is([7], 7)
    _is([-7], -7)

def test_many_days():
    """100,000 days"""
    _is([3, -1] * 50000, 100001)
