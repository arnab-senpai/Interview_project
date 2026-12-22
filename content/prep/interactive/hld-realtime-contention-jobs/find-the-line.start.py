class Hub:
    def __init__(self):
        self.where = {}         # topic -> the servers that want to hear it

    def join(self, topic, server):
        pass

    def leave(self, topic, server):
        pass

    def publish(self, topic, text):
        """Returns how many servers got it."""
        return 0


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
        pass

    def deliver(self, topic, text):
        for user in sorted(self.users.get(topic, ())):
            self.sent.append((user, text))
