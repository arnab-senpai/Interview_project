FLIGHTS = [["Delhi", "Pune", 100], ["Pune", "Goa", 100], ["Goa", "Kochi", 100], ["Delhi", "Kochi", 700], ["Pune", "Kochi", 400]]

def _is(flights, start, goal, stops, want):
    got = cheapest(flights, start, goal, stops)
    assert got == want, f"From {start} to {goal} with {stops} stops it returned {got}, expected {want}"

def test_more_stops_are_cheaper():
    """700 directly, 500 with one stop, 300 with two"""
    for stops, want in ((0, 700), (1, 500), (2, 300), (5, 300)):
        _is(FLIGHTS, "Delhi", "Kochi", stops, want)

def test_not_two_flights_in_one_round():
    """The flights stand in the right order, so without a copy you'd fly three times in one round"""
    _is([["A", "B", 1], ["B", "C", 1], ["C", "D", 1]], "A", "D", 1, -1)
    _is([["A", "B", 1], ["B", "C", 1], ["C", "D", 1]], "A", "D", 2, 3)

def test_cannot_get_there():
    """The flights go in one direction only"""
    _is(FLIGHTS, "Kochi", "Delhi", 3, -1)
    _is([["A", "B", 5]], "A", "Z", 1, -1)
