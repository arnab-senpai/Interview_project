class Leader:
    def __init__(self):
        self.data = {}
        self.log = []

    def write(self, key, value):
        self.data[key] = value
        self.log.append((key, value))
        return len(self.log)

    def read(self, key):
        return self.data.get(key)


class Copy:
    def __init__(self, leader):
        self.leader = leader
        self.data = {}
        self.position = 0     # how much of the log it has

    def catch_up(self):
        for key, value in self.leader.log[self.position:]:
            self.data[key] = value
        self.position = len(self.leader.log)

    def read(self, key):
        return self.data.get(key)
