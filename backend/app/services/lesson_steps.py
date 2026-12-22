"""What a learner has done in a stepped lesson: a Build module, or an interactive interview lesson.

Both keep one row per step in build_steps. Interactive lessons use the module id "lesson:<guide id>".
"""

from __future__ import annotations

import json
from typing import Any

from fastapi import HTTPException
from pydantic import BaseModel, Field

from backend.app.db.database import get_conn, record_daily_activity, utc_now_iso

MAX_STEP_CHARS = 60_000


class StepIn(BaseModel):
    data: dict[str, Any] = Field(default_factory=dict)
    done: bool = False


def load_steps(user_id: str, module_id: str | None = None) -> dict[str, dict[str, dict[str, Any]]]:
    """module id -> step id -> that step's work."""
    sql, args = "SELECT * FROM build_steps WHERE user_id = ?", [user_id]
    if module_id:
        sql += " AND module_id = ?"
        args.append(module_id)
    with get_conn() as conn:
        rows = [dict(r) for r in conn.execute(sql, tuple(args)).fetchall()]
    out: dict[str, dict[str, dict[str, Any]]] = {}
    for r in rows:
        out.setdefault(r["module_id"], {})[r["step_id"]] = {
            "data": json.loads(r["data"]), "doneAt": r["done_at"], "updatedAt": r["updated_at"]}
    return out


def save_step(user_id: str, module_id: str, step_id: str, payload: StepIn, activity: str) -> dict[str, Any]:
    """Saves a step's work. A step that was done stays done while it is edited."""
    data = json.dumps(payload.data, ensure_ascii=False)
    if len(data) > MAX_STEP_CHARS:
        raise HTTPException(status_code=413, detail="This step is too long to save")
    now = utc_now_iso()
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO build_steps (user_id, module_id, step_id, data, done_at, updated_at) VALUES (?, ?, ?, ?, ?, ?)"
            " ON CONFLICT(user_id, module_id, step_id) DO UPDATE SET data = excluded.data,"
            " done_at = COALESCE(build_steps.done_at, excluded.done_at), updated_at = excluded.updated_at",
            (user_id, module_id, step_id, data, now if payload.done else None, now),
        )
    if payload.done:
        record_daily_activity(user_id, activity)
    return load_steps(user_id, module_id)[module_id][step_id]
