"""Machine coding runs: one file, one clock, results as the browser reports them, then a review of the learner's code."""

from __future__ import annotations

import json
import uuid
from datetime import datetime
from typing import Any

from backend.app.content.machine import MachineBuild
from backend.app.content.prep import get_prep
from backend.app.db.database import get_conn, utc_now_iso
from backend.app.services import prep

STAGES = ("must", "hidden", "surprise")


def _all_pass(results: dict[str, Any], stage: str) -> bool:
    r = results.get(stage)
    return bool(r) and r["passed"] == r["total"]


def confidence(results: dict[str, Any], seconds: int, minutes: int) -> prep.Confidence:
    """Solid: everything, inside the clock. OK: the must-haves and half of the hidden scenarios."""
    if all(_all_pass(results, s) for s in STAGES) and seconds <= minutes * 60:
        return "solid"
    hidden = results.get("hidden")
    return "ok" if _all_pass(results, "must") and hidden and hidden["passed"] * 2 >= hidden["total"] else "shaky"


def runs(user_id: str, build_id: str) -> list[dict[str, Any]]:
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM prep_machine_runs WHERE user_id = ? AND build_id = ? ORDER BY started_at DESC",
                            (user_id, build_id)).fetchall()
    return [_summary(dict(r)) for r in rows]


def _summary(row: dict[str, Any]) -> dict[str, Any]:
    build = get_prep().machine[row["build_id"]]
    results = json.loads(row["results"])
    return {"id": row["id"], "startedOn": row["started_on"], "startedAt": row["started_at"],
            "finished": bool(row["finished_at"]), "seconds": row["seconds"], "results": results,
            "confidence": confidence(results, row["seconds"] or 0, build.meta.minutes) if row["finished_at"] else None}


def overview(user_id: str, build: MachineBuild) -> dict[str, Any]:
    content = get_prep()
    task_id = content.machine_tasks.get(build.meta.id)
    return {"id": build.meta.id, "title": build.meta.title, "summary": build.meta.summary, "minutes": build.meta.minutes,
            "task": content.task_json(task_id) if task_id else None, "runs": runs(user_id, build.meta.id)}


def _row(user_id: str, run_id: str) -> dict[str, Any]:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM prep_machine_runs WHERE id = ? AND user_id = ?", (run_id, user_id)).fetchone()
    if not row or row["build_id"] not in get_prep().machine:
        raise prep.DrillError(404, "Unknown build")
    return dict(row)


def get_run(user_id: str, run_id: str) -> dict[str, Any]:
    """The run with what the browser needs to judge it. The hidden tests travel too: this is self-study, not an exam.
    The surprise waits for the must-haves, and the sample answer for the end."""
    row = _row(user_id, run_id)
    b = get_prep().machine[row["build_id"]]
    out = _summary(row)
    finished = out["finished"]
    surprise = finished or _all_pass(out["results"], "must")
    return {**out, "buildId": b.meta.id, "title": b.meta.title, "minutes": b.meta.minutes, "code": row["code"],
            "answers": json.loads(row["answers"]), "brief": b.files["brief.md"], "helpers": b.files["helpers.py"],
            "checks": b.meta.checks, "overlapNote": b.meta.overlap_note,
            "must": {"tests": b.files["must.py"], "features": b.features("must")},
            "hidden": {"tests": b.files["hidden.py"], "features": b.features("hidden")},
            "surprise": {"brief": b.files["surprise.md"], "tests": b.files["surprise.py"],
                         "features": b.features("surprise")} if surprise else None,
            "review": [{"id": q.id, "ask": q.ask, "look": q.look} for q in b.meta.review] if finished else None,
            "sample": {"code": b.files["sample.py"], "notes": b.files["notes.md"]} if finished else None}


def start(user_id: str, build: MachineBuild, now: datetime | None = None) -> dict[str, Any]:
    """A new empty file, or the build that is still open."""
    for r in runs(user_id, build.meta.id):
        if not r["finished"]:
            return get_run(user_id, r["id"])
    rid, stamp = uuid.uuid4().hex, utc_now_iso()
    with get_conn() as conn:
        conn.execute("INSERT INTO prep_machine_runs (id, user_id, build_id, code, answers, results, started_on, started_at,"
                     " updated_at) VALUES (?, ?, ?, '', '{}', '{}', ?, ?, ?)",
                     (rid, user_id, build.meta.id, prep.user_today(user_id, now).isoformat(), stamp, stamp))
    return get_run(user_id, rid)


def save(user_id: str, run_id: str, code: str | None, answers: dict[str, str] | None) -> None:
    """The code until the build is finished, and the review answers after it."""
    row = _row(user_id, run_id)
    if code is not None and row["finished_at"]:
        raise prep.DrillError(409, "This build is finished")
    asked = {q.id for q in get_prep().machine[row["build_id"]].meta.review}
    if answers and set(answers) - asked:
        raise prep.DrillError(400, "Unknown question")
    merged = {**json.loads(row["answers"]), **(answers or {})}
    with get_conn() as conn:
        conn.execute("UPDATE prep_machine_runs SET code = ?, answers = ?, updated_at = ? WHERE id = ?",
                     (row["code"] if code is None else code, json.dumps(merged), utc_now_iso(), run_id))


def record(user_id: str, run_id: str, passed: dict[str, int], code: str, seconds: int) -> dict[str, Any]:
    """The result of a test run, per stage. The browser judged it, so it is taken as reported."""
    row = _row(user_id, run_id)
    if row["finished_at"]:
        raise prep.DrillError(409, "This build is finished")
    build = get_prep().machine[row["build_id"]]
    if any(s not in STAGES or not 0 <= n <= build.count(s) for s, n in passed.items()):
        raise prep.DrillError(400, "Unknown result")
    results = json.loads(row["results"])
    results.update({s: {"passed": n, "total": build.count(s)} for s, n in passed.items()})
    if _all_pass(results, "must"):
        results.setdefault("mustSeconds", seconds)
    with get_conn() as conn:
        conn.execute("UPDATE prep_machine_runs SET results = ?, code = ?, updated_at = ? WHERE id = ?",
                     (json.dumps(results), code, utc_now_iso(), run_id))
    return get_run(user_id, run_id)


def finish(user_id: str, run_id: str, seconds: int, now: datetime | None = None) -> dict[str, Any]:
    row = _row(user_id, run_id)
    stamp = utc_now_iso()
    with get_conn() as conn:
        done = conn.execute("UPDATE prep_machine_runs SET seconds = ?, finished_at = ?, updated_at = ?"
                            " WHERE id = ? AND finished_at IS NULL", (seconds, stamp, stamp, run_id)).rowcount
    if not done:
        raise prep.DrillError(409, "This build is finished")
    out = get_run(user_id, run_id)
    task_id = get_prep().machine_tasks.get(row["build_id"])
    if task_id:
        prep.set_task(user_id, task_id, True, out["confidence"], "Machine coding", now)
    return out
