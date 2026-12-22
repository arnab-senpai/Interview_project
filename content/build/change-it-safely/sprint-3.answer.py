class Orders:
    BATCH = 100  # how many rows to rewrite in one go

    def __init__(self, table):
        self.table = table

    def save(self, number, customer, paise):
        self.table.put(number, self.with_paise({"customer": customer}, paise))

    def read(self, number):
        return self.paise_in(self.table.get(number))

    def change(self, number, paise):
        row = self.table.get(number)
        self.table.put(number, self.with_paise(row, paise))

    def paise_in(self, row):
        """How many paise this order costs, whichever version wrote it."""
        if "amount" not in row:
            return row["paise"]
        if "paise" not in row:
            return row["amount"] * 100
        if row["paise"] // 100 != row["amount"]:  # version 1 changed it
            return row["amount"] * 100
        return row["paise"]

    def with_paise(self, row, paise):
        """A copy of the row with a new amount, as it goes into the table."""
        new = {**row, "paise": paise, "amount": paise // 100}
        if self.table.paise_only:
            del new["amount"]
        return new

    def rewrite(self):
        """Rewrites the next batch of rows in the newest form. Says whether there is more to do."""
        numbers = self.table.next(self.table.place, self.BATCH)
        for number in numbers:
            row = self.table.get(number)
            while not self.table.swap(number, row, self.with_paise(row, self.paise_in(row))):
                row = self.table.get(number)  # it changed, so look again
        self.table.place = numbers[-1] if numbers else 0
        return bool(numbers)

    def ready(self):
        """Is it safe to turn the switch on?"""
        if 1 in self.table.versions:
            return False
        for row in self.table.rows():
            if row != self.with_paise(row, self.paise_in(row)):
                return False
        return True
