class Store:
    def __init__(self, rows):
        self.number = 0  # the number of the newest commit
        # Every row keeps all its values, oldest first, and each one with
        # the number of its commit: key -> [(number, value), ...]
        self.versions = {}
        for key, value in rows.items():
            self.versions[key] = [(0, value)]

    def begin(self):
        """A customer starts a checkout, and remembers the number."""
        return Tx(self.number)

    def read(self, tx, key):
        tx.reads.add(key)
        if key in tx.writes:
            return tx.writes[key]
        versions = self.versions.get(key, [])
        # 2. This is the newest value. Return the newest one that was
        #    there when tx began. None if there wasn't any.
        return versions[-1][1] if versions else None

    def write(self, tx, key, value):
        tx.writes[key] = value

    def changed(self, tx):
        """Has a row that this customer read got a newer value since?"""
        # 3. Look at the newest number of each key in tx.reads.
        return False

    def commit(self, tx):
        # 4. If tx wants to write, and something has changed, return False.
        # 1. Take the next number, and add each note as a new version.
        return True

    def cancel(self, tx):
        """The customer gives up. Nothing of this may stay."""
        tx.writes.clear()
