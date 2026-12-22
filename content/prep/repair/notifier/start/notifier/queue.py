"""Jobs that wait for their time."""

from __future__ import annotations

import heapq
import itertools
from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class Job:
    channel: str
    address: str
    text: str
    status: str = "WAITING"  # WAITING, SENT or FAILED
    tries: int = 0
    errors: list[str] = field(default_factory=list)


class JobQueue:
    """Gives out jobs whose time has come, the earliest first."""

    def __init__(self) -> None:
        self._heap: list[tuple[datetime, int, Job]] = []
        self._order = itertools.count()  # two jobs of the same time come out in the order they went in

    def put(self, job: Job, not_before: datetime) -> None:
        heapq.heappush(self._heap, (not_before, next(self._order), job))

    def take_due(self, now: datetime) -> Job | None:
        if self._heap and self._heap[0][0] <= now:
            return heapq.heappop(self._heap)[2]
        return None

    def next_time(self) -> datetime | None:
        """When the next job is due, or None when the queue is empty."""
        return self._heap[0][0] if self._heap else None

    def __len__(self) -> int:
        return len(self._heap)
