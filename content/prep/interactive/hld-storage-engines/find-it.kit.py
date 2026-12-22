import sqlite3

DAY = 86400


class Db:
    """A real database in memory, with 3,000 orders over 60 days."""
    def __init__(self):
        self.raw = sqlite3.connect(":memory:")
        self.raw.execute("""CREATE TABLE orders (id INTEGER PRIMARY KEY,
            customer INTEGER, restaurant INTEGER, placed_at INTEGER, total INTEGER)""")
        rows = [(k * 7 % 50, k * 11 % 40, k * 1728 + 60, 200 + k % 90) for k in range(3000)]
        self.raw.executemany(
            "INSERT INTO orders (customer, restaurant, placed_at, total) VALUES (?, ?, ?, ?)", rows)
        self.queries = []

    def execute(self, sql, values=()):
        self.queries.append((sql, values))
        return self.raw.execute(sql, values)
