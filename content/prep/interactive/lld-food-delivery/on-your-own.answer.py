class Repair:
    def __init__(self, owner, job):
        self.owner = owner
        self.job = job
        self.status = None
        self.mechanic = None


class Workshop:
    def __init__(self, mechanics):
        self.mechanics = mechanics
        self.busy = set()
        self.repairs = []           # the number is the place in the list
        self.listeners = []

    def bring(self, owner, job):
        able = [m for m, jobs in self.mechanics.items() if job in jobs]
        if not able:
            raise ValueError(f"nobody can do {job}")
        number = len(self.repairs)
        self.repairs.append(Repair(owner, job))
        self.change(number, "waiting")
        for name in able:
            if name not in self.busy:
                self.start(name, number)
                break
        return number

    def finish(self, number):
        repair = self.need(number, "in work")
        self.busy.remove(repair.mechanic)
        self.change(number, "ready")
        for other, waiting in enumerate(self.repairs):
            can_do = waiting.job in self.mechanics[repair.mechanic]
            if waiting.status == "waiting" and can_do:
                self.start(repair.mechanic, other)
                break

    def collect(self, number, owner):
        self.need(number, "ready", owner)
        self.change(number, "collected")

    def cancel(self, number, owner):
        self.need(number, "waiting", owner)
        self.change(number, "cancelled")

    def status(self, number):
        return self.need(number).status

    def mechanic(self, number):
        return self.need(number).mechanic

    def start(self, name, number):
        self.busy.add(name)
        self.repairs[number].mechanic = name
        self.change(number, "in work")

    def change(self, number, status):
        self.repairs[number].status = status
        for listener in self.listeners:
            listener(number, status)

    def need(self, number, status=None, owner=None):
        if number not in range(len(self.repairs)):
            raise ValueError("unknown repair")
        repair = self.repairs[number]
        if status is not None and repair.status != status:
            raise ValueError(f"it's {repair.status}, not {status}")
        if owner is not None and repair.owner != owner:
            raise ValueError(f"it doesn't belong to {owner}")
        return repair
