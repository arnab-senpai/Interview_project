class Orders:
    def __init__(self, me, others):
        self.me = me
        self.others = others

    def save(self, order):
        self.me.append([order])
        return True  # the customer is told that it's in
