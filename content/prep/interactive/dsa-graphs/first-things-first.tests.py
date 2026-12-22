WEDDING = {"biryani": ["onions", "chicken"], "chicken": ["marinade"], "raita": ["cucumber"]}

def _check(needs):
    order = prep_order(needs)
    items = {x for item, first in needs.items() for x in [item, *first]}
    assert sorted(order) == sorted(items), f"It returned {order}, expected each of {sorted(items)} once"
    for item, first in needs.items():
        for x in first:
            assert order.index(x) < order.index(item), f"{item} comes before {x} in {order}"

def test_order_is_possible():
    """Nothing comes before the things it needs"""
    _check(WEDDING)
    _check({"d": ["b", "c"], "b": ["a"], "c": ["a"], "e": ["d", "a"]})

def test_everything_is_there():
    """An item that needs nothing, and 3,000 in a row"""
    _check({"rice": [], "dal": ["water"]})
    _check({k + 1: [k] for k in range(3000)})

def test_circle():
    """Two that wait for each other, and one that's fine"""
    for needs in ({"gravy": ["stock"], "stock": ["gravy"]}, {"a": ["c"], "b": ["a"], "c": ["b"], "x": ["y"]}, {"a": ["a"]}):
        got = prep_order(needs)
        assert got == [], f"For {needs} it returned {got}, expected []"
