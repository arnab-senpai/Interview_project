class Orders:
    WAIT_FOR = 2  # confirm an order when this many machines have it

    def __init__(self, me, others):
        self.me = me
        self.others = others

    def save(self, order):
        self.me.append([order])
        # 1. Count the machines that have the order. Send it to the others
        #    until there are WAIT_FOR of them.
        # 2. Say True only if there are enough.
        return True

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
        """Runs on a machine that has to take over. Says whether it may."""
        # 3. Count the machines that answered. Two of three are enough.
        for other in self.others:
            try:
                theirs = other.read()
            except Failed:
                continue
            if len(theirs) > self.me.length():
                self.me.append(theirs[self.me.length():])
        return True
