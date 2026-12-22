import unittest
from datetime import datetime, timedelta

from notifier.channels import CHANNELS, ProviderDown
from notifier.service import Customer, Notifier

NOON = datetime(2027, 1, 11, 12, 0)


class FakeProvider:
    """Remembers what it was asked to send. It can be down."""

    def __init__(self):
        self.sent = []
        self.calls = 0
        self.down = False
        self.broken = None

    def __call__(self, address, text):
        self.calls += 1
        if self.broken:
            raise self.broken
        if self.down:
            raise ProviderDown("no answer")
        self.sent.append((address, text))


class NotifierTest(unittest.TestCase):
    def setUp(self):
        self.providers = {c: FakeProvider() for c in CHANNELS}
        self.notifier = Notifier(self.providers)

    def customer(self, channel, quiet=None):
        return Customer(f"{channel}-customer", channel, f"{channel}-address", quiet)

    def run_until_empty(self, now, limit=20):
        """Run the worker at every time a job is due. Returns those times in minutes after ``now``."""
        times = []
        while (due := self.notifier.queue.next_time()) is not None and len(times) < limit:
            now_or_due = max(now, due)
            times.append((now_or_due - now) // timedelta(minutes=1))
            self.notifier.worker.run(now_or_due)
        return times
