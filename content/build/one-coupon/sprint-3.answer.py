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
        for number, value in reversed(self.versions.get(key, [])):
            if number <= tx.start:
                return value
        return None

    def write(self, tx, key, value):
        tx.writes[key] = value

    def changed(self, tx):
        """Has a row that this customer read got a newer value since?"""
        for key in tx.reads:
            versions = self.versions.get(key)
            if versions and versions[-1][0] > tx.start:
                return True
        return False

    def commit(self, tx):
        if tx.writes and self.changed(tx):
            return False
        self.number += 1
        for key, value in tx.writes.items():
            self.versions.setdefault(key, []).append((self.number, value))
        return True

    def cancel(self, tx):
        """The customer gives up. Nothing of this may stay."""
        tx.writes.clear()
