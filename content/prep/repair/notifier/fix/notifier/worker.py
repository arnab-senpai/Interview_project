"""Takes due jobs from the queue, sends them, and plans the next try."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime, timedelta

from .channels import ProviderDown
from .queue import Job, JobQueue

MAX_TRIES = 3
FIRST_WAIT = timedelta(minutes=1)


class Worker:
    def __init__(self, queue: JobQueue, senders: dict[str, Callable[[str, str], None]]) -> None:
        self.queue = queue
        self.senders = senders

    def run(self, now: datetime) -> int:
        """Handle every job that is due. Returns how many were sent."""
        sent = 0
        while (job := self.queue.take_due(now)) is not None:
            self._handle(job, now)
            sent += job.status == "SENT"
        return sent

    def _handle(self, job: Job, now: datetime) -> None:
        try:
            self.senders[job.channel](job.address, job.text)
        except ProviderDown as error:
            job.errors.append(str(error))
            self._try_later(job, now)
        except Exception as error:  # trying again would fail in the same way
            job.errors.append(str(error))
            job.status = "FAILED"
        else:
            job.status = "SENT"

    def _try_later(self, job: Job, now: datetime) -> None:
        """Wait 1 minute, then twice as long each time. After the last try the job has failed."""
        job.tries += 1
        if job.tries >= MAX_TRIES:
            job.status = "FAILED"
            return
        self.queue.put(job, now + FIRST_WAIT * 2 ** (job.tries - 1))
