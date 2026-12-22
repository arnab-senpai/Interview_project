class ReaderProxy:
    def __init__(self, make):
        self.make = make
        self.real = None
        self.seen = {}

    def read(self, photo):
        if photo in self.seen:
            return self.seen[photo]
        if self.real is None:
            self.real = self.make()
        self.seen[photo] = self.real.read(photo)
        return self.seen[photo]
