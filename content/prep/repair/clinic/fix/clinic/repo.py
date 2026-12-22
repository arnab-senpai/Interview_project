"""Every SQL statement of the service."""

from __future__ import annotations

import sqlite3


def add_patient(conn: sqlite3.Connection, name: str, phone: str) -> int:
    return conn.execute("INSERT INTO patients (name, phone) VALUES (?, ?)", (name, phone)).lastrowid


def find_patients(conn: sqlite3.Connection, name: str) -> list[sqlite3.Row]:
    """Patients whose name contains this text."""
    return conn.execute("SELECT * FROM patients WHERE name LIKE ? ORDER BY name", (f"%{name}%",)).fetchall()


def overlapping(conn: sqlite3.Connection, doctor: str, starts_at: str, ends_at: str) -> list[sqlite3.Row]:
    """Booked appointments of this doctor that share time with the given slot."""
    return conn.execute(
        "SELECT * FROM appointments WHERE doctor = ? AND status = 'BOOKED' AND starts_at < ? AND ends_at > ?",
        (doctor, ends_at, starts_at)).fetchall()


def add_appointment(conn: sqlite3.Connection, doctor: str, patient_id: int, starts_at: str, ends_at: str) -> int:
    return conn.execute(
        "INSERT INTO appointments (doctor, patient_id, starts_at, ends_at) VALUES (?, ?, ?, ?)",
        (doctor, patient_id, starts_at, ends_at)).lastrowid


def get_appointment(conn: sqlite3.Connection, appointment_id: int) -> sqlite3.Row | None:
    return conn.execute("SELECT * FROM appointments WHERE id = ?", (appointment_id,)).fetchone()


def set_status(conn: sqlite3.Connection, appointment_id: int, status: str) -> None:
    conn.execute("UPDATE appointments SET status = ? WHERE id = ?", (status, appointment_id))


def booked_between(conn: sqlite3.Connection, doctor: str, from_utc: str, to_utc: str) -> list[sqlite3.Row]:
    """Booked appointments that start at or after the first time and before the second."""
    return conn.execute(
        "SELECT a.*, p.name FROM appointments a JOIN patients p ON p.id = a.patient_id"
        " WHERE a.doctor = ? AND a.status = 'BOOKED' AND a.starts_at >= ? AND a.starts_at < ? ORDER BY a.starts_at",
        (doctor, from_utc, to_utc)).fetchall()


def add_waiting(conn: sqlite3.Connection, doctor: str, patient_id: int, day: str) -> int:
    return conn.execute("INSERT INTO waiting (doctor, patient_id, day) VALUES (?, ?, ?)", (doctor, patient_id, day)).lastrowid


def waiting_for(conn: sqlite3.Connection, doctor: str, day: str) -> list[sqlite3.Row]:
    """People waiting for this doctor on this day, first come first."""
    return conn.execute("SELECT * FROM waiting WHERE doctor = ? AND day = ? ORDER BY id", (doctor, day)).fetchall()


def remove_waiting(conn: sqlite3.Connection, waiting_id: int) -> None:
    conn.execute("DELETE FROM waiting WHERE id = ?", (waiting_id,))
