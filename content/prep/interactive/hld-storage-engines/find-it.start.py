DAY = 86400     # seconds in a day


def add_indexes(db):
    # db.execute("CREATE INDEX a_name ON orders (...)")
    pass


def my_orders(db, customer):
    return db.execute(
        "SELECT id, total FROM orders WHERE customer = ?"
        " ORDER BY placed_at DESC LIMIT 20",
        (customer,)).fetchall()


def on_day(db, customer, day):
    # Day 0 is the first day, day 1 the second, and so on.
    return db.execute(
        "SELECT id, total FROM orders WHERE customer = ?"
        " AND placed_at / 86400 = ?",
        (customer, day)).fetchall()
