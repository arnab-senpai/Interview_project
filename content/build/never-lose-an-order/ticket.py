class OrderStore:
    def __init__(self, disk, confirm):
        self.disk = disk
        self.confirm = confirm
        self.orders = {}
        for line in disk.read().splitlines():
            order_id, amount = line.split(",")
            self.orders[order_id] = int(amount)

    def place(self, order_id, amount):
        self.orders[order_id] = amount
        self.disk.append(f"{order_id},{amount}\n")   # save the order
        self.confirm(order_id)                       # tell the customer "Order placed"
