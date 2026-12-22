def _top(parent, x):
    for _ in range(len(parent) + 1):
        if parent[x] == x:
            return x
        x = parent[x]
    raise AssertionError(f"The arrows go round in a circle: {parent}")

def _same(parent, a, b, want):
    got = _top(parent, a) == _top(parent, b)
    assert got == want, f"{a} and {b} should{'' if want else ' not'} be in the same group. parent is {parent}"

def test_find():
    """One step, three steps, and the captain itself"""
    parent = [0, 0, 1, 2, 4]
    for x, want in ((1, 0), (3, 0), (0, 0), (4, 4)):
        got = find(parent, x)
        assert got == want, f"find({x}) returned {got}, expected {want}"

def test_join():
    """After a link, two belong together, and the others don't"""
    parent = list(range(4))
    got = join(parent, 0, 1)
    assert got is True, f"join returned {got}, expected True"
    _same(parent, 0, 1, True)
    _same(parent, 0, 2, False)

def test_whole_groups_move():
    """0-1, 2-3, and then 0-2: all four belong together"""
    parent = list(range(5))
    for a, b in ((0, 1), (2, 3), (0, 2)):
        join(parent, a, b)
    for a, b in ((1, 3), (0, 3), (1, 2)):
        _same(parent, a, b, True)
    _same(parent, 4, 0, False)

def test_already_together():
    """The third link says nothing new"""
    parent = list(range(3))
    join(parent, 0, 1)
    join(parent, 1, 2)
    got = join(parent, 0, 2)
    assert got is False, f"join returned {got}, expected False"
    _same(parent, 0, 2, True)
