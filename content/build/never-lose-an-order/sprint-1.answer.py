class OrderStore:
    def __init__(self, disk, confirm):
        self.disk = disk
        self.confirm = confirm
        self.orders = json.loads(disk.read() or "{}")

    def place(self, order_id, amount):
        self.orders[order_id] = amount
        self.disk.write(json.dumps(self.orders))
        self.confirm(order_id)
