class Store:
    def __init__(self, rows):
        self.rows = dict(rows)
        self.locks = {}  # who has locked a row: key -> tx

    def begin(self):
        """A customer starts a checkout."""
        return Tx()

    def lock(self, tx, key):
        """From now on, only this customer may use the row."""
        if self.locks.get(key, tx) is not tx:
            raise Wait()
        self.locks[key] = tx

    def unlock(self, tx):
        """Gives back every row that this customer has locked."""
        for key in [k for k, owner in self.locks.items() if owner is tx]:
            del self.locks[key]

    def read(self, tx, key):
        self.lock(tx, key)
        if key in tx.writes:
            return tx.writes[key]
        return self.rows.get(key)

    def write(self, tx, key, value):
        self.lock(tx, key)
        tx.writes[key] = value

    def commit(self, tx):
        """The checkout is complete. Now everybody may see it."""
        self.rows.update(tx.writes)
        self.unlock(tx)
        return True

    def cancel(self, tx):
        """The customer gives up. Nothing of this may stay."""
        tx.writes.clear()
        self.unlock(tx)
