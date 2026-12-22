# Clinic

The booking service of a small clinic. The desk books appointments with doctors, looks up patients, and prints the list for a day. Data lives in SQLite.

It needs Python 3.10 or later and nothing else. Run the tests from this folder:

    python -m unittest

## Where things are

| File | What it does |
|---|---|
| `clinic/service.py` | The rules: what the desk can do |
| `clinic/repo.py` | Every SQL statement |
| `clinic/db.py` | The tables, and one connection per request |
| `clinic/clock.py` | Changing between India time and the UTC times in the database |

Times come in as India time, such as `2027-01-11 09:00`. The database keeps UTC as text, in the same form.

## Open tickets

1. **"We cannot book back to back."** A patient has 10:00 to 10:30, and the system refuses 10:30 for the next one.
2. **"I cancelled it, and it is still on the list."** The screen says cancelled. After a reload the appointment is back.
3. **"Searching for D'Souza crashes."**
4. **"The first patients of the day are missing."** Early appointments show up on the day before.
5. **The waiting list is not finished.** People can join it. When a slot opens up, nobody is moved into it. The rules are in the comment in `service.py`.
