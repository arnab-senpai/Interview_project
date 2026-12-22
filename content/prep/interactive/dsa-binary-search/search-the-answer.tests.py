_PILES = [30, 11, 23, 4, 20]

def _check(piles, h, want):
    got = min_speed(piles, h)
    assert got == want, f"With {h} hours it returned {got}, expected {want}"

def test_hours():
    """At speed 10 the piles take 3 + 2 + 3 + 1 + 2 hours"""
    got = hours_at(_PILES, 10)
    assert got == 11, f"It returned {got}, expected 11"

def test_exact_hours():
    """A pile that fits exactly doesn't take an extra hour"""
    got = hours_at([20, 10], 10)
    assert got == 3, f"It returned {got}, expected 3"

def test_six_hours():
    """Six hours for five piles"""
    _check(_PILES, 6, 23)

def test_no_slack():
    """Five hours for five piles: the largest pile decides"""
    _check(_PILES, 5, 30)

def test_lots_of_time():
    """So much time that speed 1 is enough"""
    _check(_PILES, 88, 1)
    _check(_PILES, 87, 2)

def test_huge_piles():
    """Piles of up to a billion orders: far too many speeds to try one by one"""
    _check([1_000_000_000, 999_999_999], 4, 500_000_000)
