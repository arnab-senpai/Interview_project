def _is(got, want):
    assert vals(got) == want, f"The route is {vals(got)}, expected {want}"

def test_four_stops():
    """A B C D becomes D C B A"""
    _is(reverse(chain(*"ABCD")), ["D", "C", "B", "A"])

def test_one_or_none():
    """One stop, no stop, and two stops"""
    _is(reverse(chain("A")), ["A"])
    _is(reverse(None), [])
    _is(reverse(chain("A", "B")), ["B", "A"])

def test_the_same_nodes():
    """The arrows change. There are no new nodes"""
    head = chain("A", "B", "C")
    last = head.next.next
    got = reverse(head)
    assert got is last, "The new first stop should be the old last one, not a copy"
    _is(got, ["C", "B", "A"])

def test_the_first_three():
    """The first 3 of 5"""
    _is(reverse_first(chain(*"ABCDE"), 3), ["C", "B", "A", "D", "E"])
    _is(reverse_first(chain(*"ABCD"), 2), ["B", "A", "C", "D"])

def test_k_is_long():
    """k is as long as the route, or longer"""
    _is(reverse_first(chain(*"ABC"), 3), ["C", "B", "A"])
    _is(reverse_first(chain(*"AB"), 9), ["B", "A"])

def test_k_is_one():
    """With k = 1 nothing changes, and an empty route is fine"""
    _is(reverse_first(chain(*"ABC"), 1), ["A", "B", "C"])
    _is(reverse_first(None, 1), [])
