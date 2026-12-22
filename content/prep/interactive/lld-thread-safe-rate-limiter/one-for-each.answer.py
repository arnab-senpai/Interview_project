class Limiter:
    def __init__(self, size, per_second):
        self.size = size
        self.per_second = per_second
        self.clients = Clients()
        self.lock = Lock()      # only for adding and removing buckets

    def allow(self, name, now):
        """May this client in?"""
        bucket = self.clients.get(name)
        if bucket is None:
            with self.lock:
                bucket = self.clients.get(name)     # look again
                if bucket is None:
                    bucket = Bucket(self.size, self.per_second, now)
                    self.clients.put(name, bucket)
        with bucket.lock:
            return bucket.try_take(now)

    def forget_idle(self, now):
        """Remove the buckets that nobody needs."""
        with self.lock:
            for name in self.clients.names():
                bucket = self.clients.get(name)
                with bucket.lock:
                    if bucket.is_full(now):
                        self.clients.remove(name)
