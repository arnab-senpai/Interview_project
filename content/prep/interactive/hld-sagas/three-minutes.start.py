def accept(db, order_id):
    """Someone at the restaurant taps "Accept"."""
    row = db.execute("SELECT state FROM orders WHERE id = ?", (order_id,))
    if row.fetchone()[0] != "waiting":
        return False
    # Right here, the three minutes can be over.
    db.execute("UPDATE orders SET state = 'accepted' WHERE id = ?",
               (order_id,))
    return True


def time_out(db, order_id, undo):
    """The three minutes are over. undo(order_id) gives the money back."""
    db.execute("UPDATE orders SET state = 'cancelled' WHERE id = ?",
               (order_id,))
    undo(order_id)
