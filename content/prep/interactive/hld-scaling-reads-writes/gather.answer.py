class Basket:
    def __init__(self, save, most, seconds):
        self.save = save            # writes {dish: how many}
        self.most = most            # full with this many likes
        self.seconds = seconds      # nobody waits longer than this
        self.waiting = {}
        self.last = 0

    def add(self, dish, now):
        self.waiting[dish] = self.waiting.get(dish, 0) + 1
        if sum(self.waiting.values()) >= self.most:
            self.flush(now)

    def flush(self, now):
        batch, self.waiting = self.waiting, {}
        self.last = now
        try:
            self.save(batch)
        except OSError:
            self.waiting = batch

    def tick(self, now):
        """Called again and again."""
        if self.waiting and now - self.last >= self.seconds:
            self.flush(now)
