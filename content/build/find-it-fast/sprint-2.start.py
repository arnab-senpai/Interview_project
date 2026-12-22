class OrderHistory:
    FULL = 500  # write a run when this many new orders are waiting

    def __init__(self, files):
        self.files = files
        self.fresh = []  # new orders, in memory
        self.runs = []   # names of the sorted files, oldest first
        self.made = 0    # how many runs were ever written

    def add(self, customer, number, amount):
        row = (customer, number, amount)
        self.files.append("log", row)  # safe after a power cut
        # 1. Keep the order in self.fresh too.
        #    When FULL orders are there, write a run.

    def write_run(self, rows):
        # 2. A new sorted file, "run-1", then "run-2", and so on.
        ...

    def first_page(self, name, customer):
        low, high = 0, self.files.pages(name) - 1
        while low < high:
            middle = (low + high) // 2
            last_row = self.files.read(name, middle)[-1]
            if last_row[0] < customer:
                low = middle + 1
            else:
                high = middle
        return low

    def find_in(self, name, customer):
        """The customer's rows in one sorted file (sprint 1)."""
        found = []
        start = self.first_page(name, customer)
        for page in range(start, self.files.pages(name)):
            rows = self.files.read(name, page)
            for row in rows:
                if row[0] == customer:
                    found.append(row)
            if rows[-1][0] > customer:
                break
        return found

    def find(self, customer):
        found = []
        # 3. Look in every run, oldest first, and then in self.fresh.
        return found
