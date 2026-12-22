def _is(charge, cost, want):
    got = start_hub(charge, cost)
    assert got == want, f"It returned {got}, expected {want}"

def test_one_start():
    """Only hub 3 works"""
    _is([1, 2, 3, 4, 5], [3, 4, 5, 1, 2], 3)

def test_impossible():
    """There's less charge than cost"""
    _is([2, 3, 4], [3, 4, 3], -1)
    _is([0], [1], -1)

def test_exactly_enough():
    """The battery is empty at the end, and that's fine"""
    _is([1, 1, 1], [1, 1, 1], 0)
    _is([0, 2], [1, 1], 1)

def test_many_hubs():
    """100,000 hubs, and only the last one works"""
    n = 100000
    _is([0] * (n - 1) + [n], [1] * n, n - 1)
