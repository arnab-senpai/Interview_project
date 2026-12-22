"""The tables, and one connection per request."""

from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager

SCHEMA = """
CREATE TABLE IF NOT EXISTS patients (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    phone TEXT NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS appointments (
    id INTEGER PRIMARY KEY,
    doctor TEXT NOT NULL,
    patient_id INTEGER NOT NULL REFERENCES patients(id),
    starts_at TEXT NOT NULL,              -- UTC
    ends_at TEXT NOT NULL,                -- UTC
    status TEXT NOT NULL DEFAULT 'BOOKED' -- BOOKED or CANCELLED
);
CREATE TABLE IF NOT EXISTS waiting (
    id INTEGER PRIMARY KEY,
    doctor TEXT NOT NULL,
    patient_id INTEGER NOT NULL REFERENCES patients(id),
    day TEXT NOT NULL                     -- a day in India, such as 2027-01-11
);
"""


class Database:
    def __init__(self, path: str) -> None:
        self.path = path
        with self.connect() as conn:
            conn.executescript(SCHEMA)

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        """A connection for one request. Changes are lost unless the request calls conn.commit()."""
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        finally:
            conn.close()
