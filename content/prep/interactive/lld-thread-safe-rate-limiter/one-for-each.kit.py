class Lock:
    """Works like threading.Lock. Whoever finds it closed waits, and goes on when it opens."""
    def __init__(self):
        self.closed = False
        self.waiting = []
        self.used = 0

    def __enter__(self):
        if self.closed:
            raise RuntimeError("you hold this lock already, so you would wait for ever")
        self.closed = True
        self.used += 1

    def __exit__(self, *error):
        self.closed = False
        while self.waiting and not self.closed:
            self.waiting.pop(0)()


class Bucket:
    def __init__(self, size, per_second, now):
        self.size, self.per_second = size, per_second
        self.tokens, self.last = size, now
        self.lock = Lock()

    def _refill(self, now):
        passed = max(0, now - self.last)
        self.tokens = min(self.size, self.tokens + passed * self.per_second)
        self.last = max(self.last, now)

    def try_take(self, now):
        """Only call this while you hold self.lock."""
        self._refill(now)
        if self.tokens < 1:
            return False
        self.tokens -= 1
        return True

    def is_full(self, now):
        """Only call this while you hold self.lock."""
        self._refill(now)
        return self.tokens >= self.size


class Clients:
    """The buckets of all clients."""
    _other = None

    def __init__(self):
        self.buckets = {}

    def get(self, name):
        bucket = self.buckets.get(name)
        if self._other:
            after, lock, request = self._other
            self._other = (after - 1, lock, request) if after > 1 else None
            if after == 1:
                lock.waiting.append(request) if lock.closed else request()
        return bucket

    def put(self, name, bucket):
        self.buckets[name] = bucket

    def names(self):
        return list(self.buckets)

    def remove(self, name):
        del self.buckets[name]


def another_request(limiter, name, now, answers, after=1):
    """Right after the next `get` (or the one after it), the same client asks a second time."""
    limiter.clients._other = (after, limiter.lock, lambda: answers.append(limiter.allow(name, now)))
