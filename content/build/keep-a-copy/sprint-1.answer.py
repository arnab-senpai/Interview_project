class Orders:
    def __init__(self, me, others):
        self.me = me
        self.others = others

    def save(self, order):
        self.me.append([order])
        return True  # the customer is told that it's in

    def send(self, other):
        """Gives one other machine the orders that it doesn't have yet."""
        missing = self.me.read()[other.length():]
        other.append(missing)

    def copy(self):
        """Runs on the leader, a few times every second."""
        for other in self.others:
            try:
                self.send(other)
            except Failed:
                pass  # it gets them next time

    def lead(self):
        """Runs on a machine that has to take over."""
        for other in self.others:
            try:
                theirs = other.read()
            except Failed:
                continue
            if len(theirs) > self.me.length():
                self.me.append(theirs[self.me.length():])
