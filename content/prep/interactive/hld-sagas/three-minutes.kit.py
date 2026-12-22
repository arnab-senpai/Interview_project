import sqlite3


class Db:
    """A real database in memory. `after_select` runs once, right after your next SELECT."""
    def __init__(self, state="waiting"):
        self.raw = sqlite3.connect(":memory:", isolation_level=None)
        self.raw.execute("CREATE TABLE orders (id TEXT PRIMARY KEY, state TEXT)")
        self.raw.execute("INSERT INTO orders VALUES ('o1', ?), ('o2', 'waiting')", (state,))
        self.after_select = None

    def execute(self, sql, values=()):
        result = self.raw.execute(sql, values)
        if sql.strip().upper().startswith("SELECT") and self.after_select:
            rows, other, self.after_select = result.fetchall(), self.after_select, None
            other()
            return self.raw.execute("SELECT * FROM (VALUES " + ", ".join("(?)" for _ in rows) + ")", [r[0] for r in rows])
        return result
