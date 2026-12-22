def _both_ways(front, want):
    got = keys(front)
    assert got == want, f"From the front, the chain is {got}, expected {want}"
    node = front
    while node.next is not None:
        assert node.next.prev is node, f"{node.next.key} should have {node.key} before it, but its prev is wrong"
        node = node.next
    assert node.key == "back", f"The chain ends at {node.key}, and never reaches the back"

def test_take_from_the_middle():
    """B goes, and A and C are neighbours. Then the first and the last one go"""
    front = row("A", "B", "C", "D")
    _both_ways(removed(front, "B"), ["A", "C", "D"])
    _both_ways(removed(front, "A"), ["C", "D"])
    _both_ways(removed(front, "D"), ["C"])

def test_take_the_only_one():
    """The two ends point to each other"""
    _both_ways(removed(row("A"), "A"), [])

def test_put_into_an_empty_list():
    """Between the two ends"""
    _both_ways(added(row(), "A"), ["A"])

def test_put_before_others():
    """The new one stands before all others"""
    front = row("A", "B")
    _both_ways(added(front, "C"), ["C", "A", "B"])
    _both_ways(added(front, "D"), ["D", "C", "A", "B"])

def test_move_to_the_front():
    """Out of the middle and to the front, with the same node"""
    front = row("A", "B", "C")
    node = find(front, "C")
    take_out(node)
    put_first(front, node)
    _both_ways(front, ["C", "A", "B"])
