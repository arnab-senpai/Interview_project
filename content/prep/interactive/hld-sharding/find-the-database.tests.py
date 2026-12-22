from collections import Counter as _Count

_CUSTOMERS = [f"customer {k}" for k in range(3000)]

def _start(databases, slots=1024):
    return ["ABCDEFGHIJ"[k % databases] for k in range(slots)]

def test_the_list_decides():
    """If every slot belongs to B, then every customer is in B"""
    got = database_for(["B"] * 12, "asha")
    assert got == "B", f"It returned {got}, expected B"
    owners = _start(4, 12)
    k = number_of("asha") % 12
    got = database_for(owners, "asha")
    assert got == owners[k], f"Asha's slot is {k}. It returned {got}, expected {owners[k]}"

def test_customers_are_spread_evenly():
    """3,000 customers in four databases: each has about 750"""
    n = _Count(database_for(_start(4), c) for c in _CUSTOMERS)
    assert set(n) == set("ABCD") and max(n.values()) < 900, f"The databases have {dict(n)} customers"

def test_a_fair_share():
    """12 slots in three databases, and a fourth comes. Then each has three"""
    n = _Count(add_database(_start(3, 12), "D"))
    assert n == {"A": 3, "B": 3, "C": 3, "D": 3}, f"The databases have {dict(n)} slots, expected 3 each"

def test_only_to_the_new_one():
    """No slot moves between the old databases, and the old list stays as it was"""
    before = _start(4, 1024)
    keep = list(before)
    after = add_database(before, "E")
    assert before == keep, "The old list was changed. Work on a copy"
    moved = [(a, b) for a, b in zip(before, after) if a != b]
    assert len(moved) == 204, f"{len(moved)} of 1,024 slots moved, expected 204"
    assert {b for _, b in moved} == {"E"}, "Some slots moved to an old database"

def test_most_customers_stay():
    """With a fifth database, about one customer in five moves"""
    before = _start(4)
    after = add_database(before, "E")
    moved = sum(database_for(before, c) != database_for(after, c) for c in _CUSTOMERS)
    assert 450 < moved < 750, f"{moved} of 3,000 customers moved, expected about 600"

def test_the_slot_comes_back():
    """The slot that went into the order number comes out again"""
    for number, slot in ((1, 0), (1, 1023), (987654, 77)):
        got = slot_of(make_order_id(number, slot))
        assert got == slot, f"Order {number} in slot {slot}: it returned slot {got}"

def test_no_two_orders_are_the_same():
    """Different orders and slots give different numbers, and later orders bigger ones"""
    ids = [make_order_id(n, s) for n in range(1, 40) for s in (0, 1, 500, 1023)]
    assert len(set(ids)) == len(ids), "Two orders got the same number"
    assert ids == sorted(ids), "A later order got a smaller number"
