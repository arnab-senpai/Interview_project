from collections import Counter


class Balancer:
    def __init__(self, servers):
        self.servers = servers
        self.errors = Counter()   # name -> errors in a row
        self.out = set()          # names that get no requests

    def pick(self):
        fit = [s for s in self.servers if s.name not in self.out]
        if not fit:
            raise ValueError("no server is left")
        return min(fit, key=lambda s: s.open)

    def report(self, server, ok):
        if ok:
            self.errors[server.name] = 0
            return
        self.errors[server.name] += 1
        if self.errors[server.name] >= 3:
            self.out.add(server.name)
