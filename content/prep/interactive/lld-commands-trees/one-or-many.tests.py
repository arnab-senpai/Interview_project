def _lot():
    a = Area("1-A", [Spot("A1", "reserved"), Spot("A2", "blocked")])
    b = Area("1-B", [Spot("B1"), Spot("B2"), Spot("B3", "blocked")])
    return Area("lot", [Area("floor 1", [a, b]), Area("floor 2", [Spot("P1"), Spot("P2")])])

def _count(node, want, what):
    got = node.free_count()
    assert got == want, f"For {what} it returned {got}, expected {want}"

def test_one_spot():
    """A single spot answers the same question"""
    _count(Spot("A1"), 1, "a free spot")
    _count(Spot("A1", "blocked"), 0, "a blocked spot")

def test_a_zone():
    """Three spots, and one of them is blocked"""
    _count(Area("B", [Spot("B1"), Spot("B2"), Spot("B3", "blocked")]), 2, "the zone")

def test_the_whole_lot():
    """Floors with zones and floors without"""
    _count(_lot(), 4, "the whole lot")

def test_empty_area():
    """Areas with nothing in them, also inside each other"""
    _count(Area("new", []), 0, "an empty area")
    _count(Area("new", [Area("x", []), Spot("A1")]), 1, "an area with an empty one in it")

def test_spots_in_order():
    """All seven, from the first floor to the second"""
    got = [s.name for s in _lot().spots()]
    want = ["A1", "A2", "B1", "B2", "B3", "P1", "P2"]
    assert got == want, f"It returned {got}, expected {want}"
    got = [s.name for s in Spot("X").spots()]
    assert got == ["X"], f"For a single spot it returned {got}, expected ['X']"

def test_stops_early():
    """Whoever wants only the first free spot doesn't visit the rest"""
    class Trap:
        def spots(self):
            raise AssertionError("You visited a part that nobody asked for. Use yield, and don't build a list first")
            yield
    lot = Area("lot", [Area("floor 1", [Spot("A1", "blocked"), Spot("A2")]), Trap()])
    got = next(s for s in lot.spots() if s.status == "free").name
    assert got == "A2", f"It returned {got!r}, expected 'A2'"
