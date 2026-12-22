def _balance(db, customer="asha"):
    return db.raw.execute("SELECT balance FROM wallets WHERE customer = ?", (customer,)).fetchone()[0]

def _ledger(db):
    return db.raw.execute("SELECT order_id, customer, amount FROM ledger ORDER BY rowid").fetchall()

def _has(db, want, customer="asha"):
    got = _balance(db, customer)
    assert got == want, f"{customer} has {got}, expected {want}"

def test_pays():
    """320 from 500, and Ravi's wallet stays as it is"""
    db = Db(asha=500, ravi=100)
    got = pay(db, "asha", "o1", 320)
    assert got is True, f"It returned {got}, expected True"
    _has(db, 180)
    _has(db, 100, "ravi")

def test_not_enough():
    """180 can't pay 320, but it can pay 180"""
    db = Db(asha=180)
    got = pay(db, "asha", "o1", 320)
    assert got is False, f"It returned {got}, expected False"
    _has(db, 180)
    got = pay(db, "asha", "o2", 180)
    assert got is True, f"It returned {got}, expected True"
    _has(db, 0)

def test_history_matches():
    """Two payments, two lines. A refused one leaves none"""
    db = Db(asha=500)
    for order, amount in (("o1", 320), ("o2", 999), ("o3", 80)):
        pay(db, "asha", order, amount)
    want = [("o1", "asha", -320), ("o3", "asha", -80)]
    assert _ledger(db) == want, f"The ledger is {_ledger(db)}, expected {want}"
    _has(db, 100)

def test_same_order_twice():
    """Order o1 is paid only once"""
    db = Db(asha=500)
    got = [pay(db, "asha", "o1", 100), pay(db, "asha", "o1", 100)]
    assert got == [True, False], f"It returned {got}, expected [True, False]"
    _has(db, 400)

def test_crash_in_between():
    """The power fails between the two statements: nothing has happened"""
    for word in ("ledger", "wallets"):
        db = Db(asha=500)
        db.crash_on = word
        try:
            pay(db, "asha", "o1", 320)
        except ConnectionError:
            pass
        else:
            raise AssertionError("The power failed, and pay said nothing. Let such an error out of the function")
        _has(db, 500)
        assert _ledger(db) == [], f"The ledger is {_ledger(db)}, expected no lines"
