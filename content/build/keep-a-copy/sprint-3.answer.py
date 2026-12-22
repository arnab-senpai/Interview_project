class Orders:
    WAIT_FOR = 2  # confirm an order when this many machines have it

    def __init__(self, me, others):
        self.me = me
        self.others = others
        self.term = 0  # my number as a leader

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
        mine, theirs = self.me.read(), other.read()
        same = 0  # how many orders both lists start with
        while same < min(len(mine), len(theirs)) and mine[same] == theirs[same]:
            same += 1
        if same < len(theirs):
            other.cut(same, self.term)
        other.append(mine[same:], self.term)

    def copy(self):
        """Runs on the leader, a few times every second."""
        for other in self.others:
            try:
                self.send(other)
            except Failed:
                pass  # it gets them next time

    def lead(self):
        """Runs on a machine that has to take over. Says whether it may."""
        self.term = self.me.term + 1
        self.me.promise(self.term)
        heard = 1  # this machine
        for other in self.others:
            try:
                other.promise(self.term)
                theirs = other.read()
            except Failed:
                continue
            heard += 1
            if len(theirs) > self.me.length():
                self.me.append(theirs[self.me.length():])
        return heard >= 2
