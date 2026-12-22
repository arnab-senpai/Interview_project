def _check(orders, count, want):
    got = compact(orders)
    assert orders == want, f"The list is now {orders}, expected {want}"
    assert got == count, f"It returned {got}, expected {count}"

def test_seven_orders():
    """Three of seven are cancelled"""
    _check([41, 0, 0, 57, 0, 63, 72], 4, [41, 57, 63, 72, 0, 0, 0])

def test_nothing_cancelled():
    """Nothing to do"""
    _check([41, 57], 2, [41, 57])

def test_all_cancelled():
    """All cancelled, and then an empty list"""
    _check([0, 0], 0, [0, 0])
    _check([], 0, [])
    _check([0, 9], 1, [9, 0])

def test_the_same_list():
    """100,000 orders, every second one cancelled"""
    orders = [k if k % 2 else 0 for k in range(100_000)]
    got = compact(orders)
    assert got == 50_000, f"It returned {got}, expected 50,000"
    assert orders[:3] == [1, 3, 5] and orders[50_000:] == [0] * 50_000
