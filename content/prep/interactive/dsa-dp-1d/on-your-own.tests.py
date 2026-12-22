def _is(orders, want):
    got = longest_climb(orders)
    assert got == want, f"For {orders if len(orders) < 20 else 'the long list'} it returned {got}, expected {want}"

def test_four_days():
    """2, 3, 7, 18"""
    _is([10, 9, 2, 5, 3, 7, 101, 18], 4)

def test_the_end_is_not_the_best():
    """The longest climb ends before the last day"""
    _is([1, 2, 3, 4, 0], 4)
    _is([5, 6, 7, 1, 2], 3)

def test_same_number():
    """The same number again isn't a climb"""
    _is([7, 7, 7], 1)
    _is([1, 3, 3, 4], 3)

def test_only_down():
    """Then every day stands alone"""
    _is([5, 4, 3], 1)
    _is([], 0)

def test_big_start():
    """A big number at the beginning doesn't help"""
    _is([90, 1, 2, 91, 3, 4, 5], 5)

def test_many_days():
    """2,000 days"""
    _is([(k * 37) % 1000 + k for k in range(2000)], longest_climb_check([(k * 37) % 1000 + k for k in range(2000)]))

def longest_climb_check(orders):
    from bisect import bisect_left
    ends = []
    for n in orders:
        k = bisect_left(ends, n)
        ends[k:k + 1] = [n]
    return len(ends)
