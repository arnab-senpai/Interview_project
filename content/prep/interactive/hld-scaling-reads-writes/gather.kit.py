class Database:
    def __init__(self):
        self.likes = {}
        self.writes = 0

    def save(self, batch):
        self.writes += 1
        for dish, count in batch.items():
            self.likes[dish] = self.likes.get(dish, 0) + count
