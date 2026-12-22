class Approver:
    def __init__(self, name, limit, next=None):
        self.name = name
        self.limit = limit
        self.next = next

    def handle(self, amount, plate=None):
        return self.name


def day_shift():
    return Approver("attendant", 100)


def night_shift():
    return Approver("attendant", 100)
