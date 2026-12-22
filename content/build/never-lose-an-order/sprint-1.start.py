class OrderStore:
    def __init__(self, disk, confirm):
        self.disk = disk
        self.confirm = confirm   # shows "Order placed"
        self.orders = {}         # order id -> amount in rupees
        # 1. Load the orders that an earlier run saved.

    def place(self, order_id, amount):
        self.orders[order_id] = amount
        # 2. Save every order with disk.write(text).
        # 3. Tell the customer.
