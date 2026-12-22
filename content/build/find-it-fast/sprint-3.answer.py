class OrderHistory:
    FULL = 500  # write a run when this many new orders are waiting
    MAX_RUNS = 8  # merge when there are more runs than this

    def __init__(self, files):
        self.files = files
        self.fresh = []  # new orders, in memory
        self.runs = []   # names of the sorted files, oldest first
        self.made = 0    # how many runs were ever written
        self.signs = {}  # run name -> the first customer of each page

    def add(self, customer, number, amount):
        row = (customer, number, amount)
        self.files.append("log", row)  # safe after a power cut
        self.fresh.append(row)
        if len(self.fresh) >= self.FULL:
            self.write_run(sorted(self.fresh))
            self.fresh = []
            self.files.delete("log")   # they are in the run now

    def write_run(self, rows):
        self.made += 1
        name = f"run-{self.made}"
        self.files.write(name, rows)
        self.runs.append(name)
        starts = range(0, len(rows), self.files.PAGE)
        self.signs[name] = [rows[i][0] for i in starts]
        if len(self.runs) > self.MAX_RUNS:
            self.merge()

    def merge(self):
        old = self.runs
        piles = [self.files.read_all(name) for name in old]
        self.runs = []
        self.write_run(list(heapq.merge(*piles)))
        for name in old:               # only now: the new file is ready
            self.files.delete(name)

    def first_page(self, name, customer):
        return max(0, bisect_left(self.signs[name], customer) - 1)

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
        for name in self.runs:
            found += self.find_in(name, customer)
        for row in self.fresh:
            if row[0] == customer:
                found.append(row)
        return found
