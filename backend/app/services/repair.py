"""Repair runs: a downloaded project, one clock, then the hidden tests and what the learner says they fixed."""

from __future__ import annotations

import json
import uuid
from datetime import datetime
from typing import Any

from backend.app.content.prep import get_prep
from backend.app.content.repair import RepairProject
from backend.app.db.database import get_conn, utc_now_iso
from backend.app.services import prep


def confidence(fixed: int, bugs: int, broke_other: bool, seconds: int, minutes: int) -> prep.Confidence:
    """Solid: every bug, nothing else broken, inside the clock. OK: at least half of the bugs."""
    if fixed == bugs and not broke_other and seconds <= minutes * 60:
        return "solid"
    return "ok" if fixed * 2 >= bugs else "shaky"


def runs(user_id: str, project_id: str) -> list[dict[str, Any]]:
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM prep_repair_runs WHERE user_id = ? AND project_id = ? ORDER BY started_at DESC",
                            (user_id, project_id)).fetchall()
    return [_summary(dict(r)) for r in rows]


def _summary(row: dict[str, Any]) -> dict[str, Any]:
    meta = get_prep().repair[row["project_id"]].meta
    result = json.loads(row["result"]) if row["result"] else None
    return {"id": row["id"], "startedOn": row["started_on"], "startedAt": row["started_at"], "seconds": row["seconds"],
            "stopped": row["seconds"] is not None, "finished": bool(row["finished_at"]), "result": result,
            "confidence": confidence(len(result["fixed"]), len(meta.bugs), result["brokeOther"], row["seconds"], meta.minutes)
            if result else None}


def overview(user_id: str, p: RepairProject) -> dict[str, Any]:
    content = get_prep()
    task_id = content.repair_tasks.get(p.meta.id)
    return {"id": p.meta.id, "title": p.meta.title, "summary": p.meta.summary, "minutes": p.meta.minutes,
            "bugCount": len(p.meta.bugs), "failingCount": len(p.meta.failing),
            "task": content.task_json(task_id) if task_id else None, "runs": runs(user_id, p.meta.id)}


def _row(user_id: str, run_id: str) -> dict[str, Any]:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM prep_repair_runs WHERE id = ? AND user_id = ?", (run_id, user_id)).fetchone()
    if not row or row["project_id"] not in get_prep().repair:
        raise prep.DrillError(404, "Unknown repair run")
    return dict(row)


def get_run(user_id: str, run_id: str) -> dict[str, Any]:
    """The run. The hidden tests, the bugs and the reference fix come once the clock has stopped."""
    row = _row(user_id, run_id)
    p = get_prep().repair[row["project_id"]]
    out = {**_summary(row), "projectId": p.meta.id, "title": p.meta.title, "minutes": p.meta.minutes,
           "tickets": p.tickets(), "hidden": None, "bugs": None, "diffs": None}
    if out["stopped"]:
        out |= {"hidden": p.hidden, "bugs": [b.model_dump() for b in p.meta.bugs], "diffs": p.diff()}
    return out


def start(user_id: str, p: RepairProject, now: datetime | None = None) -> dict[str, Any]:
    """A new run, or the one that is still open."""
    for r in runs(user_id, p.meta.id):
        if not r["finished"]:
            return get_run(user_id, r["id"])
    rid, stamp = uuid.uuid4().hex, utc_now_iso()
    with get_conn() as conn:
        conn.execute("INSERT INTO prep_repair_runs (id, user_id, project_id, started_on, started_at, updated_at)"
                     " VALUES (?, ?, ?, ?, ?, ?)",
                     (rid, user_id, p.meta.id, prep.user_today(user_id, now).isoformat(), stamp, stamp))
    return get_run(user_id, rid)


def stop(user_id: str, run_id: str, seconds: int) -> dict[str, Any]:
    """Stop the clock. A second call keeps the first time."""
    _row(user_id, run_id)
    with get_conn() as conn:
        conn.execute("UPDATE prep_repair_runs SET seconds = ?, updated_at = ? WHERE id = ? AND seconds IS NULL",
                     (seconds, utc_now_iso(), run_id))
    return get_run(user_id, run_id)


def finish(user_id: str, run_id: str, fixed: list[str], broke_other: bool, note: str, now: datetime | None = None) -> dict[str, Any]:
    """What the learner's own test run showed: the tests run on their computer, so it is taken as reported."""
    row = _row(user_id, run_id)
    if row["seconds"] is None:
        raise prep.DrillError(409, "Stop the clock first")
    p = get_prep().repair[row["project_id"]]
    if set(fixed) - {b.id for b in p.meta.bugs}:
        raise prep.DrillError(400, "Unknown bug")
    stamp = utc_now_iso()
    result = {"fixed": sorted(set(fixed)), "brokeOther": broke_other, "note": note.strip()}
    with get_conn() as conn:
        done = conn.execute("UPDATE prep_repair_runs SET result = ?, finished_at = ?, updated_at = ?"
                            " WHERE id = ? AND finished_at IS NULL", (json.dumps(result), stamp, stamp, run_id)).rowcount
    if not done:
        raise prep.DrillError(409, "This result is already saved")
    out = get_run(user_id, run_id)
    task_id = get_prep().repair_tasks.get(row["project_id"])
    if task_id:
        prep.set_task(user_id, task_id, True, out["confidence"], "Repaired a project", now)
    return out
