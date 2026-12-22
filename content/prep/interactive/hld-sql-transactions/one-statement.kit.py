import sqlite3


class Db:
    """A real database in memory. `after_select` runs once, right after your next SELECT."""
    def __init__(self, used=0, cap=1000):
        self.raw = sqlite3.connect(":memory:", isolation_level=None)
        self.raw.execute("CREATE TABLE coupon (used INTEGER, cap INTEGER)")
        self.raw.execute("CREATE TABLE redemptions (customer TEXT PRIMARY KEY)")
        self.raw.execute("INSERT INTO coupon VALUES (?, ?)", (used, cap))
        self.after_select = None

    def execute(self, sql, values=()):
        result = self.raw.execute(sql, values)
        if sql.strip().upper().startswith("SELECT") and self.after_select:
            rows, other, self.after_select = result.fetchall(), self.after_select, None
            other()
            return self.raw.execute(
                "SELECT * FROM (VALUES " + ", ".join("(" + ", ".join("?" * len(r)) + ")" for r in rows) + ")",
                [v for r in rows for v in r])
        return result

    def __enter__(self):
        self.raw.execute("BEGIN")
        return self

    def __exit__(self, kind, error, trace):
        self.raw.execute("ROLLBACK" if kind else "COMMIT")
        return False
