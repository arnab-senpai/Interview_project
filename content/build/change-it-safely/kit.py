"""What your code runs on. You can use everything here; you don't need to change it.

An order is a row, and here a row is a dict: {"customer": "Meera", "amount": 340}.
100 paise make one rupee, so ₹452.50 is 45250 paise.
"""


class Table:
    """The orders table in the database. Every server uses the same one."""

    ROW_MS = 0.5     # read a row and write it back, during a batch
    COMMIT_MS = 5.0  # finish a batch, however small it is

    def __init__(self):
        self._rows = {}
        self.clock = 0.0         # milliseconds of batch work done so far
        self.place = 0           # the last order a batch has done. It is stored here, so it survives a restart
        self.paise_only = False  # the switch in sprint 3. The team can turn it on and off at any time
        self.versions = [1, 1, 1, 1]  # the version that each of our four servers is running right now
        self._last = 0
        self._refused = 0

    def get(self, number):
        """A copy of one row."""
        return dict(self._rows[number])

    def put(self, number, row):
        """Stores a row, whatever was there before."""
        self._rows[number] = dict(row)
        self._last = max(self._last, number)

    def swap(self, number, seen, row):
        """Stores a row only if the one in the table still equals `seen`. Says whether it did."""
        if self._rows[number] != seen:
            self._refused += 1
            if self._refused > 100:
                raise RuntimeError(f"swap refused order {number} again and again. Is `seen` exactly the row that get() returned?")
            return False
        self._refused = 0
        self._rows[number] = dict(row)
        self.clock += self.ROW_MS
        return True

    def next(self, after, count):
        """The next order numbers after this one, at most `count` of them. An empty list at the end."""
        found = []
        number = after + 1
        while number <= self._last and len(found) < count:
            if number in self._rows:
                found.append(number)
            number += 1
        return found

    def rows(self):
        """A copy of every row, one after the other."""
        for row in list(self._rows.values()):
            yield dict(row)


class OldOrders:
    """Version 1 of our code, in whole rupees. It runs on every server that hasn't been updated yet."""

    def __init__(self, table):
        self.table = table

    def save(self, number, customer, rupees):
        self.table.put(number, {"customer": customer, "amount": rupees})

    def read(self, number):
        return self.table.get(number)["amount"]

    def change(self, number, rupees):
        row = self.table.get(number)
        row["amount"] = rupees
        self.table.put(number, row)
