class Orders:
    def __init__(self, me, others):
        self.me = me
        self.others = others

    def save(self, order):
        self.me.append([order])
        return True  # the customer is told that it's in

    def send(self, other):
        """Gives one other machine the orders that it doesn't have yet."""
        # 1. Compare the lengths, and append what is missing.

    def copy(self):
        """Runs on the leader, a few times every second."""
        # 2. Send to every other machine, also when one of them is down.

    def lead(self):
        """Runs on a machine that has to take over."""
        # 3. If another machine has more orders than this one, take them.
