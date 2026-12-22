class OrderStore:
    def __init__(self, disk, confirm):
        self.disk = disk
        self.confirm = confirm
        self.orders = {}
        # 3. Keep only the lines whose checksum matches.
        # 4. If the file ends in half a line, close it off.

    def place(self, order_id, amount):
        self.orders[order_id] = amount
        # 1. Append one line, with a checksum at the end.
        # 2. Make the line safe, and only then tell the customer.
