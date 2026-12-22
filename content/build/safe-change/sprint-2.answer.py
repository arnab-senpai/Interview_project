class Rollout:
    WAVES = (1, 4, 12, 40)  # how many servers have it after each wave
    WAIT = 10  # minutes between two waves
    LIMIT = 0.02  # at most 2% of the requests may fail

    def __init__(self, fleet):
        self.fleet = fleet
        self.change = None  # the change that is on its way
        self.old = None  # the version from before
        self.wave = 0  # the current wave: 0, 1, 2 or 3
        self.since = 0  # the minute in which it began

    def start(self, change, now):
        """There is a new change. Bring it to the servers."""
        self.old = self.fleet.version(self.fleet.names[0])
        self.change, self.wave = change, 0
        self.install_wave(now)

    def new_servers(self):
        """The servers that should have the change in this wave."""
        return self.fleet.names[:self.WAVES[self.wave]]

    def install_wave(self, now):
        for server in self.new_servers():
            self.fleet.install(server, self.change)
        self.since = now
        if self.wave == len(self.WAVES) - 1:
            self.change = None  # it is everywhere, and we're done

    def judge(self):
        """How do the servers with the change do? "good" or "bad"."""
        new = self.fleet.health(self.new_servers(), self.since)
        return "bad" if new.rate > self.LIMIT else "good"

    def undo(self):
        """Put the old version back, and stop."""
        for server in self.new_servers():
            self.fleet.install(server, self.old)
        self.change = None

    def tick(self, now):
        """Runs once a minute."""
        if self.change is None:
            return
        if self.judge() == "bad":
            self.undo()
        elif now - self.since >= self.WAIT:
            self.wave += 1
            self.install_wave(now)
