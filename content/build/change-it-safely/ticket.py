class Orders:
    def __init__(self, table):
        self.table = table

    def save(self, number, customer, paise):
        self.table.put(number, {"customer": customer, "paise": paise})

    def read(self, number):
        return self.table.get(number)["paise"]

    def change(self, number, paise):
        row = self.table.get(number)
        row["paise"] = paise
        self.table.put(number, row)
