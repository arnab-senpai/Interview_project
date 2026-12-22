import sqlite3


class Db:
    """A real database in memory. `crash_on` makes a statement that contains this word fail."""
    def __init__(self, **wallets):
        self.raw = sqlite3.connect(":memory:", isolation_level=None)
        self.raw.execute("CREATE TABLE wallets (customer TEXT PRIMARY KEY, balance INTEGER)")
        self.raw.execute("CREATE TABLE ledger (order_id TEXT PRIMARY KEY, customer TEXT, amount INTEGER)")
        for customer, balance in wallets.items():
            self.raw.execute("INSERT INTO wallets VALUES (?, ?)", (customer, balance))
        self.crash_on = None

    def execute(self, sql, values=()):
        if self.crash_on and self.crash_on in sql.lower():
            raise ConnectionError("the server lost its power")
        return self.raw.execute(sql, values)

    def __enter__(self):
        self.raw.execute("BEGIN")
        return self

    def __exit__(self, kind, error, trace):
        self.raw.execute("ROLLBACK" if kind else "COMMIT")
        return False
