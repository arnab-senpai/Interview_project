def test_find_flattens():
    """After find(4), everybody on the way points to 0"""
    parent = [0, 0, 1, 2, 3, 3]
    got = find(parent, 4)
    assert got == 0, f"find(4) returned {got}, expected 0"
    assert parent == [0, 0, 0, 0, 0, 3], f"parent is {parent}, expected [0, 0, 0, 0, 0, 3]"

def test_second_time_is_quick():
    """A line of 5,000: the second question takes only a few looks"""
    class Counted(list):
        looks = 0
        def __getitem__(self, k):
            Counted.looks += 1
            return super().__getitem__(k)
    parent = Counted([0, *range(4999)])
    find(parent, 4999)
    Counted.looks = 0
    got = find(parent, 4999)
    assert got == 0, f"It returned {got}, expected 0"
    assert Counted.looks < 10, f"The second time took {Counted.looks} looks into the list"

def test_small_joins_big():
    """2 has a group of three, and 3 is alone. So 2 stays captain, whichever comes first"""
    for a, b in ((0, 3), (3, 0)):
        parent, size = [2, 2, 2, 3], [1, 1, 3, 1]
        got = join(parent, size, a, b)
        assert got is True, f"join returned {got}, expected True"
        assert parent[3] == 2 and parent[2] == 2, f"parent is {parent}. The small group should go under 2"

def test_sizes():
    """The new size is written down, and nothing changes if they're together already"""
    parent, size = list(range(4)), [1] * 4
    for a, b in ((0, 1), (2, 3), (1, 2)):
        join(parent, size, a, b)
    captain = find(parent, 0)
    assert size[captain] == 4, f"The size of the group is {size[captain]}, expected 4"
    got = join(parent, size, 0, 3)
    assert got is False and size[captain] == 4, "They were together already, so the size should stay 4"

def test_never_deep():
    """1,000 links in a row, and nobody is far from the captain"""
    parent, size = list(range(1001)), [1] * 1001
    for k in range(1000):
        join(parent, size, k, k + 1)
    deepest = 0
    for x in range(1001):
        steps = 0
        while parent[x] != x:
            x, steps = parent[x], steps + 1
        deepest = max(deepest, steps)
    assert deepest <= 2, f"Somebody is {deepest} steps away from the captain"
