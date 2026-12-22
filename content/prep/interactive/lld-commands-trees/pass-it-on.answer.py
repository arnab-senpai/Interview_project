class Approver:
    def __init__(self, name, limit, next=None):
        self.name = name
        self.limit = limit
        self.next = next

    def handle(self, amount, plate=None):
        if amount <= self.limit:
            return self.name
        if self.next is None:
            raise ValueError("nobody can approve this")
        return self.next.handle(amount, plate)


class FraudCheck:
    def __init__(self, bad_plates, next):
        self.bad_plates = bad_plates
        self.next = next

    def handle(self, amount, plate):
        if plate in self.bad_plates:
            return "refused"
        return self.next.handle(amount, plate)


def day_shift():
    manager = Approver("manager", 50000)
    supervisor = Approver("supervisor", 1000, manager)
    return FraudCheck({"KA-66"}, Approver("attendant", 100, supervisor))


def night_shift():
    manager = Approver("manager", 50000)
    return FraudCheck({"KA-66"}, Approver("attendant", 100, manager))
