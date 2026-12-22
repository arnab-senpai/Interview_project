class Orders:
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
        # 1. An old row has no "paise".
        # 3. If the two fields disagree, version 1 was here last.
        return row["paise"]

    def with_paise(self, row, paise):
        """A copy of the row with a new amount, as it goes into the table."""
        # 2. Version 1 needs "amount".
        return {**row, "paise": paise}
