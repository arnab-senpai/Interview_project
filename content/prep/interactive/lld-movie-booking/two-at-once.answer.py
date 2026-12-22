class Show:
    def __init__(self, seats, bank, clock):
        self.seats = seats
        self.bank = bank
        self.clock = clock
        self.lock = Lock()

    def book(self, user, names):
        """Returns True if the seats are booked, and False if not."""
        try:
            with self.lock:
                number = self.seats.hold(user, names, self.clock.time())
            paid = self.bank.pay(user)
            with self.lock:
                self.seats.confirm(number, paid, self.clock.time())
        except SeatTaken:
            return False
        return paid
