class Store:
    def __init__(self, rows):
        self.rows = dict(rows)
        self.locks = {}  # who has locked a row: key -> tx

    def begin(self):
        """A customer starts a checkout."""
        return Tx()

    def lock(self, tx, key):
        """From now on, only this customer may use the row."""
        # 1. If somebody else has it, raise Wait(). If not, take it.

    def unlock(self, tx):
        """Gives back every row that this customer has locked."""
        # 3. Do this at the end of commit and of cancel.

    def read(self, tx, key):
        # 2. Lock the row before you look at it. And in write?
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
