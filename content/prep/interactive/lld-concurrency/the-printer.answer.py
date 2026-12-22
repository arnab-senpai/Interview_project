class ReceiptQueue:
    def __init__(self, limit):
        self.limit = limit
        self.receipts = []
        self.lock = Lock()

    def offer(self, receipt):
        """Returns True, or False if there's no room. Never waits."""
        with self.lock:
            if len(self.receipts) >= self.limit:
                return False
            self.receipts.append(receipt)
            return True

    def take(self):
        """Returns the oldest receipt, or None."""
        with self.lock:
            if not self.receipts:
                return None
            return self.receipts.pop(0)


class Gate:
    def __init__(self, queue, sms):
        self.queue = queue
        self.sms = sms

    def car_left(self, receipt):
        if self.queue.offer(receipt):
            return "printed soon"
        self.sms.send(receipt)
        return "sent by sms"
