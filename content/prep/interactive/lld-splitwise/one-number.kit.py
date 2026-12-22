class Equal:
    def __init__(self, people):
        self.people = people

    def shares(self, amount):
        base, extra = divmod(amount, len(self.people))
        return {name: base + (i < extra) for i, name in enumerate(self.people)}


class Exact:
    def __init__(self, amounts):
        self.amounts = amounts

    def shares(self, amount):
        return dict(self.amounts)
