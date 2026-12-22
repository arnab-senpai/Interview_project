def _same(floor, up, stops, want):
    got = ride(floor, up, list(stops))
    way = "up" if up else "down"
    assert got == want, f"From floor {floor}, going {way}, with stops {stops}: it returned {got}, expected {want}"

def test_going_up():
    """From floor 0, people press 5, 2 and 8. It stops at 2, 5 and 8"""
    _same(0, True, [5, 2, 8], [2, 5, 8])
    _same(3, True, [9, 4], [4, 9])

def test_going_down():
    """From floor 9 down to 7, 5 and 3"""
    _same(9, False, [7, 3, 5], [7, 5, 3])

def test_turns_once():
    """From floor 4 going up, with stops at 2, 6 and 9: first 6 and 9, and then 2"""
    _same(4, True, [2, 6, 9], [6, 9, 2])
    _same(4, False, [8, 1, 3, 6], [3, 1, 6, 8])

def test_turns_at_once():
    """It's set to go up, but everybody wants to go down"""
    _same(7, True, [2, 5], [5, 2])
    _same(0, False, [3], [3])

def test_stop_where_it_stands():
    """Somebody presses the floor where the lift is. And with no stops, nothing happens"""
    _same(4, True, [6, 4], [4, 6])
    _same(4, True, [], [])
