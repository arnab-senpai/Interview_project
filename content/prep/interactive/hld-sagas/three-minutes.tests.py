def _state(db, want, order="o1"):
    got = db.raw.execute("SELECT state FROM orders WHERE id = ?", (order,)).fetchone()[0]
    assert got == want, f"Order {order} is {got}, expected {want}"

def test_accepted_in_time():
    """The order was waiting: now it's accepted, and the other order isn't touched"""
    db = Db()
    got = accept(db, "o1")
    assert got is True, f"It returned {got}, expected True"
    _state(db, "accepted")
    _state(db, "waiting", "o2")

def test_the_tap_comes_too_late():
    """The clock was a moment faster. The tap must not bring the order back"""
    db = Db("cancelled")
    got = accept(db, "o1")
    assert got is False, f"It returned {got}, expected False"
    db = Db()
    db.after_select = lambda: db.raw.execute("UPDATE orders SET state = 'cancelled' WHERE id = 'o1'")
    got = accept(db, "o1")
    if db.after_select is None:     # it read first, and the clock came in between
        assert got is False, "You read \"waiting\", then the clock cancelled the order, and then you accepted it"

def test_nobody_answered():
    """Three minutes without an answer: cancelled, and the money goes back once"""
    db, back = Db(), []
    got = time_out(db, "o1", back.append)
    assert got is True, f"It returned {got}, expected True"
    _state(db, "cancelled")
    _state(db, "waiting", "o2")
    assert back == ["o1"], f"undo was called for {back}, expected ['o1']"

def test_the_restaurant_was_faster():
    """The order is accepted. The clock changes nothing, and the money stays"""
    db, back = Db("accepted"), []
    got = time_out(db, "o1", back.append)
    _state(db, "accepted")
    assert back == [], "The restaurant is cooking, and the customer got the money back"
    assert got is False, f"It returned {got}, expected False"

def test_the_clock_rings_twice():
    """The clock's message comes twice, and the money goes back only once"""
    db, back = Db(), []
    time_out(db, "o1", back.append)
    time_out(db, "o1", back.append)
    assert back == ["o1"], f"undo was called for {back}, expected only once"
