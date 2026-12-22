def _is(got, want):
    assert got == want, f"It returned {got}, expected {want}"

def test_three_rows():
    """1, then 2 and 3, then 4 to 7"""
    _is(rows(Node(1, Node(2, Node(4), Node(5)), Node(3, Node(6), Node(7)))), [[1], [2, 3], [4, 5, 6, 7]])

def test_gaps():
    """Missing areas leave no trace"""
    _is(rows(Node(1, Node(2, None, Node(4)), Node(3, Node(5)))), [[1], [2, 3], [4, 5]])
    _is(rows(Node(1, None, Node(2, None, Node(3)))), [[1], [2], [3]])

def test_nothing():
    """No areas and no rows. One area is one row"""
    _is(rows(None), [])
    _is(rows(Node(1)), [[1]])

def test_right_side():
    """The last one of each level"""
    _is(right_side(Node(1, Node(2, Node(4), Node(5)), Node(3))), [1, 3, 5])
    _is(right_side(None), [])

def test_left_is_longer():
    """Where nothing is on the right, you see the left"""
    _is(right_side(Node(1, Node(2, Node(3)))), [1, 2, 3])
