"""What your code runs on. You can use everything here; you don't need to change it.

Forty servers answer our customers. Each of them runs one version of our rules. A change is a new version, and it's
installed on a running server in a moment. Times are in minutes.
"""


class Health:
    """How a group of servers has done: requests, and how many of them failed or took too long."""

    def __init__(self, requests=0, errors=0):
        self.requests, self.errors = requests, errors

    @property
    def rate(self):
        """The share of requests that failed, from 0 to 1."""
        return self.errors / self.requests if self.requests else 0


class Fleet:
    """All our servers, and what we have measured on each of them."""

    def __init__(self, count=40, version="v1"):
        self.names = [f"server {n + 1}" for n in range(count)]
        self.versions = {name: version for name in self.names}
        self.measured = {name: [] for name in self.names}  # (minute, requests, errors)

    def version(self, name):
        """Which version does this server run?"""
        return self.versions[name]

    def install(self, name, version):
        """Puts a version on one server."""
        self.versions[name] = version

    def health(self, names, since):
        """How these servers have done together since this minute."""
        rows = [row for name in names for row in self.measured[name] if row[0] >= since]
        return Health(sum(r[1] for r in rows), sum(r[2] for r in rows))
