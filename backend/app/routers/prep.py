"""The prep plan, fitted to the learner's timeline: set it up, see today and the week, log DSA attempts, tick off tasks."""

from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, Field

from backend.app.content.exercises import parse_exercises
from backend.app.content.interactive import Lesson, get_interactive, scene_ids
from backend.app.content.prep import Check, get_prep
from backend.app.db.database import record_daily_activity, user_today
from backend.app.services import checks, machine, pace, prep, repair, shelf, stories
from backend.app.services.auth import require_user
from backend.app.services.lesson_steps import StepIn, load_steps, save_step

JUDGE_HARNESS = Path(__file__).resolve().parents[1] / "content" / "judge_harness.py"

router = APIRouter(prefix="/api/prep", tags=["prep"], dependencies=[Depends(require_user)])

Level = Literal["sde1", "sde2", "senior", "sde2-senior", "staff"]  # the last two are old ids for sde2 and senior


TrackLevel = Literal["new", "rusty", "comfortable"]


class TrackLevels(BaseModel):
    dsa: TrackLevel | None = None
    lld: TrackLevel | None = None
    hld: TrackLevel | None = None

    def as_dict(self) -> dict[str, str]:
        return {k: v for k, v in self.model_dump().items() if v}


class PlanIn(BaseModel):
    """The plan's answers. Anything left out keeps its saved value. There is no interview date: the learner picks
    how long they want to prepare instead."""

    start_date: date | None = Field(default=None, alias="startDate")
    timeline_weeks: int | None = Field(default=None, alias="timelineWeeks", ge=3, le=26)
    weekday_minutes: int | None = Field(default=None, alias="weekdayMinutes", ge=15, le=480)
    weekend_minutes: int | None = Field(default=None, alias="weekendMinutes", ge=0, le=480)
    track_levels: TrackLevels | None = Field(default=None, alias="trackLevels")
    # Days a week the learner means to study: the weekly rhythm's goal.
    study_days: int | None = Field(default=None, alias="studyDays", ge=1, le=7)
    level: Level | None = None

    model_config = {"populate_by_name": True}


class PreviewIn(BaseModel):
    start_date: date | None = Field(default=None, alias="startDate")
    timeline_weeks: int = Field(alias="timelineWeeks", ge=3, le=26)
    weekday_minutes: int | None = Field(default=None, alias="weekdayMinutes", ge=15, le=480)
    weekend_minutes: int | None = Field(default=None, alias="weekendMinutes", ge=0, le=480)
    track_levels: TrackLevels | None = Field(default=None, alias="trackLevels")
    level: Level | None = None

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
    weeks = prep.weeks_json(plan, content)
    defaults = content.plan.defaults.model_dump(by_alias=True)
    out = {"plan": plan, "title": content.plan.title, "defaults": defaults, "weeks": weeks,
           "levels": [{"id": lv.id, "label": lv.label, "line": lv.line} for lv in content.plan.levels],
           "timelines": [{"weeks": w, "weekdayMinutes": prep.default_minutes(w)[0],
                          "weekendMinutes": prep.default_minutes(w)[1]} for w in (4, 8, 12, 16, 26)]}
    if plan:
        today = user_today(user["id"])
        out["currentWeek"] = prep.week_number(plan, today)
        progress = prep.week_progress(user["id"], plan, content)
        for w in weeks:
            w.update(progress[w["week"]])
        out["readiness"] = prep.readiness(user["id"], plan, today, content)
        out["pace"] = pace.pace(user["id"], plan)
        out["rhythm"] = pace.rhythm(user["id"])
    return out


@router.post("/plan/preview")
def post_plan_preview(payload: PreviewIn, user: dict = Depends(require_user)) -> dict:
    """What a timeline would hold, before saving it: counts per track, what it leaves out, and whether the time is
    enough. Changes nothing."""
    weeks = payload.timeline_weeks
    wd, we = prep.default_minutes(weeks)
    start = payload.start_date or prep.next_monday(user_today(user["id"]))
    levels = payload.track_levels.as_dict() if payload.track_levels else {}
    return prep.preview_plan(start, weeks, payload.weekday_minutes or wd, we if payload.weekend_minutes is None else payload.weekend_minutes, levels,
                             payload.level)


@router.put("/plan")
def put_plan(payload: PlanIn, user: dict = Depends(require_user)) -> dict:
    levels = payload.track_levels.as_dict() if payload.track_levels is not None else None
    plan = prep.save_plan(user["id"], payload.start_date, payload.timeline_weeks, payload.weekday_minutes,
                          payload.weekend_minutes, levels, payload.level)
    if payload.study_days:
        pace.set_study_days(user["id"], payload.study_days)
    return {**plan, "studyDays": pace.study_days_goal(user["id"])}


@router.post("/plan/pause")
def post_pause(user: dict = Depends(require_user)) -> dict:
    _plan_or_404(user["id"])
    return prep.pause_plan(user["id"])


@router.post("/plan/resume")
def post_resume(user: dict = Depends(require_user)) -> dict:
    _plan_or_404(user["id"])
    return prep.resume_plan(user["id"])


@router.post("/plan/replan")
def post_replan(user: dict = Depends(require_user)) -> dict:
    """Move the plan so the earliest week with unfinished work is this week."""
    plan = _plan_or_404(user["id"])
    if plan.get("pausedOn"):
        raise HTTPException(status_code=409, detail="Resume the plan before replanning")
    return prep.replan(user["id"])


@router.get("/today")
def get_today(short: bool = False, user: dict = Depends(require_user)) -> dict:
    """Today's work. ``short=true`` is the 20-minute version, which still counts as a study day. Also where the
    learner is against the suggested pace (with the check-in when it is due), a welcome back after a long gap, and
    the weekly rhythm."""
    plan = _plan_or_404(user["id"])
    out = prep.plan_today(user["id"], plan, short=short)
    out["rhythm"] = pace.rhythm(user["id"])
    if out["state"] == "active":
        out["pace"] = pace.pace(user["id"], plan)
        out["welcomeBack"] = pace.welcome_back(user["id"], plan)
        if out["welcomeBack"]:
            # One thing at a time: warm up first; the pace check-in waits for the next visit.
            out["pace"]["checkin"] = None
    return out


class CheckinIn(BaseModel):
    choice: Literal["push", "trim", "add_time", "dismiss"]


@router.post("/plan/checkin")
def post_checkin(payload: CheckinIn, user: dict = Depends(require_user)) -> dict:
    """Answer the pace check-in: push the finish, keep it and trim extras, add a little time a day, or dismiss
    (nothing changes, and the check-in stays away for two weeks). Every change can be undone."""
    plan = _plan_or_404(user["id"])
    if plan.get("pausedOn"):
        raise HTTPException(status_code=409, detail="Resume the plan first")
    if payload.choice == "dismiss":
        pace.dismiss_checkin(user["id"])
        return {"plan": plan, "change": None}
    try:
        return pace.apply_checkin(user["id"], payload.choice)
    except ValueError as e:
        raise HTTPException(status_code=409, detail=str(e)) from e


@router.post("/plan/undo")
def post_undo(user: dict = Depends(require_user)) -> dict:
    """Undo the latest change made from the check-in."""
    _plan_or_404(user["id"])
    try:
        return {"plan": pace.undo_change(user["id"])}
    except ValueError as e:
        raise HTTPException(status_code=409, detail=str(e)) from e


@router.get("/week")
def get_week(n: int | None = Query(default=None, ge=1, le=30), user: dict = Depends(require_user)) -> dict:
    plan = _plan_or_404(user["id"])
    last = prep.n_weeks(plan)
    if n is None:
        n = min(last, max(1, prep.week_number(plan, user_today(user["id"]))))
    if n > last:
        raise HTTPException(status_code=404, detail=f"The plan has {last} weeks")
    return prep.week_view(user["id"], plan, n)


@router.get("/tasks")
def get_tasks(track: Literal["dsa", "lld", "hld", "practice"] | None = None, user: dict = Depends(require_user)) -> dict:
    """Every task in the plan, in week order. Works before a plan exists (nothing is done yet)."""
    return {"tasks": prep.all_tasks(user["id"], track)}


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
    out = prep.log_attempt(user["id"], problem_id, payload.minutes, payload.result, payload.mistake, payload.note)
    record_daily_activity(user["id"], "plan")
    return out


@router.get("/guides")
def list_guides(user: dict = Depends(require_user)) -> dict:
    return {"guides": [g.json(with_body=False) for g in get_prep().guides.values()]}


@router.get("/guides/{guide_id}")
def get_guide(guide_id: str, user: dict = Depends(require_user)) -> dict:
    g = get_prep().guides.get(guide_id)
    if not g:
        raise HTTPException(status_code=404, detail="Unknown guide")
    scenes = get_prep().scenes
    out = {**g.json(), "scenes": {sid: scenes[sid].json() for sid in g.scene_ids if sid in scenes}}
    if guide_id in get_interactive():
        out["interactive"] = True
    if g.meta.read:
        out["readOn"] = shelf.read_on(user["id"], guide_id)
    return out


@router.get("/interactive/{guide_id}")
def get_interactive_lesson(guide_id: str, user: dict = Depends(require_user)) -> dict:
    """The guide's interactive lesson, the scenes it places, and the learner's work in it."""
    lesson = _interactive(guide_id)
    scenes, key = get_prep().scenes, f"lesson:{guide_id}"
    return {"lesson": lesson.json(), "scenes": {sid: scenes[sid].json() for sid in scene_ids(lesson)},
            "progress": load_steps(user["id"], key).get(key, {})}


@router.put("/interactive/{guide_id}/steps/{step_id}")
def put_interactive_step(guide_id: str, step_id: str, payload: StepIn, user: dict = Depends(require_user)) -> dict:
    if step_id not in {s.id for s in _interactive(guide_id).steps}:
        raise HTTPException(status_code=404, detail="No such step")
    return {"step": save_step(user["id"], f"lesson:{guide_id}", step_id, payload, "plan")}


def _interactive(guide_id: str) -> Lesson:
    lesson = get_interactive().get(guide_id)
    if not lesson:
        raise HTTPException(status_code=404, detail="This guide has no interactive lesson")
    return lesson


class ShelfReadIn(BaseModel):
    read: bool


@router.get("/shelf")
def get_shelf(for_ref: str | None = Query(default=None, alias="for", max_length=120),
              user: dict = Depends(require_user)) -> dict:
    """The Engineer's shelf, or only the entries for one chapter (topic id), chapter guide or timed design."""
    from backend.app.services.content_store import get_content

    path = get_content().paths.get("start-here")
    g2t = shelf.guide_topics([e for s in path.stages for e in s.chapters]) if path else {}
    return {"items": shelf.shelf_view(user["id"], get_prep(), for_ref, g2t)}


@router.put("/shelf/{guide_id}/read")
def put_shelf_read(guide_id: str, payload: ShelfReadIn, user: dict = Depends(require_user)) -> dict:
    g = get_prep().guides.get(guide_id)
    if not g or not g.meta.read:
        raise HTTPException(status_code=404, detail="Not on the shelf")
    out = shelf.set_read(user["id"], guide_id, payload.read)
    if payload.read:
        record_daily_activity(user["id"], "plan")
    return out


@router.get("/judge-harness", response_class=PlainTextResponse)
def judge_harness_source() -> str:
    """The Python that judges exercises; the browser runs it in Pyodide. Same file the backend tests use."""
    return JUDGE_HARNESS.read_text(encoding="utf-8")


def _exercise(guide_id: str, key: str):
    g = get_prep().guides.get(guide_id)
    if not g:
        raise HTTPException(status_code=404, detail="Unknown guide")
    ex = next((e for e in parse_exercises(g.body) if e.key == key and e.judged), None)
    if not ex:
        raise HTTPException(status_code=404, detail="Unknown exercise")
    return ex


class FindingIn(BaseModel):
    check: str = Field(max_length=40)
    severity: Literal["blocking", "advice", "praise"]
    message: str = Field(max_length=500)


class ExerciseAttemptIn(BaseModel):
    stage: Literal["base", "change"] = "base"
    code: str = Field(max_length=20000)
    passed: bool
    testsPassed: int = Field(ge=0, le=200)
    testsTotal: int = Field(ge=0, le=200)
    findings: list[FindingIn] = Field(default_factory=list, max_length=30)
    sawAnswer: bool = False


@router.get("/guides/{guide_id}/exercises")
def get_exercise_attempts(guide_id: str, user: dict = Depends(require_user)) -> dict:
    if guide_id not in get_prep().guides:
        raise HTTPException(status_code=404, detail="Unknown guide")
    return {"attempts": prep.exercise_attempts(user["id"], guide_id)}


@router.post("/guides/{guide_id}/exercises/{key}/attempts", status_code=201)
def post_exercise_attempt(guide_id: str, key: str, payload: ExerciseAttemptIn, user: dict = Depends(require_user)) -> dict:
    """Records a Submit. The browser judged it; this is self-study, so the result is taken as reported."""
    ex = _exercise(guide_id, key)
    if payload.stage == "change" and not ex.change:
        raise HTTPException(status_code=400, detail="This exercise has no change request")
    if payload.testsPassed > payload.testsTotal:
        raise HTTPException(status_code=400, detail="testsPassed cannot exceed testsTotal")
    out = prep.log_exercise_attempt(user["id"], guide_id, key, payload.stage, ex.language, payload.code, payload.passed,
                                    payload.testsPassed, payload.testsTotal,
                                    [f.model_dump() for f in payload.findings], payload.sawAnswer)
    record_daily_activity(user["id"], "plan")
    return {"key": key, "attempts": out}


@router.put("/tasks/{task_id}")
def put_task(task_id: str, payload: TaskIn, user: dict = Depends(require_user)) -> dict:
    if task_id not in get_prep().tasks:
        raise HTTPException(status_code=404, detail="Unknown task")
    out = prep.set_task(user["id"], task_id, payload.done, payload.confidence, payload.note)
    if payload.done:
        record_daily_activity(user["id"], "plan")
    return out


@router.get("/designs/{design_id}")
def get_design(design_id: str, user: dict = Depends(require_user)) -> dict:
    """The prompt, parts and rubric. The reference answer stays hidden until a write-up is submitted."""
    content = get_prep()
    d = content.designs.get(design_id)
    if not d:
        raise HTTPException(status_code=404, detail="Unknown design")
    task_id = content.design_tasks.get(design_id)
    return {**d.json(with_reference=False), "task": content.task_json(task_id) if task_id else None,
            "writeups": prep.writeups(user["id"], design_id),
            # The cold answer from day 1, to compare with.
            "baselines": [{**r, "checkId": c.id} for c in content.checks.values()
                          if any(i.design_id == design_id for i in c.items)
                          for r in checks.runs(user["id"], c.id) if r["finished"]]}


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
    record_daily_activity(user["id"], "plan")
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


# ---------- mistake journal, drills and mocks ----------

def _raise(e: prep.DrillError) -> None:
    raise HTTPException(status_code=e.status, detail=e.detail)


@router.get("/mistakes")
def get_mistakes(user: dict = Depends(require_user)) -> dict:
    return prep.mistake_journal(user["id"])


class DrillStartIn(BaseModel):
    up_to_week: int | None = Field(default=None, alias="upToWeek", ge=1, le=12)
    task_id: str | None = Field(default=None, alias="taskId")

    model_config = {"populate_by_name": True}


class DrillAnswerIn(BaseModel):
    item_id: str = Field(alias="itemId")
    chosen: str = Field(max_length=60)
    ms: int = Field(ge=0, le=30 * 60 * 1000)

    model_config = {"populate_by_name": True}


@router.get("/drills/stats")
def get_drill_stats(user: dict = Depends(require_user)) -> dict:
    return {"patterns": prep.drill_stats(user["id"]), "misses": prep.drill_misses(user["id"], limit=10)}


@router.post("/drills/sessions", status_code=201)
def post_drill(payload: DrillStartIn, user: dict = Depends(require_user)) -> dict:
    content = get_prep()
    up_to = payload.up_to_week
    if payload.task_id:
        found = content.tasks.get(payload.task_id)
        if not found or not found[1].drill_up_to_week:
            raise HTTPException(status_code=404, detail="Unknown drill task")
        up_to = found[1].drill_up_to_week
    plan = prep.get_plan(user["id"])
    if plan and payload.up_to_week is None:
        # Patterns the learner's own plan has reached: by the drill task's day (or today, if later), else today.
        today = user_today(user["id"])
        on = prep.item_date(plan, payload.task_id) if payload.task_id else None
        by = max(on or today, today)
        patterns = prep.patterns_met(plan, by, at_least=prep.MIN_DRILL_PATTERNS)
        week = max(1, min(prep.n_weeks(plan), prep.week_number(plan, by)))
        return prep.start_drill(user["id"], week, payload.task_id, patterns=patterns)
    if up_to is None:
        up_to = 3  # no plan: the first three weeks' patterns
    return prep.start_drill(user["id"], up_to, payload.task_id)


@router.post("/drills/sessions/{session_id}/answers")
def post_drill_answer(session_id: str, payload: DrillAnswerIn, user: dict = Depends(require_user)) -> dict:
    try:
        out = prep.answer_drill(user["id"], session_id, payload.item_id, payload.chosen, payload.ms)
    except prep.DrillError as e:
        _raise(e)
        raise
    record_daily_activity(user["id"], "plan")
    return out


class RoundScoreIn(BaseModel):
    scores: dict[str, int]
    note: str | None = Field(default=None, max_length=prep.MOCK_NOTE_MAX)


class PeerScoreIn(RoundScoreIn):
    reviewer: str = Field(min_length=1, max_length=80)


@router.get("/mocks")
def list_mocks(user: dict = Depends(require_user)) -> dict:
    """Every mock in plan order, with this learner's runs, for the Practice tab."""
    content = get_prep()
    return {"mocks": [{"id": m.id, "title": m.title, "summary": m.summary, "week": m.week,
                       "minutes": sum(r.minutes for r in m.rounds), "runs": prep.mock_runs(user["id"], m.id)}
                      for m in sorted(content.mocks.values(), key=lambda m: m.week)]}


@router.get("/mocks/{mock_id}")
def get_mock(mock_id: str, user: dict = Depends(require_user)) -> dict:
    content = get_prep()
    m = content.mocks.get(mock_id)
    if not m:
        raise HTTPException(status_code=404, detail="Unknown mock")
    task_id = content.mock_tasks.get(mock_id)
    return {"id": m.id, "title": m.title, "summary": m.summary, "week": m.week,
            "rounds": [{"id": r.id, "kind": r.kind, "minutes": r.minutes} for r in m.rounds],
            "task": content.task_json(task_id) if task_id else None, "runs": prep.mock_runs(user["id"], mock_id)}


@router.post("/mocks/{mock_id}/runs", status_code=201)
def post_mock_run(mock_id: str, user: dict = Depends(require_user)) -> dict:
    if mock_id not in get_prep().mocks:
        raise HTTPException(status_code=404, detail="Unknown mock")
    return prep.start_mock(user["id"], mock_id)


@router.get("/mock-runs/{run_id}")
def get_mock_run(run_id: str, user: dict = Depends(require_user)) -> dict:
    run = prep.get_mock_run(user["id"], run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Unknown mock")
    return run


@router.put("/mock-runs/{run_id}/rounds/{round_id}")
def put_mock_round(run_id: str, round_id: str, payload: RoundScoreIn, user: dict = Depends(require_user)) -> dict:
    try:
        out = prep.score_mock_round(user["id"], run_id, round_id, payload.scores, payload.note)
    except prep.DrillError as e:
        _raise(e)
        raise
    record_daily_activity(user["id"], "plan")
    return out


class AnswerIn(BaseModel):
    text: str | None = None
    parts: dict[str, str] | None = None
    seconds: int = Field(default=0, ge=0, le=86400)


@router.put("/mock-runs/{run_id}/rounds/{round_id}/answer")
def put_mock_answer(run_id: str, round_id: str, payload: AnswerIn, user: dict = Depends(require_user)) -> dict:
    try:
        prep.save_mock_answer(user["id"], run_id, round_id, payload.model_dump())
    except prep.DrillError as e:
        _raise(e)
    return {"saved": True}


class CheckAnswersIn(BaseModel):
    answers: dict[str, AnswerIn]


class CheckFinishIn(BaseModel):
    results: dict[str, str]
    seconds: int = Field(ge=0, le=86400)


def _check(check_id: str) -> Check:
    c = get_prep().checks.get(check_id)
    if not c:
        raise HTTPException(status_code=404, detail="Unknown check")
    return c


@router.get("/checks")
def list_checks(user: dict = Depends(require_user)) -> dict:
    """Every baseline and checkpoint, with this learner's runs, for the Practice tab."""
    return {"checks": [checks.overview(user["id"], c) for c in get_prep().checks.values()]}


@router.get("/checks/{check_id}")
def get_check(check_id: str, user: dict = Depends(require_user)) -> dict:
    return checks.overview(user["id"], _check(check_id))


@router.post("/checks/{check_id}/runs", status_code=201)
def post_check_run(check_id: str, user: dict = Depends(require_user)) -> dict:
    return checks.start(user["id"], _check(check_id))


@router.get("/check-runs/{run_id}")
def get_check_run(run_id: str, user: dict = Depends(require_user)) -> dict:
    try:
        return checks.get_run(user["id"], run_id)
    except prep.DrillError as e:
        _raise(e)
        raise


@router.put("/check-runs/{run_id}/answers")
def put_check_answers(run_id: str, payload: CheckAnswersIn, user: dict = Depends(require_user)) -> dict:
    try:
        checks.save_answers(user["id"], run_id, {k: a.model_dump() for k, a in payload.answers.items()})
    except prep.DrillError as e:
        _raise(e)
    return {"saved": True}


class CheckNoteIn(BaseModel):
    note: str = Field(max_length=1000)


@router.put("/check-runs/{run_id}/note")
def put_check_note(run_id: str, payload: CheckNoteIn, user: dict = Depends(require_user)) -> dict:
    """What to do differently next time. The next assessment shows it before its clock starts."""
    try:
        checks.save_note(user["id"], run_id, payload.note)
    except prep.DrillError as e:
        _raise(e)
    return {"saved": True}


@router.post("/check-runs/{run_id}/finish")
def finish_check(run_id: str, payload: CheckFinishIn, user: dict = Depends(require_user)) -> dict:
    try:
        out = checks.finish(user["id"], run_id, payload.results, payload.seconds)
    except prep.DrillError as e:
        _raise(e)
        raise
    record_daily_activity(user["id"], "plan")
    return out


def _machine(build_id: str):
    b = get_prep().machine.get(build_id)
    if not b:
        raise HTTPException(status_code=404, detail="Unknown build")
    return b


class MachineSaveIn(BaseModel):
    code: str | None = Field(default=None, max_length=40000)
    answers: dict[str, Annotated[str, Field(max_length=4000)]] | None = None


class MachineResultIn(BaseModel):
    passed: dict[str, int]
    code: str = Field(max_length=40000)
    seconds: int = Field(ge=0, le=86400)


class MachineFinishIn(BaseModel):
    seconds: int = Field(ge=0, le=86400)


@router.get("/machine")
def list_machine(user: dict = Depends(require_user)) -> dict:
    """The 90-minute builds, with this learner's runs."""
    return {"builds": [machine.overview(user["id"], b) for b in get_prep().machine.values()]}


@router.get("/machine/{build_id}")
def get_machine(build_id: str, user: dict = Depends(require_user)) -> dict:
    return machine.overview(user["id"], _machine(build_id))


@router.post("/machine/{build_id}/runs", status_code=201)
def post_machine_run(build_id: str, user: dict = Depends(require_user)) -> dict:
    return machine.start(user["id"], _machine(build_id))


@router.get("/machine-runs/{run_id}")
def get_machine_run(run_id: str, user: dict = Depends(require_user)) -> dict:
    try:
        return machine.get_run(user["id"], run_id)
    except prep.DrillError as e:
        _raise(e)
        raise


@router.put("/machine-runs/{run_id}")
def put_machine_run(run_id: str, payload: MachineSaveIn, user: dict = Depends(require_user)) -> dict:
    try:
        machine.save(user["id"], run_id, payload.code, payload.answers)
    except prep.DrillError as e:
        _raise(e)
    return {"saved": True}


@router.post("/machine-runs/{run_id}/results")
def post_machine_result(run_id: str, payload: MachineResultIn, user: dict = Depends(require_user)) -> dict:
    try:
        return machine.record(user["id"], run_id, payload.passed, payload.code, payload.seconds)
    except prep.DrillError as e:
        _raise(e)
        raise


@router.post("/machine-runs/{run_id}/finish")
def finish_machine_run(run_id: str, payload: MachineFinishIn, user: dict = Depends(require_user)) -> dict:
    try:
        out = machine.finish(user["id"], run_id, payload.seconds)
    except prep.DrillError as e:
        _raise(e)
        raise
    record_daily_activity(user["id"], "plan")
    return out


def _project(project_id: str):
    p = get_prep().repair.get(project_id)
    if not p:
        raise HTTPException(status_code=404, detail="Unknown project")
    return p


class RepairStopIn(BaseModel):
    seconds: int = Field(ge=0, le=86400)


class RepairFinishIn(BaseModel):
    fixed: list[str] = Field(max_length=20)
    broke_other: bool = Field(alias="brokeOther")
    note: str = Field(default="", max_length=1000)


@router.get("/repair")
def list_repair(user: dict = Depends(require_user)) -> dict:
    """The broken projects, with this learner's runs."""
    return {"projects": [repair.overview(user["id"], p) for p in get_prep().repair.values()]}


@router.get("/repair/{project_id}")
def get_repair(project_id: str, user: dict = Depends(require_user)) -> dict:
    return repair.overview(user["id"], _project(project_id))


@router.get("/repair/{project_id}/download")
def download_repair(project_id: str, user: dict = Depends(require_user)) -> Response:
    return Response(_project(project_id).zip(), media_type="application/zip",
                    headers={"Content-Disposition": f'attachment; filename="{project_id}.zip"'})


@router.post("/repair/{project_id}/runs", status_code=201)
def post_repair_run(project_id: str, user: dict = Depends(require_user)) -> dict:
    return repair.start(user["id"], _project(project_id))


@router.get("/repair-runs/{run_id}")
def get_repair_run(run_id: str, user: dict = Depends(require_user)) -> dict:
    try:
        return repair.get_run(user["id"], run_id)
    except prep.DrillError as e:
        _raise(e)
        raise


@router.post("/repair-runs/{run_id}/stop")
def stop_repair_run(run_id: str, payload: RepairStopIn, user: dict = Depends(require_user)) -> dict:
    try:
        return repair.stop(user["id"], run_id, payload.seconds)
    except prep.DrillError as e:
        _raise(e)
        raise


@router.post("/repair-runs/{run_id}/finish")
def finish_repair_run(run_id: str, payload: RepairFinishIn, user: dict = Depends(require_user)) -> dict:
    try:
        out = repair.finish(user["id"], run_id, payload.fixed, payload.broke_other, payload.note)
    except prep.DrillError as e:
        _raise(e)
        raise
    record_daily_activity(user["id"], "plan")
    return out


class StoryIn(BaseModel):
    answers: dict[str, str]


@router.get("/stories")
def get_stories(user: dict = Depends(require_user)) -> dict:
    """The story bank for behavioural rounds, with what this learner has written."""
    return stories.overview(user["id"])


@router.put("/stories/{story_id}")
def put_story(story_id: str, payload: StoryIn, user: dict = Depends(require_user)) -> dict:
    if sum(len(v) for v in payload.answers.values()) > stories.MAX_CHARS:
        raise HTTPException(status_code=413, detail="This story is too long")
    if not stories.save(user["id"], story_id, payload.answers):
        raise HTTPException(status_code=404, detail="Unknown story")
    return {"saved": True}


# A colleague who runs a mock scores it from a share link, without an account. The token is the
# only key: it shows the rounds, the rubric and the learner's display name, and accepts scores.

public_router = APIRouter(prefix="/api/mock-review", tags=["prep"])


@public_router.get("/{token}")
def get_mock_review(token: str) -> dict:
    out = prep.mock_for_reviewer(token)
    if not out:
        raise HTTPException(status_code=404, detail="This review link does not exist")
    return out


@public_router.put("/{token}/rounds/{round_id}")
def put_mock_review(token: str, round_id: str, payload: PeerScoreIn) -> dict:
    try:
        return prep.score_mock_as_reviewer(token, payload.reviewer.strip(), round_id, payload.scores, payload.note)
    except prep.DrillError as e:
        _raise(e)
        raise
