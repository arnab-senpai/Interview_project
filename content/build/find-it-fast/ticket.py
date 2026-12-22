class OrderHistory:
    def __init__(self, files):
        self.files = files

    def add(self, customer, number, amount):
        self.files.append("orders", (customer, number, amount))

    def find(self, customer):
        found = []
        for page in range(self.files.pages("orders")):
            for row in self.files.read("orders", page):
                if row[0] == customer:
                    found.append(row)
        return found
