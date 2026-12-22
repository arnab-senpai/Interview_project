class Router:
    def __init__(self, leader, copies):
        self.leader = leader
        self.copies = copies
        self.last = {}        # user -> position of their last write

    def write(self, user, key, value):
        pass

    def read(self, user, key):
        return self.copies[0].read(key)   # fast, and maybe old
