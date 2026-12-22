def _is(root, want):
    got = strong_areas(root)
    assert got == want, f"It returned {got}, expected {want}"

def test_the_example():
    """Four strong areas"""
    _is(Node(3, Node(1, Node(3)), Node(4, Node(1), Node(5))), 4)

def test_equal_counts():
    """A 3 below a 3 is strong"""
    _is(Node(3, Node(3, Node(4), Node(2))), 3)

def test_the_whole_way_counts():
    """The 5 is more than its parent, but less than the root"""
    _is(Node(9, Node(1, Node(5)), Node(9)), 2)

def test_negative_and_empty():
    """Negative values, one area, and none"""
    _is(Node(-5, Node(-9), Node(-1)), 2)
    _is(Node(0), 1)
    _is(None, 0)

def test_many_areas():
    """32,767 areas, each larger than the one above"""
    row = [Node(20) for _ in range(2 ** 14)]
    for size in range(13, -1, -1):
        row = [Node(size, row[2 * i], row[2 * i + 1]) for i in range(2 ** size)]
    _is(row[0], 2 ** 15 - 1)
