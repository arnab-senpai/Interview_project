import sqlite3


class Db:
    """A real database in memory. `crash_on` makes the next statement with this word fail."""
    def __init__(self):
        self.raw = sqlite3.connect(":memory:", isolation_level=None)
        self.raw.executescript("""
            CREATE TABLE orders (id TEXT PRIMARY KEY, total INTEGER);
            CREATE TABLE outbox (seq INTEGER PRIMARY KEY AUTOINCREMENT, event_id TEXT UNIQUE,
                                 sent INTEGER NOT NULL DEFAULT 0);
            CREATE TABLE inbox (event_id TEXT PRIMARY KEY);
            CREATE TABLE kitchen (order_id TEXT);""")
        self.crash_on = None

    def execute(self, sql, values=()):
        if self.crash_on and self.crash_on in sql.lower():
            self.crash_on = None
            raise ConnectionError("the server was restarted")
        return self.raw.execute(sql, values)

    def __enter__(self):
        self.raw.execute("BEGIN")
        return self

    def __exit__(self, kind, error, trace):
        self.raw.execute("ROLLBACK" if kind else "COMMIT")
        return False


class Broker:
    """Takes events. `down_at` is an event that it can't take at the moment."""
    def __init__(self):
        self.events = []
        self.down_at = None

    def publish(self, event_id):
        if event_id == self.down_at:
            raise ConnectionError("the broker doesn't answer")
        self.events.append(event_id)
