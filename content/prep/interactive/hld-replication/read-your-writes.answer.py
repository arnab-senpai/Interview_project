class Router:
    def __init__(self, leader, copies):
        self.leader = leader
        self.copies = copies
        self.last = {}        # user -> position of their last write

    def write(self, user, key, value):
        self.last[user] = self.leader.write(key, value)

    def read(self, user, key):
        need = self.last.get(user, 0)
        for copy in self.copies:
            if copy.position >= need:
                return copy.read(key)
        return self.leader.read(key)
