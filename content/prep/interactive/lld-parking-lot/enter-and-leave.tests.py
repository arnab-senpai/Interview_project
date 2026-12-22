def _spots():
    return [Spot("F1", 1, 2), Spot("G4", 0, 4), Spot("G2", 0, 2), Spot("G1", 0, 1)]

def _name(spot):
    return spot.name if spot else None

def _pick(spots, size, want):
    got = _name(NearestFirst().pick(spots, size))
    assert got == want, f"For size {size} it picked {got}, expected {want}"

def _refuses(call, when):
    try:
        call()
    except ValueError:
        return
    raise AssertionError(f"{when}, it should raise a ValueError")

def test_lowest_floor():
    """A free spot on floor 0 comes before one on floor 1"""
    spots = _spots()
    spots[2].plate = "KA-99"
    _pick(spots, 2, "G4")

def test_smallest_that_fits():
    """On one floor, the smallest that fits"""
    _pick(_spots(), 1, "G1")
    _pick(_spots(), 2, "G2")

def test_nothing_fits():
    """No spot is big enough: None. One is: that one"""
    _pick([Spot("G1", 0, 1)], 2, None)
    _pick([Spot("G1", 0, 1)], 1, "G1")

def test_enter_and_leave():
    """A car gets a ticket, and its spot is free again afterwards"""
    lot = Lot(_spots(), NearestFirst())
    ticket = lot.enter("KA-01", 2)
    assert (ticket.plate, ticket.spot.name, ticket.spot.plate) == ("KA-01", "G2", "KA-01"), f"The ticket is {ticket.plate} on {ticket.spot.name}, and the spot holds {ticket.spot.plate}"
    lot.leave(ticket.number)
    assert ticket.spot.plate is None, "After leave, the spot should be free"

def test_lot_is_full():
    """One spot, two cars"""
    lot = Lot([Spot("G1", 0, 2)], NearestFirst())
    lot.enter("KA-01", 2)
    _refuses(lambda: lot.enter("KA-02", 2), "When the lot is full")

def test_ticket_works_once():
    """A used ticket is refused, and so is one we never gave out"""
    lot = Lot(_spots(), NearestFirst())
    one, two = lot.enter("KA-01", 2), lot.enter("KA-02", 2)
    assert one.number != two.number, "Two tickets have the same number"
    lot.leave(one.number)
    _refuses(lambda: lot.leave(one.number), "For a used ticket")
    _refuses(lambda: lot.leave(999), "For an unknown ticket")

def test_another_rule():
    """The lot uses the rule it was given"""
    class Last:
        def pick(self, spots, size):
            return spots[-1]
    got = Lot(_spots(), Last()).enter("KA-01", 1).spot.name
    assert got == "G1", f"The spot is {got}, expected G1, which the rule picked"
