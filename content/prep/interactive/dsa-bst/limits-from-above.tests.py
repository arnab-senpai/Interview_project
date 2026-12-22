def _is(root, want):
    got = in_order_ok(root)
    assert got is want, f"It returned {got}, expected {want}"

def test_a_good_tree():
    """Everything is in its place"""
    _is(Node(30, Node(20, Node(10), Node(25)), Node(50, Node(40))), True)
    _is(Node(7), True)

def test_neighbours_look_fine():
    """35 is larger than the 20 above it, but it's in the left half of 30"""
    _is(Node(30, Node(20, Node(10), Node(35)), Node(50)), False)

def test_deep_mistake():
    """The 29 is in the right half of 30, three levels down"""
    _is(Node(30, Node(20), Node(50, Node(40, Node(29)), Node(60))), False)
    _is(Node(30, Node(20), Node(50, Node(40, Node(31)), Node(60))), True)

def test_equal_is_wrong():
    """No fee comes twice"""
    _is(Node(30, Node(30)), False)
    _is(Node(30, None, Node(30)), False)
