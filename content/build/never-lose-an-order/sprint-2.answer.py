class OrderStore:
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

    def place(self, order_id, amount):
        self.orders[order_id] = amount
        record = f"{order_id},{amount}"
        self.disk.append(f"{record},{checksum(record)}\n")
        self.disk.sync()                                # now it is on the disk...
        self.confirm(order_id)                          # ...so now it is true
