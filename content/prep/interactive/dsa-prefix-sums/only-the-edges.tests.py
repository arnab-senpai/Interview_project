def _check(days, offers, want):
    got = discounts(days, offers)
    assert got == want, f"It returned {got}, expected {want}"

def test_two_offers():
    """Two offers that overlap"""
    _check(6, [(1, 3, 20), (2, 5, 10)], [0, 20, 30, 30, 10, 10])

def test_up_to_the_last_day():
    """An offer for every day, and one for the last day only"""
    _check(3, [(0, 2, 5), (2, 2, 1)], [5, 5, 6])

def test_no_offers():
    """No offers"""
    _check(2, [], [0, 0])

def test_many_offers():
    """50,000 offers, each for 50,000 days"""
    got = discounts(50_000, [(0, 49_999, 1)] * 50_000)
    assert len(got) == 50_000 and set(got) == {50_000}, "Every day should have a discount of 50,000"
