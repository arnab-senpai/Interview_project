class Worker:
    def __init__(self, name, others):
        self.name, self.others = name, others
        self.leading = None

    def stand(self, now):
        # Nobody has heard from a leader for 3 seconds.
        self.leading = 1

    def hear(self, number, now):
        self.leading = None

    def renew(self, now):
        pass

    def in_charge(self, now):
        return self.leading is not None

    def start(self, book):
        return book.open()

    def pay(self, book, rider):
        book.pay(rider, self.name)
