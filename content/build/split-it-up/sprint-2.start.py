class Orders:
    PARTS = 64  # how many parts the orders are split into, for good

    def __init__(self, machines):
        self.machines = list(machines)
        # The board. self.home[part] is the machine where that part lives.
        self.home = []
        for part in range(self.PARTS):
            self.home.append(self.machines[part % len(self.machines)])

    def part_of(self, customer):
        """The part that this customer belongs to. It never changes."""
        # 1. Like machine_for in sprint 1, but with the number of parts.
        return 0

    def save(self, order):
        part = self.part_of(order[0])
        self.home[part].add(order, part)
        return True

    def find(self, customer):
        part = self.part_of(customer)
        return self.home[part].find(customer, part)

    def total(self):
        """How many orders there are in all."""
        return sum(machine.size() for machine in self.machines)

    def move(self, part, new):
        """Moves one part to another machine."""
        # 2. Copy its orders, change the board, delete the old copy.

    def add_machine(self, new):
        """A new machine arrives, still empty."""
        self.machines.append(new)
        # 3. Move parts to it until it has its fair share.
