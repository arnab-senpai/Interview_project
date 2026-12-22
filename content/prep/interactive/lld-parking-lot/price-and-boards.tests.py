_RATES = {1: 20, 2: 50}

def _fees(minutes, size, want):
    got = [HourlyPricing(_RATES).fee(m, size) for m in minutes]
    assert got == want, f"For {minutes} minutes it returned {got}, expected {want}"

def _lot():
    spots = [Spot("G1", 0, 2), Spot("G2", 0, 2), Spot("F1", 1, 2)]
    lot = Lot(spots, HourlyPricing(_RATES))
    lot.boards = [Board(0, spots), Board(1, spots)]
    return lot

def _shown(lot, want):
    got = [b.free for b in lot.boards]
    assert got == want, f"The boards show {got}, expected {want}"

def test_started_hours():
    """59, 60 and 61 minutes for a car, and two hours for a bike"""
    _fees([59, 60, 61], 2, [50, 50, 100])
    _fees([120], 1, [40])

def test_minimum():
    """Even a car that turns round at once pays for one hour"""
    _fees([0, 1], 2, [50, 50])

def test_board_starts_right():
    """A board that is built later counts what is free now"""
    spots = [Spot("G1", 0, 2), Spot("G2", 0, 2), Spot("F1", 1, 2)]
    spots[0].plate = "KA-99"
    got = Board(0, spots).free, Board(1, spots).free
    assert got == (1, 1), f"The boards show {got}, expected (1, 1)"

def test_board_follows():
    """Two cars come, and one leaves"""
    lot = _lot()
    one = lot.enter("KA-01", 2)
    lot.enter("KA-02", 2)
    _shown(lot, [0, 1])
    got = lot.leave(one.number, 61)
    assert got == 100, f"The fee is {got}, expected 100"
    _shown(lot, [1, 1])

def test_other_floors():
    """A car on floor 1 changes only that board"""
    lot = _lot()
    _shown(lot, [2, 1])
    for plate in ("KA-01", "KA-02", "KA-03"):
        lot.enter(plate, 2)
    _shown(lot, [0, 0])
