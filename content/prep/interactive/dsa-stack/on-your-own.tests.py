def _check(orders, want):
    got = busy_spans(orders)
    assert got == want, f"It returned {got}, expected {want}"

def test_seven_days():
    """The seven days from the example"""
    _check([100, 80, 60, 70, 60, 75, 85], [1, 1, 1, 2, 1, 4, 6])

def test_equal_days():
    """Equal days count"""
    _check([5, 5, 5], [1, 2, 3])

def test_falling():
    """Every day is quieter than the one before"""
    _check([9, 7, 5], [1, 1, 1])

def test_no_days():
    """No days, and then one"""
    _check([], [])
    _check([3], [1])

def test_many_days():
    """100,000 days that only rise"""
    got = busy_spans(list(range(100_000)))
    assert got[-1] == 100_000 and got[0] == 1, f"The last span is {got[-1]}, expected 100,000"
