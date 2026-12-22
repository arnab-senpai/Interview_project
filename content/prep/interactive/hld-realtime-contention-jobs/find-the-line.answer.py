class Hub:
    def __init__(self):
        self.where = {}         # topic -> the servers that want to hear it

    def join(self, topic, server):
        self.where.setdefault(topic, set()).add(server)

    def leave(self, topic, server):
        self.where[topic].remove(server)
        if not self.where[topic]:
            del self.where[topic]

    def publish(self, topic, text):
        """Returns how many servers got it."""
        servers = self.where.get(topic, set())
        for server in servers:
            server.deliver(topic, text)
        return len(servers)


class Server:
    def __init__(self, hub):
        self.hub = hub
        self.users = {}         # topic -> the users who wait for it
        self.sent = []          # (user, text)

    def open(self, user, topic):
        if topic not in self.users:
            self.users[topic] = set()
            self.hub.join(topic, self)
        self.users[topic].add(user)

    def close(self, user, topic):
        self.users[topic].remove(user)
        if not self.users[topic]:
            del self.users[topic]
            self.hub.leave(topic, self)

    def deliver(self, topic, text):
        for user in sorted(self.users.get(topic, ())):
            self.sent.append((user, text))
