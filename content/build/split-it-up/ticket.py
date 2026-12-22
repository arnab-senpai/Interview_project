class Orders:
    def __init__(self, machines):
        self.machine = machines[0]

    def save(self, order):
        self.machine.add(order)
        return True

    def find(self, customer):
        return self.machine.find(customer)

    def total(self):
        return self.machine.size()
