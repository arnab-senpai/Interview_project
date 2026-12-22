class WeeklyFine:
    def __init__(self, per_week):
        self.per_week = per_week

    def fine(self, days):
        return (days + 6) // 7 * self.per_week


class Reminders:
    def __init__(self, loans, fines, messenger):
        self.loans = loans
        self.fines = fines
        self.messenger = messenger

    def run(self, today):
        sent = 0
        for name, title, days in self.loans.late(today):
            fine = self.fines.fine(days)
            text = f"{title} is {days} days late. Fine: Rs {fine}"
            try:
                self.messenger.send(name, text)
                sent += 1
            except Exception:
                pass  # in real code, log it
        return sent
