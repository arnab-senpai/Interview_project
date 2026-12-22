"""The Build course: modules in which the learner writes, breaks and improves one piece of a real system.

The server sends the content and keeps each learner's work per step (code, the decision note, answers about
their own system). Learner code runs in the browser, so "done" is reported by the client.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException

from backend.app.content.build import Module, get_build
from backend.app.services.auth import require_user
from backend.app.services.lesson_steps import StepIn, load_steps, save_step

router = APIRouter(prefix="/api/build", tags=["build"], dependencies=[Depends(require_user)])


def _module(module_id: str) -> Module:
    m = get_build().modules.get(module_id)
    if not m:
        raise HTTPException(status_code=404, detail="No such module")
    return m


@router.get("")
def get_course(user: dict = Depends(require_user)) -> dict:
    build, mine = get_build(), load_steps(user["id"])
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
    return {"module": m.json(), "progress": load_steps(user["id"], module_id).get(module_id, {})}


@router.put("/modules/{module_id}/steps/{step_id}")
def put_step(module_id: str, step_id: str, payload: StepIn, user: dict = Depends(require_user)) -> dict:
    """Saves a step's work. A step that was done stays done while it is edited."""
    if step_id not in _module(module_id).steps:
        raise HTTPException(status_code=404, detail="No such step")
    return {"step": save_step(user["id"], module_id, step_id, payload, "build")}
