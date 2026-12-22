def _is(values, total, want):
    got = fewest(values, total)
    assert got == want, f"For {total} with {values} it returned {got}, expected {want}"

def test_fewest():
    """Easy ones, and nothing at all"""
    _is([10, 30, 40], 40, 1)
    _is([10, 30, 40], 80, 2)
    _is([10, 30, 40], 0, 0)

def test_big_first_is_wrong():
    """30 + 30 is better than 40 + 10 + 10"""
    _is([10, 30, 40], 60, 2)
    _is([1, 15, 25], 30, 2)

def test_not_possible():
    """25 can't be paid with these"""
    _is([10, 30, 40], 25, -1)
    _is([50], 20, -1)

def test_large_total():
    """20,000 rupees"""
    _is([7, 30, 50], 20000, 400)

def test_which():
    """The right total, and as few as possible"""
    for values, total, count in (([10, 30, 40], 60, 2), ([1, 15, 25], 31, 3), ([10, 30], 10, 1), ([10, 30], 25, 0), ([10], 0, 0)):
        got = which_ones(values, total)
        assert isinstance(got, list), f"It returned {got}, expected a list"
        assert len(got) == count and (not count or sum(got) == total), f"For {total} with {values} it returned {got}, expected {count} vouchers"
        assert set(got) <= set(values), f"{got} has a voucher that doesn't exist"
