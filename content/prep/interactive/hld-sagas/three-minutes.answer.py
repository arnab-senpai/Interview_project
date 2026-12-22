def accept(db, order_id):
    """Someone at the restaurant taps "Accept"."""
    changed = db.execute(
        "UPDATE orders SET state = 'accepted'"
        " WHERE id = ? AND state = 'waiting'", (order_id,))
    return changed.rowcount == 1


def time_out(db, order_id, undo):
    """The three minutes are over. undo(order_id) gives the money back."""
    changed = db.execute(
        "UPDATE orders SET state = 'cancelled'"
        " WHERE id = ? AND state = 'waiting'", (order_id,))
    if changed.rowcount == 1:
        undo(order_id)
        return True
    return False
