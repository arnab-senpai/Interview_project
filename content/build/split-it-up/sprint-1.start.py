class Orders:
    def __init__(self, machines):
        self.machines = list(machines)

    def machine_for(self, customer):
        """The one machine that has all orders of this customer."""
        # 1. Make a number from the name, and pick a machine with it.
        return self.machines[0]

    def save(self, order):
        # 2. An order is (customer, number, amount). Store it on the
        #    customer's machine, and look for it there.
        self.machines[0].add(order)
        return True

    def find(self, customer):
        return self.machines[0].find(customer)

    def total(self):
        """How many orders there are in all."""
        # 3. No single machine knows. Ask every one of them.
        return self.machines[0].size()
