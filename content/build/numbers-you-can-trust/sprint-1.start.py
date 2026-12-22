class Report:
    def __init__(self, rule):
        self.rule = rule  # what counts as revenue: a function of a sale
        self.totals = {}  # day -> revenue
        self.newest = 0  # the newest time seen so far

    def time_of(self, sale):
        """When was this sale? The day depends on it."""
        # 1. This is when it arrived. When did it happen?
        # 2. And if the phone's clock is ahead of ours?
        return sale.arrived

    def add(self, sale):
        """A sale has arrived."""
        at = self.time_of(sale)
        day = day_of(at)
        self.totals[day] = self.totals.get(day, 0) + self.rule(sale)
        self.newest = max(self.newest, at)

    def is_final(self, day):
        """May finance use the number of this day?"""
        return self.newest >= end_of(day)

    def show(self, day):
        """The revenue of a day, as finance sees it."""
        return self.totals.get(day, 0)
