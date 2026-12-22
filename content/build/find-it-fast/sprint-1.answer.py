class OrderHistory:
    def __init__(self, files):
        self.files = files

    def add(self, customer, number, amount):
        row = (customer, number, amount)
        self.files.append("orders", row)
        self.files.insert("by-customer", row)

    def first_page(self, name, customer):
        low, high = 0, self.files.pages(name) - 1
        while low < high:
            middle = (low + high) // 2
            last_row = self.files.read(name, middle)[-1]
            if last_row[0] < customer:
                low = middle + 1  # the whole page comes before them
            else:
                high = middle     # it's this page or an earlier one
        return low

    def find(self, customer):
        found = []
        start = self.first_page("by-customer", customer)
        for page in range(start, self.files.pages("by-customer")):
            rows = self.files.read("by-customer", page)
            for row in rows:
                if row[0] == customer:
                    found.append(row)
            if rows[-1][0] > customer:
                break
        return found
