def _same(got, want):
    assert got == want, f"It returned {got}, expected {want}"

def test_no_double_tickets():
    """Two gates with one counter"""
    counter = TicketCounter()
    north, south = Gate("North", counter), Gate("South", counter)
    _same([north.enter(), south.enter(), north.enter()], ["North 1", "South 2", "North 3"])

def test_a_gate_alone():
    """A gate goes on where its counter is"""
    counter = TicketCounter()
    counter.next()
    _same(Gate("North", counter).enter(), "North 2")

def test_open_park():
    """Three gates of one park share a counter"""
    gates = open_park(["North", "South", "East"])
    _same([g.enter() for g in gates], ["North 1", "South 2", "East 3"])

def test_two_parks():
    """A second park starts at 1 again"""
    first, second = open_park(["North"]), open_park(["North"])
    first[0].enter()
    _same(second[0].enter(), "North 1")
