class _Spot(Spot):
    """A spot that remembers whether the lock was closed each time its plate changed."""
    lot = None
    def __setattr__(self, key, value):
        if key == "plate" and self.lot is not None:
            self.seen.append(self.lot.lock.closed)
        super().__setattr__(key, value)

def _lot(boards=()):
    spot = _Spot("G1", 0, 2)
    lot = Lot([spot], NearestFirst())
    spot.seen, spot.lot = [], lot
    lot.boards = list(boards)
    return lot, spot

def test_find_under_lock():
    """The rule looks for a spot while the lock is closed"""
    seen = []
    class Rule:
        def pick(self, spots, size):
            seen.append(lot.lock.closed)
            return spots[0]
    lot = Lot([Spot("G1", 0, 2)], Rule())
    lot.enter("KA-01", 2)
    assert seen == [True], "The rule looked for a spot while the lock was open. The other gate can look at the same time"

def test_take_under_lock():
    """The plate goes on the spot while the lock is still closed"""
    lot, spot = _lot()
    lot.enter("KA-01", 2)
    assert spot.seen == [True], "The plate was written while the lock was open. The other gate could take the spot first"

def test_full_unlocks():
    """A full lot opens the lock again, so the next car doesn't wait for ever"""
    lot, spot = _lot()
    ticket = lot.enter("KA-01", 2)
    assert spot.seen == [True], "Use the lock in enter first"
    try:
        lot.enter("KA-02", 2)
    except ValueError:
        pass
    assert not lot.lock.closed, "The lock is still closed after an error. Use with self.lock"
    lot.leave(ticket.number)
    lot.enter("KA-03", 2)

class _SlowBoard:
    def __init__(self):
        self.seen = []
    def spot_changed(self, spot):
        self.seen.append((self.lot.lock.closed, spot.seen[-1]))

def test_boards_after_the_lock():
    """The boards hear about it when the lock is open again"""
    board = _SlowBoard()
    lot, _ = _lot([board])
    board.lot = lot
    ticket = lot.enter("KA-01", 2)
    assert len(board.seen) == 1, f"The board was told {len(board.seen)} times, expected 1"
    lot.leave(ticket.number)
    assert board.seen[0][1], "Use the lock in enter first"
    assert not any(closed for closed, _ in board.seen), "The board was told while the lock was closed, so the other gate had to wait for it"

def test_leave_under_lock():
    """leave frees the spot while the lock is closed"""
    lot, spot = _lot()
    ticket = lot.enter("KA-01", 2)
    lot.leave(ticket.number)
    assert spot.plate is None, "After leave, the spot should be free"
    assert spot.seen[-1], "leave freed the spot while the lock was open"
    assert not lot.lock.closed, "The lock is still closed after leave"
