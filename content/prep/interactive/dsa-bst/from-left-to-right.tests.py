def _is(got, want):
    assert got == want, f"It returned {got}, expected {want}"

def test_sorted():
    """Seven fees in sorted order"""
    got = collected(fees())
    assert got == [10, 20, 30, 35, 40, 50, 60], f"The list is {got}, expected it sorted"

def test_empty_and_one():
    """An empty tree, one node, and a chain to the left"""
    for root, want in ((None, []), (Node(5), [5]), (Node(3, Node(2, Node(1))), [1, 2, 3])):
        got = collected(root)
        assert got == want, f"The list is {got}, expected {want}"

def test_gap():
    """35 is 5 away from 30 and from 40"""
    _is(smallest_gap(fees()), 5)
    _is(smallest_gap(Node(10, None, Node(90))), 80)

def test_gap_across_the_root():
    """The closest two are the root and a leaf far below: 48 and 50"""
    _is(smallest_gap(Node(50, Node(20, Node(10), Node(40, None, Node(48))), Node(70))), 2)
