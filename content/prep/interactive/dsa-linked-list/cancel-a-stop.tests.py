def _check(route, order, want):
    got = vals(cancel(chain(*route), order))
    assert got == want, f"Cancel {order} on {list(route)}: the route is {got}, expected {want}"

def test_in_the_middle():
    """B and C are in the middle of A B C D"""
    _check("ABCD", "C", ["A", "B", "D"])
    _check("ABCD", "B", ["A", "C", "D"])

def test_the_last_one():
    """D is the last stop"""
    _check("ABCD", "D", ["A", "B", "C"])

def test_not_on_the_route():
    """X isn't there, so nothing changes"""
    _check("ABC", "X", ["A", "B", "C"])
    _check("ABCD", "D", ["A", "B", "C"])

def test_the_first_one():
    """A is the first stop"""
    _check("ABC", "A", ["B", "C"])

def test_the_only_one():
    """The route has only this stop"""
    _check("A", "A", [])

def test_an_empty_route():
    """There are no stops at all"""
    got = cancel(None, "A")
    assert got is None, f"It returned {got}, expected None"
    _check("A", "A", [])
