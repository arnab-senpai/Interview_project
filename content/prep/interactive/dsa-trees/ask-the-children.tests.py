CITY = Node(0, Node(40, Node(120), Node(90)), Node(25, Node(60), Node(75)))

def _is(got, want):
    assert got == want, f"It returned {got}, expected {want}"

def test_the_city():
    """Hyderabad with six areas has 410 orders"""
    _is(total(CITY), 410)
    _is(total(CITY.left), 250)

def test_one_side_only():
    """An area with nothing on its left"""
    _is(total(Node(5, None, Node(7))), 12)

def test_no_area():
    """No area has 0 orders, and one area has its own"""
    _is(total(None), 0)
    _is(total(Node(9)), 9)

def test_three_levels():
    """Hyderabad has 3 levels, and West has 2"""
    _is(levels(CITY), 3)
    _is(levels(CITY.left), 2)

def test_a_long_arm():
    """The longer side counts"""
    _is(levels(Node(1, Node(2, None, Node(3, Node(4))), Node(5))), 4)

def test_empty():
    """No area has 0 levels, and one area has 1"""
    _is(levels(None), 0)
    _is(levels(Node(1)), 1)
