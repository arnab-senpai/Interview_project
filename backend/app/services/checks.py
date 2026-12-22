"""Baselines and checkpoints: a timed page with its own questions, answers saved as they are written, and an honest
result per question at the end. A solved or failed problem is also logged as an attempt, so its re-solve gets a date."""

from __future__ import annotations

import json
import random
import uuid
from datetime import datetime
from typing import Any, get_args

from backend.app.content.prep import Check, get_prep
from backend.app.db.database import get_conn, utc_now_iso
from backend.app.services import prep, schedule

RESULTS = get_args(prep.Result)
NOTE = "_next"  # beside the answers: what to do differently in the next assessment
CREDIT = {"clean": 1.0, "hint": 0.5}


def confidence(results: dict[str, str]) -> prep.Confidence:
    share = sum(CREDIT.get(r, 0.0) for r in results.values()) / max(1, len(results))
    return "solid" if share >= 0.85 else "ok" if share >= 0.5 else "shaky"


def overview(user_id: str, check: Check) -> dict[str, Any]:
    content = get_prep()
    task_id = content.check_tasks.get(check.id)
    return {"id": check.id, "title": check.title, "summary": check.summary, "minutes": check.minutes,
            "assessment": check.assessment, "lastNote": last_note(user_id) if check.assessment else None,
            "items": [{"id": i.id, "kind": i.kind, "minutes": i.minutes, "title": i.title, "difficulty": i.difficulty}
                      for i in check.items],
            "task": content.task_json(task_id) if task_id else None, "runs": runs(user_id, check.id)}


def runs(user_id: str, check_id: str) -> list[dict[str, Any]]:
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM prep_checks WHERE user_id = ? AND check_id = ? ORDER BY started_at DESC",
                            (user_id, check_id)).fetchall()
    return [{"id": r["id"], "startedOn": r["started_on"], "finished": bool(r["finished_at"]), "seconds": r["seconds"],
             "confidence": confidence(json.loads(r["results"])) if r["results"] else None} for r in rows]


def last_note(user_id: str) -> str | None:
    """What the learner wanted to do differently after their latest finished assessment."""
    sets = [c.id for c in get_prep().checks.values() if c.assessment]
    with get_conn() as conn:
        rows = conn.execute(f"SELECT answers FROM prep_checks WHERE user_id = ? AND finished_at IS NOT NULL"
                            f" AND check_id IN ({','.join('?' * len(sets))}) ORDER BY finished_at DESC",
                            (user_id, *sets)).fetchall()
    return next((n for r in rows if (n := json.loads(r["answers"]).get(NOTE))), None)


def time_review(check: Check, answers: dict[str, Any], results: dict[str, str], seconds: int) -> list[str]:
    """Where the time went, in plain sentences: what an assessment teaches besides the problems."""
    spent = {i.id: (answers.get(i.id) or {}).get("seconds", 0) / 60 for i in check.items}
    name = {i.id: f"question {n}" for n, i in enumerate(check.items, 1)}
    share = {i.id: i.minutes for i in check.items}
    solved = {i for i, r in results.items() if r in ("clean", "hint")}
    out: list[str] = []
    starved = [i for i in share if i not in solved and spent[i] < share[i] / 2]
    greedy = [i for i in share if spent[i] > share[i] * 1.4]
    for g in greedy:
        cost = [i for i in starved if i != g]
        if cost:
            out.append(f"{name[g].capitalize()} took {spent[g]:.0f} minutes, and {name[cost[0]]} got {spent[cost[0]]:.0f}. "
                       f"Set a limit before you start: at {share[g]} minutes, write down the slower version that works and move on.")
        elif g not in solved:
            out.append(f"{name[g].capitalize()} took {spent[g]:.0f} minutes and stayed open. Past {share[g]} minutes, "
                       "a slower version that works is worth more than a clever one that does not.")
    for i in starved:
        if spent[i] < 3 and not greedy:
            out.append(f"You hardly opened {name[i]}. Read every question in the first five minutes, because the last one may be the easiest.")
    left = check.minutes - seconds / 60
    if left >= 15 and len(solved) < len(share):
        out.append(f"You stopped with {left:.0f} minutes left and something still open. In a real assessment, a partial answer can still pass some of the tests.")
    elif left >= 15:
        out.append(f"All solved with {left:.0f} minutes left. Use such minutes to test the empty input, one element, and the largest size the question allows.")
    elif left < -1:
        out.append(f"You went {-left:.0f} minutes over. The real page closes at zero, so submit something for every question ten minutes before the end.")
    return out or ["The time was shared out about as planned. Keep that, and look at the solutions themselves."]


def save_note(user_id: str, run_id: str, note: str) -> None:
    row = _row(user_id, run_id)
    if not row["finished_at"] or not get_prep().checks[row["check_id"]].assessment:
        raise prep.DrillError(400, "Only a finished assessment has a note")
    answers = {**json.loads(row["answers"]), NOTE: note.strip()}
    with get_conn() as conn:
        conn.execute("UPDATE prep_checks SET answers = ?, updated_at = ? WHERE id = ?",
                     (json.dumps(answers), utc_now_iso(), run_id))


def _run_json(row: dict[str, Any]) -> dict[str, Any]:
    content = get_prep()
    check = content.checks[row["check_id"]]
    picks, answers = json.loads(row["picks"]), json.loads(row["answers"])
    results = json.loads(row["results"]) if row["results"] else {}
    finished = bool(row["finished_at"])
    due = {k: r["due_on"] for k, r in prep._resolves(row["user_id"]).items()} if finished else {}
    items = []
    for i in check.items:
        pid = picks.get(i.id)
        items.append({"id": i.id, "kind": i.kind, "minutes": i.minutes, "title": i.title, "prompt": i.prompt,
                      "designId": i.design_id, "parts": prep.writeup_parts() if i.kind == "design" else None,
                      "problem": {**content.problem_json(pid, hide_pattern=not finished), "dueOn": due.get(pid)}
                      if pid in content.problems else None,
                      "answer": answers.get(i.id), "result": results.get(i.id)})
    return {"id": row["id"], "checkId": check.id, "title": check.title, "summary": check.summary,
            "minutes": check.minutes, "startedOn": row["started_on"], "startedAt": row["started_at"],
            "finished": finished, "seconds": row["seconds"], "items": items,
            "after": check.after if finished else None, "assessment": check.assessment,
            "review": time_review(check, answers, results, row["seconds"] or 0) if finished and check.assessment else None,
            "note": answers.get(NOTE), "confidence": confidence(results) if results else None}


def _row(user_id: str, run_id: str) -> dict[str, Any]:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM prep_checks WHERE id = ? AND user_id = ?", (run_id, user_id)).fetchone()
    if not row or row["check_id"] not in get_prep().checks:
        raise prep.DrillError(404, "Unknown check")
    return dict(row)


def get_run(user_id: str, run_id: str) -> dict[str, Any]:
    return _run_json(_row(user_id, run_id))


def start(user_id: str, check: Check, rng: random.Random | None = None, now: datetime | None = None) -> dict[str, Any]:
    """A new run, or the open one: leaving the page and coming back never swaps the questions."""
    for r in runs(user_id, check.id):
        if not r["finished"]:
            return get_run(user_id, r["id"])
    rng = rng or random.Random()
    content = get_prep()
    today = prep.user_today(user_id, now)
    plan = prep.get_plan(user_id)
    planned = set(schedule.for_plan(plan).item_week) if plan else set()
    reached = prep.patterns_met(plan, today, at_least=prep.MIN_DRILL_PATTERNS) if plan else None
    week = content.tasks[content.check_tasks[check.id]][0] if check.id in content.check_tasks else 3
    picks: dict[str, str] = {}
    for i in check.items:
        if i.kind != "problem":
            continue
        pick = prep.pick_problem(user_id, max(1, week), set(picks.values()), rng, i.patterns or reached,
                                 i.difficulty or "medium", planned)
        if pick:
            picks[i.id] = pick
    rid, stamp = uuid.uuid4().hex, utc_now_iso()
    with get_conn() as conn:
        conn.execute("INSERT INTO prep_checks (id, user_id, check_id, picks, answers, started_on, started_at, updated_at)"
                     " VALUES (?, ?, ?, ?, '{}', ?, ?, ?)",
                     (rid, user_id, check.id, json.dumps(picks), today.isoformat(), stamp, stamp))
    return get_run(user_id, rid)


def save_answers(user_id: str, run_id: str, answers: dict[str, dict[str, Any]]) -> None:
    row = _row(user_id, run_id)
    if row["finished_at"]:
        raise prep.DrillError(409, "This check is finished")
    kinds = {i.id: i.kind for i in get_prep().checks[row["check_id"]].items}
    if set(answers) - set(kinds):
        raise prep.DrillError(400, "Unknown question")
    current = json.loads(row["answers"])
    current.update({k: prep.clean_answer(a, kinds[k] == "design") for k, a in answers.items()})
    with get_conn() as conn:
        conn.execute("UPDATE prep_checks SET answers = ?, updated_at = ? WHERE id = ? AND finished_at IS NULL",
                     (json.dumps(current), utc_now_iso(), run_id))


def finish(user_id: str, run_id: str, results: dict[str, str], seconds: int, now: datetime | None = None) -> dict[str, Any]:
    row = _row(user_id, run_id)
    content = get_prep()
    check = content.checks[row["check_id"]]
    if set(results) != {i.id for i in check.items} or any(r not in RESULTS for r in results.values()):
        raise prep.DrillError(400, "Say how each question went")
    stamp = utc_now_iso()
    with get_conn() as conn:
        done = conn.execute("UPDATE prep_checks SET results = ?, seconds = ?, finished_at = ?, updated_at = ?"
                            " WHERE id = ? AND finished_at IS NULL",
                            (json.dumps(results), seconds, stamp, stamp, run_id)).rowcount
    if not done:
        raise prep.DrillError(409, "This check is finished")
    picks, answers = json.loads(row["picks"]), json.loads(row["answers"])
    for i in check.items:
        if picks.get(i.id) in content.problems:
            spent = round((answers.get(i.id) or {}).get("seconds", 0) / 60) or i.minutes
            prep.log_attempt(user_id, picks[i.id], max(1, min(300, spent)), results[i.id], None, None, now)  # type: ignore[arg-type]
    task_id = content.check_tasks.get(check.id)
    if task_id:
        prep.set_task(user_id, task_id, True, confidence(results), "Timed check", now)
    return get_run(user_id, run_id)
