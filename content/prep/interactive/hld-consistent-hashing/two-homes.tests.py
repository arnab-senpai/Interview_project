_RING = [[20, "A"], [70, "A"], [110, "B"], [180, "A"], [230, "C"], [300, "B"]]

def _check(place, count, want, down=()):
    got = homes(_RING, place, count, down)
    assert got == want, f"From {place}, {count} homes{' without ' + ', '.join(down) if down else ''}: it returned {got}, expected {want}"

def test_no_server_twice():
    """From 10 you meet A, then A again, then B. The two homes are A and B"""
    _check(10, 2, ["A", "B"])
    _check(10, 3, ["A", "B", "C"])
    _check(240, 2, ["B", "A"])

def test_it_ends_when_there_are_not_enough():
    """Five homes, but there are only three servers. Then it's three, and it doesn't run forever"""
    _check(10, 5, ["A", "B", "C"])

def test_the_next_one_takes_over():
    """B is down, so the next different server has to help"""
    _check(10, 2, ["A", "C"], down=("B",))
    _check(100, 1, ["A"], down=("B",))

def test_all_are_down():
    """If nobody is left, the list is empty"""
    _check(10, 2, [], down=("A", "B", "C"))
