import sqlite3


def place_order(db, broker, order_id, total):
    with db:
        db.execute("INSERT INTO orders VALUES (?, ?)", (order_id, total))
        db.execute("INSERT INTO outbox (event_id) VALUES (?)", (order_id,))


def relay(db, broker):
    """Send what's waiting in the outbox."""
    rows = db.execute(
        "SELECT seq, event_id FROM outbox WHERE sent = 0 ORDER BY seq"
    ).fetchall()
    for seq, event_id in rows:
        broker.publish(event_id)
        db.execute("UPDATE outbox SET sent = 1 WHERE seq = ?", (seq,))


def cook(db, event_id):
    """Runs at the restaurant for each event. The id is the order's id."""
    try:
        with db:
            db.execute("INSERT INTO inbox VALUES (?)", (event_id,))
            db.execute("INSERT INTO kitchen VALUES (?)", (event_id,))
    except sqlite3.IntegrityError:
        return False
    return True
