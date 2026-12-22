def _net(n, cables, want):
    got = cheapest_net(n, cables)
    assert got == want, f"For {n} hubs it returned {got}, expected {want}"

def test_net():
    """The three cheapest aren't enough, and the third makes a loop"""
    _net(5, [[0, 1, 4], [0, 3, 2], [1, 3, 3], [1, 2, 6], [1, 4, 5], [2, 4, 1]], 11)
    _net(4, [[0, 1, 1], [1, 2, 2], [0, 2, 2], [2, 3, 5]], 8)

def test_expensive_but_needed():
    """The most expensive cable is the only one to hub 2"""
    _net(3, [[0, 1, 1], [1, 2, 900], [0, 1, 2]], 901)

def test_not_possible():
    """Hub 2 has no cable at all"""
    _net(4, [[0, 1, 1], [1, 3, 2], [0, 3, 1]], -1)

def test_one_hub():
    """One hub alone needs nothing"""
    _net(1, [], 0)
