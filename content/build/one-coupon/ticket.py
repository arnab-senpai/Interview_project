class Store:
    def __init__(self, rows):
        self.rows = dict(rows)

    def begin(self):
        return Tx()

    def read(self, tx, key):
        return self.rows.get(key)

    def write(self, tx, key, value):
        self.rows[key] = value

    def commit(self, tx):
        return True

    def cancel(self, tx):
        pass
