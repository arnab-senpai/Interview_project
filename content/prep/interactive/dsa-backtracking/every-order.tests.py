def _all(got, want):
    assert sorted(got) == sorted(want), f"It returned {got}, expected {want}"

def test_three_stops():
    """Three stops have 6 orders"""
    _all(drop_orders(["A", "B", "C"]), [list(o) for o in ("ABC", "ACB", "BAC", "BCA", "CAB", "CBA")])
    _all(drop_orders(["A"]), [["A"]])

def test_four_stops():
    """Four stops have 24, and all are different"""
    got = drop_orders(["A", "B", "C", "D"])
    assert len(got) == 24, f"It returned {len(got)} orders, expected 24"
    assert len({tuple(o) for o in got}) == 24, "Some orders are there twice"

def test_rule():
    """C has to come before A"""
    _all(drop_orders(["A", "B", "C"], {"A": "C"}), [["B", "C", "A"], ["C", "A", "B"], ["C", "B", "A"]])
    _all(drop_orders(["A", "B", "C"], {"A": "C", "C": "B"}), [["B", "C", "A"]])

def test_impossible_rule():
    """A before B and B before A: there's no such order. And it's noticed at once"""
    _all(drop_orders(["A", "B"], {"A": "B", "B": "A"}), [])
    stops = [f"s{k}" for k in range(12)]
    chain = {stops[k + 1]: stops[k] for k in range(11)}
    _all(drop_orders(stops, chain), [stops])
