"""What the desk can do."""

from __future__ import annotations

import sqlite3

from . import repo
from .clock import add_minutes, to_india, to_utc
from .db import Database

SLOT_MINUTES = 30


class BookingError(Exception):
    """The desk cannot do this. The message is shown on the screen."""


class Clinic:
    def __init__(self, db: Database) -> None:
        self.db = db

    def register(self, name: str, phone: str) -> int:
        with self.db.connect() as conn:
            patient_id = repo.add_patient(conn, name, phone)
            conn.commit()
            return patient_id

    def search(self, name: str) -> list[str]:
        with self.db.connect() as conn:
            return [row["name"] for row in repo.find_patients(conn, name)]

    def book(self, doctor: str, patient_id: int, starts_at: str) -> int:
        """Book a 30-minute slot that starts at this India time."""
        start = to_utc(starts_at)
        end = add_minutes(start, SLOT_MINUTES)
        with self.db.connect() as conn:
            if repo.overlapping(conn, doctor, start, end):
                raise BookingError(f"{doctor} is busy at {starts_at}")
            appointment_id = repo.add_appointment(conn, doctor, patient_id, start, end)
            conn.commit()
            return appointment_id

    def cancel(self, appointment_id: int) -> dict:
        """Cancel a booked appointment."""
        with self.db.connect() as conn:
            row = repo.get_appointment(conn, appointment_id)
            if row is None or row["status"] != "BOOKED":
                raise BookingError("There is no such booking")
            repo.set_status(conn, appointment_id, "CANCELLED")
            moved_up = self._move_up(conn, row)
            conn.commit()  # one commit for both, so they happen together or not at all
            return {"status": "CANCELLED", "moved_up": moved_up}

    def _move_up(self, conn: sqlite3.Connection, slot: sqlite3.Row) -> int | None:
        """Give the slot to the person who has waited longest for this doctor on this day. Returns the new appointment."""
        day = to_india(slot["starts_at"])[:10]
        queue = repo.waiting_for(conn, slot["doctor"], day)
        if not queue:
            return None
        repo.remove_waiting(conn, queue[0]["id"])
        return repo.add_appointment(conn, slot["doctor"], queue[0]["patient_id"], slot["starts_at"], slot["ends_at"])

    def day_list(self, doctor: str, day: str) -> list[dict]:
        """The appointments of one day in India, in order."""
        with self.db.connect() as conn:
            midnight = to_utc(f"{day} 00:00")
            rows = repo.booked_between(conn, doctor, midnight, add_minutes(midnight, 24 * 60))
            return [{"at": to_india(row["starts_at"]), "patient": row["name"]} for row in rows]

    def wait(self, doctor: str, patient_id: int, day: str) -> None:
        with self.db.connect() as conn:
            repo.add_waiting(conn, doctor, patient_id, day)
            conn.commit()

    def waiting(self, doctor: str, day: str) -> list[int]:
        with self.db.connect() as conn:
            return [row["patient_id"] for row in repo.waiting_for(conn, doctor, day)]
