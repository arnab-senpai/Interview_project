def _col(db, sql):
    return [row[0] for row in db.raw.execute(sql)]

def _try(what, *args):
    try:
        return what(*args)
    except ConnectionError:
        return "died"

def test_order_and_letter():
    """A new order is in both tables, and nothing has been sent yet"""
    db, broker = Db(), Broker()
    place_order(db, broker, "o1", 320)
    got = (_col(db, "SELECT id FROM orders"), _col(db, "SELECT event_id FROM outbox"))
    assert got == (["o1"], ["o1"]), f"orders has {got[0]} and outbox has {got[1]}, expected o1 in both"
    assert broker.events == [], "place_order talked to the broker itself. That's the relay's job"

def test_both_or_none():
    """Whichever statement is hit by the restart: never one without the other"""
    for word in ("into orders", "into outbox"):
        db, broker = Db(), Broker()
        db.crash_on = word
        got = _try(place_order, db, broker, "o1", 320)
        assert got == "died" and not db.crash_on, "The restart wasn't noticed. Both statements must run, and the error must come out"
        left = (_col(db, "SELECT id FROM orders"), _col(db, "SELECT event_id FROM outbox"))
        assert left == ([], []), f"After the restart, orders has {left[0]} and outbox has {left[1]}, expected both to be empty"

def _waiting(*ids):
    db, broker = Db(), Broker()
    for i in ids:
        db.raw.execute("INSERT INTO outbox (event_id) VALUES (?)", (i,))
    return db, broker

def _sent(broker, want):
    assert broker.events == want, f"The broker has {broker.events}, expected {want}"

def test_each_letter_once():
    """Three letters go out in their order, and the next round sends nothing"""
    db, broker = _waiting("o3", "o1", "o2")
    relay(db, broker)
    relay(db, broker)
    _sent(broker, ["o3", "o1", "o2"])

def test_the_broker_is_away():
    """The second letter can't be sent. The third waits behind it, and later both go out"""
    db, broker = _waiting("o1", "o2", "o3")
    broker.down_at = "o2"
    _try(relay, db, broker)
    _sent(broker, ["o1"])
    broker.down_at = None
    relay(db, broker)
    _sent(broker, ["o1", "o2", "o3"])

def test_better_twice_than_never():
    """It dies after sending o1 and before crossing it out. Then o1 is sent again, and isn't lost"""
    db, broker = _waiting("o1", "o2")
    db.crash_on = "update"
    _try(relay, db, broker)
    _sent(broker, ["o1"])
    relay(db, broker)
    _sent(broker, ["o1", "o1", "o2"])

def test_cooked_once():
    """The event comes twice, and the kitchen gets it once"""
    db = Db()
    got = [cook(db, "o1"), cook(db, "o1"), cook(db, "o2")]
    assert got == [True, False, True], f"It returned {got}, expected [True, False, True]"
    k = _col(db, "SELECT order_id FROM kitchen")
    assert k == ["o1", "o2"], f"The kitchen cooks {k}, expected ['o1', 'o2']"

def test_restart_in_the_kitchen():
    """The restaurant's server dies halfway. The event comes again, and then it must be cooked"""
    for word in ("into inbox", "into kitchen"):
        db = Db()
        db.crash_on = word
        _try(cook, db, "o1")
        got = cook(db, "o1")
        k = _col(db, "SELECT order_id FROM kitchen")
        assert got is True and k == ["o1"], f"After a restart at \"{word}\" the kitchen has {k}, expected ['o1']"
