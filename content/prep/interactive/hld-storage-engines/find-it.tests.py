def _plan(ask, *args):
    """What the database plans to do for the query that `ask` sends."""
    db = Db()
    add_indexes(db)
    db.queries.clear()
    ask(db, *args)
    assert db.queries, "No query was sent"
    sql, values = db.queries[-1]
    return " / ".join(row[-1] for row in db.raw.execute("EXPLAIN QUERY PLAN " + sql, values))

def test_it_jumps_to_the_customer():
    """The plan jumps to the customer and doesn't read all orders"""
    plan = _plan(my_orders, 7)
    assert "customer=?" in plan, f"The plan is \"{plan}\". SCAN means that every order is read"

def test_nothing_to_sort():
    """The orders come out of the index newest first, so nothing has to be sorted"""
    plan = _plan(my_orders, 7)
    assert "TEMP B-TREE" not in plan and "customer=?" in plan, f"The plan is \"{plan}\". TEMP B-TREE means that it sorts them afterwards"

def test_one_index_is_enough():
    """There's exactly one new index, because every index makes every order slower"""
    db = Db()
    add_indexes(db)
    n = db.raw.execute("SELECT count(*) FROM sqlite_master WHERE type = 'index'").fetchone()[0]
    assert n == 1, f"There are {n} indexes, expected 1"

def test_the_right_orders():
    """Day 3 gives the orders of day 3, and an order at midnight belongs to the new day"""
    db = Db()
    db.raw.execute("INSERT INTO orders VALUES (9001, 7, 1, ?, 500)", (3 * 86400,))
    db.raw.execute("INSERT INTO orders VALUES (9002, 7, 1, ?, 500)", (4 * 86400,))
    got = sorted(row[0] for row in on_day(db, 7, 3))
    want = [r[0] for r in db.raw.execute("SELECT id FROM orders WHERE customer = 7 AND placed_at / 86400 = 3 ORDER BY id")]
    assert got == want, f"It returned the orders {got}, expected {want}"

def test_the_day_uses_the_index_too():
    """The plan jumps to the customer and to the day"""
    plan = _plan(on_day, 7, 3)
    assert "placed_at>" in plan and "placed_at<" in plan, f"The plan is \"{plan}\". It finds the customer at best, and then looks at all of their orders"
