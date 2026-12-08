"""The 12-week prep plan: set it up, see today and the week, log DSA attempts, tick off tasks."""

from __future__ import annotations

from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from backend.app.content.prep import get_prep
from backend.app.db.database import user_today
from backend.app.services import prep
from backend.app.services.auth import require_user

router = APIRouter(prefix="/api/prep", tags=["prep"], dependencies=[Depends(require_user)])

Level = Literal["sde1", "sde2-senior", "staff"]


class PlanIn(BaseModel):
    start_date: date | None = Field(default=None, alias="startDate")
    hours_per_week: float | None = Field(default=None, alias="hoursPerWeek", ge=3, le=60)
    level: Level | None = None
    language: Literal["python", "java"] | None = None

    model_config = {"populate_by_name": True}


class AttemptIn(BaseModel):
    minutes: int = Field(ge=1, le=300)
    result: prep.Result
    mistake: str | None = Field(default=None, max_length=40)
    note: str | None = Field(default=None, max_length=1000)


class TaskIn(BaseModel):
    done: bool
    confidence: prep.Confidence | None = None
    note: str | None = Field(default=None, max_length=1000)


class WriteupIn(BaseModel):
    answers: dict[str, str]
    seconds: int = Field(ge=0, le=6 * 3600)


class GradeIn(BaseModel):
    ticks: list[str] = Field(max_length=12)


def _plan_or_404(user_id: str) -> dict:
    plan = prep.get_plan(user_id)
    if not plan:
        raise HTTPException(status_code=404, detail="No prep plan yet. Create one with PUT /api/prep/plan")
    return plan


@router.get("/plan")
def get_plan(user: dict = Depends(require_user)) -> dict:
    content = get_prep()
    plan = prep.get_plan(user["id"])
    weeks = [{"week": w.week, "phase": w.phase, "focus": w.focus, "dsaTarget": w.dsa_target, "mixed": w.mixed,
              "tasks": len(w.tasks)} for w in content.plan.weeks]
    out = {"plan": plan, "title": content.plan.title, "defaults": content.plan.defaults.model_dump(by_alias=True),
           "weeks": weeks}
    if plan:
        today = user_today(user["id"])
        n = prep.week_number(plan, today)
        out["currentWeek"] = n
        for w in weeks:
            a, b = prep.week_dates(plan, w["week"])
            w["startDate"], w["endDate"] = a.isoformat(), b.isoformat()
        out["readiness"] = prep.readiness(user["id"], plan, today, content)
    return out


@router.put("/plan")
def put_plan(payload: PlanIn, user: dict = Depends(require_user)) -> dict:
    return prep.save_plan(user["id"], payload.start_date, payload.hours_per_week, payload.level, payload.language)


@router.get("/today")
def get_today(user: dict = Depends(require_user)) -> dict:
    return prep.plan_today(user["id"], _plan_or_404(user["id"]))


@router.get("/week")
def get_week(n: int | None = Query(default=None, ge=1, le=prep.PLAN_WEEKS), user: dict = Depends(require_user)) -> dict:
    plan = _plan_or_404(user["id"])
    if n is None:
        n = min(prep.PLAN_WEEKS, max(1, prep.week_number(plan, user_today(user["id"]))))
    return prep.week_view(user["id"], plan, n)


@router.get("/dsa")
def get_dsa(user: dict = Depends(require_user)) -> dict:
    return {**prep.dsa_view(user["id"]), "mistakes": prep.mistakes(user["id"])}


@router.get("/problems/{problem_id}/attempts")
def get_attempts(problem_id: str, user: dict = Depends(require_user)) -> dict:
    content = get_prep()
    if problem_id not in content.problems:
        raise HTTPException(status_code=404, detail="Unknown problem")
    return {"problem": content.problem_json(problem_id), "attempts": prep.problem_attempts(user["id"], problem_id)}


@router.post("/problems/{problem_id}/attempts", status_code=201)
def post_attempt(problem_id: str, payload: AttemptIn, user: dict = Depends(require_user)) -> dict:
    content = get_prep()
    if problem_id not in content.problems:
        raise HTTPException(status_code=404, detail="Unknown problem")
    if payload.mistake and payload.mistake not in {m.id for m in content.plan.mistake_tags}:
        raise HTTPException(status_code=400, detail="Unknown mistake tag")
    return prep.log_attempt(user["id"], problem_id, payload.minutes, payload.result, payload.mistake, payload.note)


@router.get("/guides")
def list_guides(user: dict = Depends(require_user)) -> dict:
    return {"guides": [g.json(with_body=False) for g in get_prep().guides.values()]}


@router.get("/guides/{guide_id}")
def get_guide(guide_id: str, user: dict = Depends(require_user)) -> dict:
    g = get_prep().guides.get(guide_id)
    if not g:
        raise HTTPException(status_code=404, detail="Unknown guide")
    return g.json()


@router.put("/tasks/{task_id}")
def put_task(task_id: str, payload: TaskIn, user: dict = Depends(require_user)) -> dict:
    if task_id not in get_prep().tasks:
        raise HTTPException(status_code=404, detail="Unknown task")
    return prep.set_task(user["id"], task_id, payload.done, payload.confidence, payload.note)


@router.get("/designs/{design_id}")
def get_design(design_id: str, user: dict = Depends(require_user)) -> dict:
    """The prompt, parts and rubric. The reference answer stays hidden until a write-up is submitted."""
    content = get_prep()
    d = content.designs.get(design_id)
    if not d:
        raise HTTPException(status_code=404, detail="Unknown design")
    task_id = content.design_tasks.get(design_id)
    return {**d.json(with_reference=False), "task": content.task_json(task_id) if task_id else None,
            "writeups": prep.writeups(user["id"], design_id)}


@router.post("/designs/{design_id}/writeups", status_code=201)
def post_writeup(design_id: str, payload: WriteupIn, user: dict = Depends(require_user)) -> dict:
    d = get_prep().designs.get(design_id)
    if not d:
        raise HTTPException(status_code=404, detail="Unknown design")
    parts = {p.id for p in d.parts}
    if set(payload.answers) - parts:
        raise HTTPException(status_code=400, detail="Answers must use the design's part ids")
    if sum(len(v) for v in payload.answers.values()) > prep.WRITEUP_MAX_CHARS:
        raise HTTPException(status_code=413, detail="Write-up is too long")
    answers = {p: payload.answers.get(p, "") for p in parts}
    w = prep.submit_writeup(user["id"], design_id, answers, payload.seconds)
    return {**w, "design": d.json(with_reference=True)}


@router.get("/writeups/{writeup_id}")
def get_writeup(writeup_id: str, user: dict = Depends(require_user)) -> dict:
    w = prep.get_writeup(user["id"], writeup_id)
    if not w:
        raise HTTPException(status_code=404, detail="Unknown write-up")
    d = get_prep().designs.get(w["designId"])
    return {**w, "design": d.json(with_reference=True) if d else None}


@router.put("/writeups/{writeup_id}/grade")
def grade_writeup(writeup_id: str, payload: GradeIn, user: dict = Depends(require_user)) -> dict:
    content = get_prep()
    w = prep.get_writeup(user["id"], writeup_id)
    if not w:
        raise HTTPException(status_code=404, detail="Unknown write-up")
    d = content.designs.get(w["designId"])
    rubric = {r.id for r in d.rubric} if d else set()
    ticks = list(dict.fromkeys(payload.ticks))
    if set(ticks) - rubric:
        raise HTTPException(status_code=400, detail="Unknown rubric item")
    return prep.grade_writeup(user["id"], writeup_id, ticks, content.design_tasks.get(w["designId"]))  # type: ignore[return-value]
