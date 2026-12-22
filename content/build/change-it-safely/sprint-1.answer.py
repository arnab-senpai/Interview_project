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
        if "paise" not in row:
            return row["amount"] * 100
        if row["paise"] // 100 != row["amount"]:  # version 1 changed it
            return row["amount"] * 100
        return row["paise"]

    def with_paise(self, row, paise):
        """A copy of the row with a new amount, as it goes into the table."""
        return {**row, "paise": paise, "amount": paise // 100}
