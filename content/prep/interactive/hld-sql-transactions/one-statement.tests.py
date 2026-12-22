def _used(db):
    return db.raw.execute("SELECT used FROM coupon").fetchone()[0]

def _given(db):
    return db.raw.execute("SELECT count(*) FROM redemptions").fetchone()[0]

def _other_checkout(db):
    db.raw.execute("UPDATE coupon SET used = used + 1 WHERE used < cap")

def test_someone_comes_in_between():
    """999 are gone. If you read first, somebody else takes the last one meanwhile"""
    db = Db(used=999)
    db.after_select = lambda: _other_checkout(db)
    redeem(db, "asha")
    assert _used(db) == 1000, f"{_used(db)} coupons were given out, and the limit is 1000"

def test_sold_out():
    """Two coupons, three customers. Then the third one gets nothing"""
    db = Db(used=998)
    got = [redeem(db, c) for c in ("asha", "ravi", "meena")]
    assert got == [True, True, False], f"It returned {got}, expected [True, True, False]"
    db = Db(used=1000)
    db.after_select = lambda: db.raw.execute("UPDATE coupon SET used = 1001")
    redeem(db, "kiran")
    assert _used(db) == 1000, "Don't read the count first. Let one UPDATE check and count"

def test_two_phones():
    """Asha taps on two phones and gets one coupon"""
    db = Db()
    got = [redeem(db, "asha"), redeem(db, "asha")]
    assert got == [True, False], f"It returned {got}, expected [True, False]"
    assert _given(db) == 1, f"There are {_given(db)} rows for one customer"

def test_the_count_is_right():
    """After refused taps, used is still the number of coupons given out"""
    db = Db()
    for customer in ("asha", "ravi", "asha", "asha", "meena"):
        try:
            redeem(db, customer)
        except sqlite3.IntegrityError:
            pass
    assert _used(db) == _given(db) == 3, f"used is {_used(db)}, but {_given(db)} coupons were given out. The refused tap must undo its +1"
