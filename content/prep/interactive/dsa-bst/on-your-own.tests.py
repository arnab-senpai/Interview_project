def _tree():
    return Node(30, Node(20, Node(10)), Node(50, Node(40, Node(35)), Node(60)))

def _is(root, k, want):
    got = kth_cheapest(root, k)
    assert got == want, f"For k = {k} it returned {got}, expected {want}"

def test_every_k():
    """Each of the seven fees"""
    for k, want in enumerate([10, 20, 30, 35, 40, 50, 60], start=1):
        _is(_tree(), k, want)

def test_one_and_two():
    """Very small trees"""
    _is(Node(5), 1, 5)
    _is(Node(5, None, Node(9)), 2, 9)
    _is(Node(5, Node(2)), 1, 2)

def test_a_long_chain():
    """5,000 nodes, each to the left of the last"""
    nodes = [Node(fee) for fee in range(5000, 0, -1)]
    for a, b in zip(nodes, nodes[1:]):
        a.left = b
    try:
        _is(nodes[0], 3, 3)
        _is(nodes[0], 5000, 5000)
    finally:
        for node in nodes:  # the browser's Python can't free such a long chain in one go
            node.left = None
