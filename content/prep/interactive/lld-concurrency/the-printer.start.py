class ReceiptQueue:
    def __init__(self, limit):
        self.limit = limit
        self.receipts = []
        self.lock = Lock()

    def offer(self, receipt):
        """Returns True, or False if there's no room. Never waits."""
        pass

    def take(self):
        """Returns the oldest receipt, or None."""
        pass


class Gate:
    def __init__(self, queue, sms):
        self.queue = queue
        self.sms = sms

    def car_left(self, receipt):
        pass
