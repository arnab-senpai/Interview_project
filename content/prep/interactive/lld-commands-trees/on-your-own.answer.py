class Dish:
    def __init__(self, name, cost):
        self.name = name
        self.cost = cost

    def price(self):
        return self.cost


class Combo:
    def __init__(self, name, items, percent_off):
        self.name = name
        self.items = items
        self.percent_off = percent_off

    def price(self):
        full = sum(item.price() for item in self.items)
        return full * (100 - self.percent_off) // 100


class Add:
    def __init__(self, items, item):
        self.items = items
        self.item = item

    def execute(self):
        self.items.append(self.item)

    def undo(self):
        self.items.pop()


class Remove:
    def __init__(self, items, name):
        self.items = items
        self.name = name

    def execute(self):
        names = [item.name for item in self.items]
        if self.name not in names:
            raise ValueError(f"no {self.name} in the cart")
        self.place = names.index(self.name)
        self.item = self.items.pop(self.place)

    def undo(self):
        self.items.insert(self.place, self.item)


class Cart:
    def __init__(self):
        self.items = []
        self.done = []

    def _run(self, command):
        command.execute()
        self.done.append(command)

    def add(self, item):
        self._run(Add(self.items, item))

    def remove(self, name):
        self._run(Remove(self.items, name))

    def undo(self):
        if self.done:
            self.done.pop().undo()

    def names(self):
        return [item.name for item in self.items]

    def total(self):
        return sum(item.price() for item in self.items)
