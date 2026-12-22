class OrderStore:
    BATCH = 20          # sync when this many orders are waiting...
    MAX_WAIT_MS = 10    # ...or when the first of them has waited this long

    def __init__(self, disk, confirm):
        self.disk = disk
        self.confirm = confirm
        self.orders = {}
        text = disk.read()
        for line in text.splitlines():
            record, _, check = line.rpartition(",")
            if check == checksum(record):               # a half-written line fails here
                order_id, amount = record.split(",")
                self.orders[order_id] = int(amount)
        if text and not text.endswith("\n"):
            disk.append("\n")                           # the next order starts on its own line
        self.waiting = []                               # saved, not yet safe, not yet confirmed

    def place(self, order_id, amount):
        self.orders[order_id] = amount
        record = f"{order_id},{amount}"
        self.disk.append(f"{record},{checksum(record)}\n")
        self.waiting.append(order_id)
        if len(self.waiting) >= self.BATCH:
            self.flush()

    def tick(self, waited_ms):
        if self.waiting and waited_ms >= self.MAX_WAIT_MS:
            self.flush()

    def flush(self):
        self.disk.sync()                                # one sync makes the whole group safe
        for order_id in self.waiting:
            self.confirm(order_id)
        self.waiting = []
