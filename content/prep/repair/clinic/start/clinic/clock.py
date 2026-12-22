"""India time outside, UTC in the database. Both are text such as '2027-01-11 09:00'."""

from __future__ import annotations

from datetime import datetime, timedelta

FORMAT = "%Y-%m-%d %H:%M"
INDIA = timedelta(hours=5, minutes=30)


def to_utc(india: str) -> str:
    return (datetime.strptime(india, FORMAT) - INDIA).strftime(FORMAT)


def to_india(utc: str) -> str:
    return (datetime.strptime(utc, FORMAT) + INDIA).strftime(FORMAT)


def add_minutes(text: str, minutes: int) -> str:
    return (datetime.strptime(text, FORMAT) + timedelta(minutes=minutes)).strftime(FORMAT)
