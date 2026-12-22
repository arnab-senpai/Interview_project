def test_find():
    """The root, a leaf and one in between"""
    root = fees()
    for fee in (30, 35, 60, 20):
        got = val(find(root, fee))
        assert got == fee, f"find({fee}) returned the node {got}"
    assert find(root, 50) is root.right, "Return the node of the tree, not a new one"

def test_not_there():
    """45 isn't in the tree, and an empty tree has nothing"""
    for root, fee in ((fees(), 45), (None, 10)):
        got = find(root, fee)
        assert got is None, f"find({fee}) returned {val(got)}, expected None"
    assert val(find(fees(), 10)) == 10, "10 is in the tree, and it wasn't found"

def test_insert():
    """45 comes to the right of the 40"""
    root = fees()
    got = insert(root, 45)
    assert got is root, "Return the root"
    assert val(root.right.left.right) == 45, f"In order, the tree is now {in_order(root)}, and 45 should be on the right of the 40"

def test_insert_many():
    """Five fees, one after the other"""
    root = Node(30)
    for fee in (50, 10, 20, 40, 5):
        root = insert(root, fee)
    got = in_order(root)
    assert got == [5, 10, 20, 30, 40, 50], f"In order, the tree is {got}"

def test_into_an_empty_tree():
    """The first restaurant becomes the root"""
    got = val(insert(None, 25))
    assert got == 25, f"It returned the node {got}, expected 25"
