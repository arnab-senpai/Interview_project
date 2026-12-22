import itertools


class Booking:
    def __init__(self, court, hours, until):
        self.court = court
        self.hours = hours
        self.until = until
        self.paid = False

    def counts(self, now):
        return self.paid or now < self.until


class Club:
    def __init__(self, courts, hold_for):
        self.courts = list(courts)
        self.hold_for = hold_for
        self.taken = {}       # (court, hour) -> Booking
        self.bookings = {}    # code -> Booking
        self.codes = itertools.count(1)

    def hold(self, person, first, hours, now):
        wanted = range(first, first + hours)
        for court in self.courts:
            if all(self.is_free(court, hour, now) for hour in wanted):
                booking = Booking(court, wanted, now + self.hold_for)
                for hour in wanted:
                    self.taken[court, hour] = booking
                code = next(self.codes)
                self.bookings[code] = booking
                return code, court
        raise ValueError("no court is free for all these hours")

    def is_free(self, court, hour, now):
        booking = self.taken.get((court, hour))
        return booking is None or not booking.counts(now)

    def confirm(self, code, now):
        booking = self.bookings.get(code)
        if booking is None or booking.paid or not booking.counts(now):
            raise ValueError("unknown, used or too late")
        booking.paid = True

    def cancel(self, code):
        booking = self.bookings.pop(code, None)
        if booking is None:
            raise ValueError("unknown code")
        keys = [(booking.court, hour) for hour in booking.hours]
        mine = [key for key in keys if self.taken.get(key) is booking]
        for key in mine:
            del self.taken[key]
        if not mine:
            raise ValueError("somebody else has these hours now")
