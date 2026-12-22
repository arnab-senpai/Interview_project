def _is(root, want):
    got = longest_way(root)
    assert got == want, f"It returned {got}, expected {want}"

def test_through_the_top():
    """The longest way bends at the root: 4 lines"""
    _is(Node(1, Node(2, Node(3), Node(4)), Node(5, Node(6), Node(7))), 4)
    _is(Node(1, Node(2, Node(4), Node(5)), Node(3)), 3)

def test_not_through_the_top():
    """The longest way lies in the left half and never touches the root"""
    deep = Node(2, Node(3, Node(4, Node(5))), Node(6, None, Node(7, None, Node(8))))
    _is(Node(1, deep), 6)

def test_one_arm():
    """Three areas in a row: 2 lines"""
    _is(Node(1, Node(2, Node(3))), 2)

def test_one_area():
    """One area has no lines, but two have one"""
    _is(Node(1), 0)
    _is(None, 0)
    _is(Node(1, None, Node(2)), 1)
