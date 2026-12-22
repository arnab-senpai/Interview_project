class Report:
    WAIT = 3  # hours to wait for sales that are on their way
    BATCH = 200  # sales to count again in one go

    def __init__(self, rule):
        self.rule = rule  # what counts as revenue: a function of a sale
        self.totals = {}  # day -> revenue
        self.late = {}  # day -> revenue that came when the day was final
        self.newest = 0  # the newest time seen so far
        self.next = None  # the new report, while it's being made
        self.done = 0  # how many sales it has counted
        self.changes = []  # (day, old total, new total)

    def time_of(self, sale):
        """When was this sale? The day depends on it."""
        return min(sale.at, sale.arrived)

    def watermark(self):
        """Everything before this time has probably arrived."""
        return self.newest - self.WAIT

    def is_final(self, day):
        """May finance use the number of this day?"""
        return self.watermark() >= end_of(day)

    def add(self, sale):
        """A sale has arrived."""
        at = self.time_of(sale)
        day = day_of(at)
        book = self.late if self.is_final(day) else self.totals
        book[day] = book.get(day, 0) + self.rule(sale)
        self.newest = max(self.newest, at)

    def show(self, day):
        """The revenue of a day, as finance sees it."""
        return self.totals.get(day, 0)

    def start_rebuild(self, rule):
        """There is a new rule. Begin a second report with it."""
        # 1. An empty Report(rule) in self.next. It has done 0 sales.

    def rebuild_step(self, log):
        """Runs again and again, until the new report has caught up."""
        # 2. Read the next BATCH from the log, and add them to self.next.
        #    When there are none left, switch.

    def switch(self):
        """The new report takes over."""
        # 3. First write down every final day with another total.
        new, self.next = self.next, None
        self.rule, self.totals, self.late = new.rule, new.totals, new.late
        self.newest = new.newest
