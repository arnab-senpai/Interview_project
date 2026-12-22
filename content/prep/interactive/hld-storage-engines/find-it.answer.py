DAY = 86400     # seconds in a day


def add_indexes(db):
    db.execute("CREATE INDEX by_customer ON orders (customer, placed_at)")


def my_orders(db, customer):
    return db.execute(
        "SELECT id, total FROM orders WHERE customer = ?"
        " ORDER BY placed_at DESC LIMIT 20",
        (customer,)).fetchall()


def on_day(db, customer, day):
    return db.execute(
        "SELECT id, total FROM orders WHERE customer = ?"
        " AND placed_at >= ? AND placed_at < ?",
        (customer, day * DAY, (day + 1) * DAY)).fetchall()
