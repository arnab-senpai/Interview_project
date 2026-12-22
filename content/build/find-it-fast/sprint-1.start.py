class OrderHistory:
    def __init__(self, files):
        self.files = files

    def add(self, customer, number, amount):
        row = (customer, number, amount)
        self.files.append("orders", row)
        # 1. Keep a second copy, "by-customer", in sorted order.

    def first_page(self, name, customer):
        # 2. The first page of this sorted file that can hold the customer.
        low, high = 0, self.files.pages(name) - 1
        return low

    def find(self, customer):
        # 3. Read "by-customer" instead. Start at the right page,
        #    and stop once you are past the customer.
        found = []
        for page in range(self.files.pages("orders")):
            for row in self.files.read("orders", page):
                if row[0] == customer:
                    found.append(row)
        return found
