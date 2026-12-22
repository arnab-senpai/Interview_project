class Basket:
    def __init__(self, save, most, seconds):
        self.save = save            # writes {dish: how many}
        self.most = most            # full with this many likes
        self.seconds = seconds      # nobody waits longer than this
        self.waiting = {}
        self.last = 0

    def add(self, dish, now):
        self.save({dish: 1})

    def flush(self, now):
        pass

    def tick(self, now):
        """Called again and again."""
        pass
