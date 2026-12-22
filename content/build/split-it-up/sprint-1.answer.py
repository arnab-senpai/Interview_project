class Orders:
    def __init__(self, machines):
        self.machines = list(machines)

    def machine_for(self, customer):
        """The one machine that has all orders of this customer."""
        return self.machines[number_of(customer) % len(self.machines)]

    def save(self, order):
        self.machine_for(order[0]).add(order)
        return True

    def find(self, customer):
        return self.machine_for(customer).find(customer)

    def total(self):
        """How many orders there are in all."""
        return sum(machine.size() for machine in self.machines)
