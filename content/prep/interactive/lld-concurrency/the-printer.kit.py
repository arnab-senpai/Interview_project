class Lock:
    """Works like threading.Lock, and shows whether it's closed."""
    def __init__(self):
        self.closed = False

    def __enter__(self):
        if self.closed:
            raise RuntimeError("you hold this lock already, so you would wait for ever")
        self.closed = True

    def __exit__(self, *error):
        self.closed = False


class Sms:
    """A slow company somewhere on the network."""
    def __init__(self):
        self.sent = []

    def send(self, receipt):
        self.sent.append(receipt)
