"""The Build course: modules in which the learner writes, breaks and improves one piece of a real system.

The server sends the content and keeps each learner's work per step (code, the decision note, answers about
their own system). Learner code runs in the browser, so "done" is reported by the client.
"""

from __future__ import annotations

import json
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from backend.app.content.build import Module, get_build
from backend.app.db.database import get_conn, record_daily_activity, utc_now_iso
from backend.app.services.auth import require_user

router = APIRouter(prefix="/api/build", tags=["build"], dependencies=[Depends(require_user)])

MAX_STEP_CHARS = 60_000


class StepIn(BaseModel):
    data: dict[str, Any] = Field(default_factory=dict)
    done: bool = False


def _steps(user_id: str, module_id: str | None = None) -> dict[str, dict[str, dict[str, Any]]]:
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


def _module(module_id: str) -> Module:
    m = get_build().modules.get(module_id)
    if not m:
        raise HTTPException(status_code=404, detail="No such module")
    return m


@router.get("")
def get_course(user: dict = Depends(require_user)) -> dict:
    build, mine = get_build(), _steps(user["id"])
    parts = []
    for p in build.course.parts:
        modules = []
        for ref in p.modules:
            m = build.modules.get(ref.id)
            item: dict[str, Any] = {**ref.model_dump(), "open": m is not None}
            if m:
                steps = mine.get(m.id, {})
                item |= {"minutes": m.minutes, "outcome": m.outcome, "steps": m.steps, "started": bool(steps),
                         "done": [s for s in m.steps if steps.get(s, {}).get("doneAt")]}
            modules.append(item)
        parts.append({"title": p.title, "modules": modules})
    return {"title": build.course.title, "summary": build.course.summary, "parts": parts}


@router.get("/modules/{module_id}")
def get_module(module_id: str, user: dict = Depends(require_user)) -> dict:
    m = _module(module_id)
    return {"module": m.json(), "progress": _steps(user["id"], module_id).get(module_id, {})}


@router.put("/modules/{module_id}/steps/{step_id}")
def put_step(module_id: str, step_id: str, payload: StepIn, user: dict = Depends(require_user)) -> dict:
    """Saves a step's work. A step that was done stays done while it is edited."""
    if step_id not in _module(module_id).steps:
        raise HTTPException(status_code=404, detail="No such step")
    data = json.dumps(payload.data, ensure_ascii=False)
    if len(data) > MAX_STEP_CHARS:
        raise HTTPException(status_code=413, detail="This step is too long to save")
    now = utc_now_iso()
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO build_steps (user_id, module_id, step_id, data, done_at, updated_at) VALUES (?, ?, ?, ?, ?, ?)"
            " ON CONFLICT(user_id, module_id, step_id) DO UPDATE SET data = excluded.data,"
            " done_at = COALESCE(build_steps.done_at, excluded.done_at), updated_at = excluded.updated_at",
            (user["id"], module_id, step_id, data, now if payload.done else None, now),
        )
    if payload.done:
        record_daily_activity(user["id"], "build")
    return {"step": _steps(user["id"], module_id)[module_id][step_id]}
