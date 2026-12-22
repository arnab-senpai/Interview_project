class Worker:
    LEASE = 5  # seconds that a promise lasts

    def __init__(self, name, others):
        self.name, self.others = name, others
        self.number = 0  # the highest number it has voted for
        self.leader = None  # who got that vote
        self.promised = 0  # until when it votes for nobody else
        self.leading = None  # the number it leads with, or None
        self.until = 0  # until when it may lead

    def vote(self, number, who, now):
        """Worker `who` wants to lead with this number. Do you agree?"""
        if who == self.leader:
            if number < self.number:
                return False
        elif number <= self.number or now < self.promised:
            return False
        self.number, self.leader = number, who
        self.promised = now + self.LEASE
        return True

    def ask(self, number, now):
        """Asks everybody for a vote, itself too. Returns how many agree."""
        votes = 1 if self.vote(number, self.name, now) else 0
        for other in self.others:
            try:
                if other.vote(number, self.name, now):
                    votes += 1
            except Failed:
                pass
        return votes

    def stand(self, now):
        """There has been no sign of a leader for a while."""
        number = self.number + 1
        if self.ask(number, now) >= 2:
            self.leading = number
            self.until = now + self.LEASE

    def hear(self, number, now):
        """A sign of life from the leader with this number."""
        if self.leading is not None and number > self.leading:
            self.leading = None

    def renew(self, now):
        """The leader comes here once a second."""
        if self.ask(self.leading, now) >= 2:
            self.until = now + self.LEASE

    def in_charge(self, now):
        """Asked before every payment."""
        return self.leading is not None and now < self.until

    def start(self, book):
        """It leads now. Who has to be paid?"""
        # 2. Show your number here too, before you look.
        return book.open()

    def pay(self, book, rider):
        # 1. Show your number. 3. If the book refuses, stop leading.
        book.pay(rider, self.name)
