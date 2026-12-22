"""Quiet hours: when a customer does not want to be woken."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, time, timedelta


@dataclass(frozen=True)
class QuietHours:
    start: time  # quiet from this minute on
    end: time  # the first minute that is allowed again


def allowed_from(quiet: QuietHours | None, channel: str, at: datetime) -> datetime:
    """The earliest moment, at or after ``at``, when this channel may be used."""
    if quiet is None or channel == "email":
        return at
    clock = at.time()
    if quiet.start <= quiet.end:
        is_quiet = quiet.start <= clock < quiet.end
    else:  # crosses midnight
        is_quiet = clock >= quiet.start or clock < quiet.end
    if not is_quiet:
        return at
    end = datetime.combine(at.date(), quiet.end)
    return end if end > at else end + timedelta(days=1)
