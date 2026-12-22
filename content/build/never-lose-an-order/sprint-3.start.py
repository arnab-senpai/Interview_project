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
            if check == checksum(record):  # half a line fails here
                order_id, amount = record.split(",")
                self.orders[order_id] = int(amount)
        if text and not text.endswith("\n"):
            disk.append("\n")  # start the next order on its own line
        self.waiting = []  # saved, but not yet safe or confirmed

    def place(self, order_id, amount):
        self.orders[order_id] = amount
        record = f"{order_id},{amount}"
        self.disk.append(f"{record},{checksum(record)}\n")
        # 2. This order is now waiting.
        #    Flush when BATCH orders are waiting.

    def tick(self, waited_ms):
        # Called when no new order is at the door.
        # waited_ms: how long the first waiting order has waited.
        # 3. If that is MAX_WAIT_MS or more, don't wait for a full group.
        ...

    def flush(self):
        # 2. One sync, then confirm everyone who was waiting.
        ...
