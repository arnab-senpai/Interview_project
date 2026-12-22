class Lock:
    """Works like threading.Lock, and shows whether it's closed."""
    def __init__(self):
        self.closed = False
        self.used = 0

    def __enter__(self):
        if self.closed:
            raise RuntimeError("you hold this lock already, so you would wait for ever")
        self.closed = True
        self.used += 1

    def __exit__(self, *error):
        self.closed = False
