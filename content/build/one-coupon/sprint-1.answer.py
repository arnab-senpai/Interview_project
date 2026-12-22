class Store:
    def __init__(self, rows):
        self.rows = dict(rows)

    def begin(self):
        """A customer starts a checkout."""
        return Tx()

    def read(self, tx, key):
        if key in tx.writes:
            return tx.writes[key]
        return self.rows.get(key)

    def write(self, tx, key, value):
        tx.writes[key] = value

    def commit(self, tx):
        """The checkout is complete. Now everybody may see it."""
        self.rows.update(tx.writes)
        return True

    def cancel(self, tx):
        """The customer gives up. Nothing of this may stay."""
        tx.writes.clear()
