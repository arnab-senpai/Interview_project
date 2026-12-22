def _picks(balancer, want):
    got = balancer.pick().name
    assert got == want, f"It picked {got}, expected {want}"

def test_fewest_open():
    """The server with the fewest open requests, and the first one if two are equal"""
    _picks(Balancer([Server("A", 5), Server("B", 2), Server("C", 7)]), "B")
    _picks(Balancer([Server("A", 3), Server("B", 1), Server("C", 1)]), "B")

def test_out_is_skipped():
    """A server that is out gets nothing, however free it looks"""
    balancer = Balancer([Server("A", 5), Server("B", 0), Server("C", 7)])
    balancer.out.add("B")
    _picks(balancer, "A")

def test_nobody_left():
    """All servers are out"""
    balancer = Balancer([Server("A")])
    balancer.out.add("A")
    try:
        got = balancer.pick()
    except ValueError:
        return
    raise AssertionError(f"It picked {got.name}, but it should raise a ValueError")

def test_three_in_a_row():
    """Out after the third error, and not before"""
    a, b = Server("A"), Server("B")
    balancer = Balancer([a, b])
    for want in (set(), set(), {"A"}):
        balancer.report(a, False)
        assert balancer.out == want, f"out is {balancer.out or 'empty'}, expected {want or 'empty'}"
    balancer.report(b, False)
    assert "B" not in balancer.out, "B had only one error. Count the errors for each server"

def test_a_good_answer_resets():
    """Error, error, good, error, error: still in"""
    a = Server("A")
    balancer = Balancer([a])
    for ok in (False, False, True, False, False):
        balancer.report(a, ok)
    assert balancer.out == set(), "There were never three errors in a row, but the server is out"
    balancer.report(a, False)
    assert balancer.out == {"A"}, "Now there were three in a row, so the server should be out"
