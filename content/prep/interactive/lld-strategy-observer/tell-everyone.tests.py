def test_a_board_hears_about_a_car():
    """A board shows 9 after one car parks in a lot of 10"""
    lot, board = Lot(10), Board()
    lot.subscribe(board)
    lot.park()
    assert board.shown == 9, f"The board shows {board.shown}, expected 9"

def test_everyone_hears():
    """Two boards, one car in and one car out"""
    lot, a, b = Lot(10), Board(), Board()
    lot.subscribe(a)
    lot.subscribe(b)
    lot.park()
    lot.leave()
    assert (a.shown, b.shown) == (10, 10), f"The boards show {a.shown} and {b.shown}, expected 10 and 10"

def test_nobody_is_listening():
    """A listener that never subscribed hears nothing"""
    lot, heard, silent = Lot(3), Board(), Board()
    lot.subscribe(heard)
    lot.park()
    assert heard.shown == 2 and silent.shown is None

def test_a_crash_does_not_stop_the_rest():
    """The app crashes, and the board after it is still told"""
    lot, board = Lot(10), Board()
    lot.subscribe(BrokenApp())
    lot.subscribe(board)
    lot.park()
    assert board.shown == 9, f"The board shows {board.shown}, expected 9"

def test_the_car_still_parks():
    """The app crashes, and the spot is still taken"""
    lot = Lot(10)
    lot.subscribe(BrokenApp())
    lot.subscribe(BrokenApp())
    lot.park()
    lot.park()
    assert lot.free == 8
