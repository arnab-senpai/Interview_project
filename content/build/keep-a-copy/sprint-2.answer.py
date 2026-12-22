class Orders:
    WAIT_FOR = 2  # confirm an order when this many machines have it

    def __init__(self, me, others):
        self.me = me
        self.others = others

    def save(self, order):
        self.me.append([order])
        have = 1  # this machine
        for other in self.others:
            if have >= self.WAIT_FOR:
                break
            try:
                self.send(other)
                have += 1
            except Failed:
                pass
        return have >= self.WAIT_FOR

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
        heard = 1  # this machine
        for other in self.others:
            try:
                theirs = other.read()
            except Failed:
                continue
            heard += 1
            if len(theirs) > self.me.length():
                self.me.append(theirs[self.me.length():])
        return heard >= 2
