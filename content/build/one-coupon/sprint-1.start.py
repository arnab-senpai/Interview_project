class Store:
    def __init__(self, rows):
        self.rows = dict(rows)

    def begin(self):
        """A customer starts a checkout."""
        return Tx()

    def read(self, tx, key):
        # 2. If this customer has a note for the key, that's the answer.
        return self.rows.get(key)

    def write(self, tx, key, value):
        # 1. Don't touch the rows yet. Note it in tx.writes.
        self.rows[key] = value

    def commit(self, tx):
        """The checkout is complete. Now everybody may see it."""
        # 3. Put all notes into the rows.
        return True

    def cancel(self, tx):
        """The customer gives up. Nothing of this may stay."""
        tx.writes.clear()
