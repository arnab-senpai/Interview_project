class Report:
    WAIT = 3  # hours to wait for sales that are on their way

    def __init__(self, rule):
        self.rule = rule  # what counts as revenue: a function of a sale
        self.totals = {}  # day -> revenue
        self.late = {}  # day -> revenue that came when the day was final
        self.newest = 0  # the newest time seen so far

    def time_of(self, sale):
        """When was this sale? The day depends on it."""
        return min(sale.at, sale.arrived)

    def watermark(self):
        """Everything before this time has probably arrived."""
        # 1. Not everything up to the newest sale. Leave some time.
        return self.newest

    def is_final(self, day):
        """May finance use the number of this day?"""
        # 2. Only when the watermark has passed the end of the day.
        return self.newest >= end_of(day)

    def add(self, sale):
        """A sale has arrived."""
        at = self.time_of(sale)
        day = day_of(at)
        # 3. If the day is final, its total must not change any more.
        #    Then the sale goes into self.late.
        self.totals[day] = self.totals.get(day, 0) + self.rule(sale)
        self.newest = max(self.newest, at)

    def show(self, day):
        """The revenue of a day, as finance sees it."""
        return self.totals.get(day, 0)
