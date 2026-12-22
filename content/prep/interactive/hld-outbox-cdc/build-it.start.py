import sqlite3


def place_order(db, broker, order_id, total):
    db.execute("INSERT INTO orders VALUES (?, ?)", (order_id, total))
    # Right here, the server can be restarted.
    broker.publish(order_id)


def relay(db, broker):
    """Send what's waiting in the outbox."""
    pass


def cook(db, event_id):
    """Runs at the restaurant for each event. The id is the order's id."""
    db.execute("INSERT INTO kitchen VALUES (?)", (event_id,))
    return True
