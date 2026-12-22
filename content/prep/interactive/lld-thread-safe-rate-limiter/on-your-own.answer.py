class LoginGuard:
    def __init__(self, max_wrong, within, locked_for):
        self.max_wrong = max_wrong
        self.within = within
        self.locked_for = locked_for
        self.wrong = {}          # user -> times of wrong tries
        self.locked_until = {}   # user -> open again from this second on

    def login(self, user, correct, now):
        if now < self.locked_until.get(user, 0):
            return "locked"
        if correct:
            self.wrong.pop(user, None)
            return "in"
        tries = self.wrong.get(user, [])
        recent = [t for t in tries if now - t < self.within]
        recent.append(now)
        self.wrong[user] = recent
        if len(recent) >= self.max_wrong:
            self.locked_until[user] = now + self.locked_for
            del self.wrong[user]
        return "wrong"
