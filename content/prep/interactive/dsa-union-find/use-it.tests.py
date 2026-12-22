def _is(got, want):
    assert got == want, f"It returned {got}, expected {want}"

def test_first_one():
    """The first cable that brings nothing new, and not the last one"""
    _is(useless_cable(3, [[0, 1], [1, 2], [0, 2]]), [0, 2])
    _is(useless_cable(4, [[0, 1], [1, 0], [2, 3], [3, 2]]), [1, 0])

def test_none():
    """Every cable was good for something"""
    _is(useless_cable(4, [[0, 1], [2, 3]]), None)
    _is(useless_cable(2, []), None)

def test_missing():
    """Useless cables don't help"""
    _is(cables_missing(4, [[0, 1], [2, 3]]), 1)
    _is(cables_missing(5, [[0, 1], [1, 2], [0, 2]]), 2)
    _is(cables_missing(3, []), 2)
    _is(cables_missing(1, []), 0)
