from collections import Counter


class Balancer:
    def __init__(self, servers):
        self.servers = servers
        self.errors = Counter()   # name -> errors in a row
        self.out = set()          # names that get no requests

    def pick(self):
        return self.servers[0]    # always the first one, for now

    def report(self, server, ok):
        pass
