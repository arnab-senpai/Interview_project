class Worker:
    def __init__(self, name, others):
        self.name, self.others = name, others
        self.number = 0  # the highest number it has voted for
        self.leading = None  # the number it leads with, or None

    def vote(self, number, who, now):
        """Worker `who` wants to lead with this number. Do you agree?"""
        # 1. Say yes only once for each number, and never to an old one.
        return True

    def ask(self, number, now):
        """Asks everybody for a vote, itself too. Returns how many agree."""
        # 2. Count the votes. A worker that doesn't answer is no vote.
        return 3

    def stand(self, now):
        """There has been no sign of a leader for a while."""
        # 3. Take the next number, and lead only with a majority.
        self.leading = 1

    def hear(self, number, now):
        """A sign of life from the leader with this number."""
        if self.leading is not None and number > self.leading:
            self.leading = None

    def renew(self, now):
        """The leader comes here once a second."""

    def in_charge(self, now):
        """Asked before every payment."""
        return self.leading is not None

    def start(self, book):
        """It leads now. Who has to be paid?"""
        return book.open()

    def pay(self, book, rider):
        book.pay(rider, self.name)
