class Likes:
    def __init__(self, city):
        self.city = city
        self.likes = 0

    def like(self):
        self.likes += 1

    def unlike(self):
        """Somebody takes a like back."""
        pass

    def total(self):
        return self.likes

    def merge(self, other):
        """The line is back. Take over what the other city knows."""
        pass
