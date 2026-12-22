class Report:
    def __init__(self, rule):
        self.rule = rule  # what counts as revenue: a function of a sale
        self.totals = {}  # day -> revenue
        self.newest = 0  # the newest time seen so far

    def add(self, sale):
        day = day_of(sale.arrived)
        self.totals[day] = self.totals.get(day, 0) + self.rule(sale)
        self.newest = max(self.newest, sale.arrived)

    def is_final(self, day):
        return self.newest >= end_of(day)

    def show(self, day):
        return self.totals.get(day, 0)
