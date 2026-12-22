"""Quiet hours: when a customer does not want to be woken."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, time


@dataclass(frozen=True)
class QuietHours:
    start: time  # quiet from this minute on
    end: time  # the first minute that is allowed again


def allowed_from(quiet: QuietHours | None, channel: str, at: datetime) -> datetime:
    """The earliest moment, at or after ``at``, when this channel may be used."""
    # TODO: finish this.
    # - Email is always allowed. Quiet hours are for sms and push.
    # - During quiet hours, the answer is the moment they end.
    # - Quiet hours can cross midnight: from 22:00 to 07:00 means the end is on the next morning.
    # - Without quiet hours, or outside them, the answer is ``at``.
    return at
