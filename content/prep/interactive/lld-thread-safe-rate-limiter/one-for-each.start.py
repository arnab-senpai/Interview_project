class Limiter:
    def __init__(self, size, per_second):
        self.size = size
        self.per_second = per_second
        self.clients = Clients()
        self.lock = Lock()      # only for adding and removing buckets

    def allow(self, name, now):
        """May this client in?"""
        pass

    def forget_idle(self, now):
        """Remove the buckets that nobody needs."""
        pass
