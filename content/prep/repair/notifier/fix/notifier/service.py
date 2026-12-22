"""What other services call."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from .channels import Provider, build_senders
from .queue import Job, JobQueue
from .quiet import QuietHours, allowed_from
from .worker import Worker


@dataclass
class Customer:
    id: str
    channel: str
    address: str
    quiet: QuietHours | None = None


class Notifier:
    def __init__(self, providers: dict[str, Provider]) -> None:
        self.queue = JobQueue()
        self.worker = Worker(self.queue, build_senders(providers))
        self._seen: set[tuple] = set()

    def remind(self, customer: Customer, topic: str, text: str, now: datetime) -> Job | None:
        """Queue a reminder. The same topic goes to a customer at most once a day, however often this is called.

        Returns the job, or None when today's reminder was queued before.
        """
        key = (customer.id, topic, now.date())
        if key in self._seen:
            return None
        self._seen.add(key)
        job = Job(customer.channel, customer.address, text)
        self.queue.put(job, allowed_from(customer.quiet, customer.channel, now))
        return job
