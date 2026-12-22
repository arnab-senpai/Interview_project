def _check(values, want):
    got = vals(weave(chain(*values)))
    assert got == list(want), f"{list(values)} became {got}, expected {list(want)}"

def test_even():
    """Four stops, and six"""
    _check("ABCD", "ADBC")
    _check("ABCDEF", "AFBECD")

def test_odd():
    """Five stops, and three"""
    _check("ABCDE", "AEBDC")
    _check("ABC", "ACB")

def test_short():
    """Two stops, one, and none"""
    _check("AB", "AB")
    _check("A", "A")
    got = weave(None)
    assert got is None, f"It returned {got}, expected None"

def test_the_same_nodes():
    """Only the arrows change"""
    head = chain(*"ABCD")
    last = head.next.next.next
    got = weave(head)
    assert got is head and got.next is last, "Use the nodes that are there, and don't make copies"
