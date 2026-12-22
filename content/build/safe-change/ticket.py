class Rollout:
    def __init__(self, fleet):
        self.fleet = fleet

    def start(self, change, now):
        """There is a new change. Bring it to the servers."""
        for server in self.fleet.names:
            self.fleet.install(server, change)

    def tick(self, now):
        """Runs once a minute."""
