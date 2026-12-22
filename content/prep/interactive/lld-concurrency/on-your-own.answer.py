class BoatHouse:
    def __init__(self, boats, max_waiting, notify):
        self.free = list(boats)
        self.out = set()
        self.waiting = []
        self.max_waiting = max_waiting
        self.notify = notify
        self.lock = Lock()

    def rent(self, person):
        with self.lock:
            if self.free:
                boat = self.free.pop(0)
                self.out.add(boat)
                return boat
            if len(self.waiting) >= self.max_waiting:
                raise ValueError("too many people are waiting")
            self.waiting.append(person)
            return None

    def give_back(self, boat):
        with self.lock:
            if boat not in self.out:
                raise ValueError(f"{boat} isn't out")
            if not self.waiting:
                self.out.remove(boat)
                self.free.append(boat)
                return
            person = self.waiting.pop(0)
        self.notify(person, boat)
