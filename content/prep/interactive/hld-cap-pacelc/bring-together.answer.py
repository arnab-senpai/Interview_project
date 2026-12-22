class Likes:
    def __init__(self, city):
        self.city = city
        self.likes = {city: 0}      # city -> likes seen there
        self.back = {city: 0}       # city -> likes taken back there

    def like(self):
        self.likes[self.city] += 1

    def unlike(self):
        """Somebody takes a like back."""
        self.back[self.city] += 1

    def total(self):
        return sum(self.likes.values()) - sum(self.back.values())

    def merge(self, other):
        """The line is back. Take over what the other city knows."""
        for city, count in other.likes.items():
            self.likes[city] = max(self.likes.get(city, 0), count)
        for city, count in other.back.items():
            self.back[city] = max(self.back.get(city, 0), count)
