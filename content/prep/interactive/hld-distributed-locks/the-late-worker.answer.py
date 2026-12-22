class Lock:
    def __init__(self):
        self.owner = None
        self.until = 0        # the lock is free again from this second on
        self.number = 0       # goes up with every new owner

    def take(self, who, now, seconds):
        """Returns the owner's number, or None if it's taken."""
        taken = now < self.until
        if taken and self.owner != who:
            return None
        if not taken:
            self.owner = who
            self.number += 1
        self.until = now + seconds
        return self.number


class Payouts:
    def __init__(self):
        self.newest = 0       # the highest number that has ever paid
        self.paid = []

    def pay(self, number, rider):
        """Returns False if this number is too old."""
        if number < self.newest:
            return False
        self.newest = number
        self.paid.append(rider)
        return True
