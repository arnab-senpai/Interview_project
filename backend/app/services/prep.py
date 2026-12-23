"""The 12-week prep loop: plan dates, today's work across tracks, the solve log, re-solves and readiness.

Everything reads three things: the plan content (content/prep/*.yaml), the learner's plan row
(start date, hours a week) and what they logged (prep_attempts, prep_tasks).

Re-solve rule (prep_resolves):
- failed, or needed the solution: back tomorrow, clean streak reset
- solved with a hint: back in 3 days, clean streak reset
- solved clean on the first attempt: back once in 14 days
- a clean re-solve: back in 7 days; the second clean in a row retires the problem
- a problem that ever needed a hint or the solution must also pass one late check: after its second clean
  re-solve it comes back once more in 21 days, and only a clean solve then retires it (a slip resets as above)
"""

from __future__ import annotations

import json
import random
import re
import secrets
import math
import uuid
from datetime import date, datetime, timedelta
from typing import Any, Literal

from backend.app.content.prep import PART_IDS, WRITEUP_PARTS, PrepContent, get_prep
from backend.app.db.database import get_conn, user_today, utc_now_iso
from backend.app.services import schedule
from backend.app.services.content_store import get_content

Result = Literal["clean", "hint", "solution", "failed"]
Confidence = Literal["shaky", "ok", "solid"]

PLAN_WEEKS = 12  # the hand-made syllabus runs 12 weeks; a learner's timeline can be 3 to 26 (services/schedule.py)
NEW_PROBLEM_MINUTES = 25
RESOLVE_MINUTES = 15
RESULT_SCORE = {"clean": 1.0, "hint": 0.6, "solution": 0.2, "failed": 0.0}
CONFIDENCE_SCORE = {"solid": 1.0, "ok": 0.7, "shaky": 0.4}
PRACTICE_KINDS = {"problem", "design", "mock", "check", "drill"}
QUALITY_WINDOW = 20


# ---------- the plan row ----------

def next_monday(day: date) -> date:
    return day + timedelta(days=(7 - day.weekday()) % 7)


def _monday(day: date) -> date:
    return day - timedelta(days=day.weekday())


def _paused_weeks(paused_on: str | None, today: date) -> int:
    """Whole weeks a break has lasted so far: the plan slides by this many weeks, so its week stays put."""
    if not paused_on:
        return 0
    return max(0, (_monday(today) - _monday(date.fromisoformat(paused_on))).days // 7)


def default_minutes(weeks: int) -> tuple[int, int]:
    """Weekday and weekend time setup suggests for a timeline: up to 3 months, 2 hours a weekday and 2.5 on a
    weekend day (15 h a week), which carries the whole syllabus in 12 weeks; longer timelines spread it thinner."""
    for most, wd, we in ((13, 120, 150), (18, 90, 120)):
        if weeks <= most:
            return wd, we
    return 60, 90


def _row_plan(row: dict[str, Any], start: date) -> dict[str, Any]:
    weeks = int(row.get("timeline_weeks") or PLAN_WEEKS)
    wd_default, we_default = default_minutes(weeks)
    wd = int(row.get("weekday_minutes") or wd_default)
    we = int(row["weekend_minutes"]) if row.get("weekend_minutes") is not None else we_default  # 0 = no weekends
    levels = json.loads(row["track_levels"]) if row.get("track_levels") else {}
    return {"planId": row["plan_id"], "startDate": start.isoformat(), "timelineWeeks": weeks,
            "weekdayMinutes": wd, "weekendMinutes": we, "hoursPerWeek": round((5 * wd + 2 * we) / 60, 1),
            "trackLevels": levels, "level": schedule.target_level(get_prep(), row["level"]).id,
            "pausedOn": row.get("paused_on"), "studyDays": int(row.get("study_days") or 4)}


def fit_json(plan: dict[str, Any], content: PrepContent | None = None) -> dict[str, Any]:
    """What the plan's timeline holds: weeks, end date, counts, what it leaves out and whether the time is enough."""
    content = content or get_prep()
    sched = schedule.for_plan(plan)
    return {"endDate": sched.end.isoformat(), "weeks": sched.n_weeks, "totalDays": 7 * sched.n_weeks,
            "shortFirstWeek": sched.weeks[0].short, "fits": sched.fits,
            "weekdayMinutesNeeded": sched.weekday_minutes_needed,
            "includes": schedule.summary(content, sched.kept),
            "leftOut": schedule.summary(content, sched.left_out),
            "skipped": schedule.summary(content, sched.skipped)}


def get_plan(user_id: str, now: datetime | None = None) -> dict[str, Any] | None:
    """The learner's plan. While paused, dates are shown as if the plan resumed today, so the week does not move."""
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM prep_plans WHERE user_id = ?", (user_id,)).fetchone()
    if not row:
        return None
    row = dict(row)
    shift = _paused_weeks(row.get("paused_on"), user_today(user_id, now))
    start = date.fromisoformat(row["start_date"]) + timedelta(weeks=shift)
    plan = _row_plan(row, start)
    return {**plan, **fit_json(plan)}


def preview_plan(start: date, weeks: int, weekday: int, weekend: int, levels: dict[str, str],
                 level: str | None = None) -> dict[str, Any]:
    """What a plan would hold, before it is saved: the setup screen's preview."""
    content = get_prep()
    plan = {"startDate": start.isoformat(), "timelineWeeks": weeks, "weekdayMinutes": weekday,
            "weekendMinutes": weekend, "trackLevels": levels, "level": schedule.target_level(content, level).id,
            "hoursPerWeek": round((5 * weekday + 2 * weekend) / 60, 1)}
    sched = schedule.for_plan(plan)
    return {**plan, **fit_json(plan, content),
            "leftOutItems": schedule.left_out_json(content, sched.left_out, sched.kept)}


def pause_plan(user_id: str, now: datetime | None = None) -> dict[str, Any]:
    """Take a break: nothing is planned and nothing falls behind until resume. Pausing twice keeps the first day."""
    today = user_today(user_id, now)
    with get_conn() as conn:
        conn.execute("UPDATE prep_plans SET paused_on = COALESCE(paused_on, ?), updated_at = ? WHERE user_id = ?",
                     (today.isoformat(), utc_now_iso(), user_id))
    plan = get_plan(user_id, now)
    assert plan is not None
    return plan


def resume_plan(user_id: str, now: datetime | None = None) -> dict[str, Any]:
    """End the break: the plan's dates move later by the whole weeks it lasted, and pick up where you left off."""
    plan = get_plan(user_id, now)
    assert plan is not None
    with get_conn() as conn:
        conn.execute("UPDATE prep_plans SET start_date = ?, paused_on = NULL, updated_at = ? WHERE user_id = ?",
                     (plan["startDate"], utc_now_iso(), user_id))
    out = get_plan(user_id, now)
    assert out is not None
    return out


def _unfinished(user_id: str, sched: schedule.Schedule) -> list[tuple[int, schedule.Item]]:
    """Plan items not done yet, each with its week: tasks not ticked and problems never tried."""
    done = set(_tasks_done(user_id)) | {a["problem_id"] for a in _attempts(user_id)}
    return [(w.week, i) for w in sched.weeks for i in w.items if i.id not in done]


def _calendar_week(sched: schedule.Schedule, day: date) -> int:
    """The week ``day`` falls in, counted from the plan's first week and still counting after the plan ends
    (week_number stops one past the last week)."""
    return (day - sched.weeks[0].start).days // 7 + 1


def _after_the_end(user_id: str, sched: schedule.Schedule, today: date) -> dict[str, Any]:
    """What the plan's end leaves open, and the finish date if the learner takes more time (see replan)."""
    content = get_prep()
    left = _unfinished(user_id, sched)
    if not left:
        return {"items": 0, "problems": 0, "tasks": 0, "titles": [], "newEndDate": None}
    tasks = [i for _, i in left if i.kind == "task"]
    # Practice first: an undone mock or design says more than an undone reading.
    order = {"mock": 0, "design": 1, "problem": 2, "check": 3}
    tasks.sort(key=lambda i: order.get(content.tasks[i.id][1].kind, 4))
    moved = _calendar_week(sched, today) - min(n for n, _ in left)
    return {"items": len(left), "problems": len(left) - len(tasks), "tasks": len(tasks),
            "titles": [content.tasks[i.id][1].title for i in tasks[:3]],
            "newEndDate": (sched.end + timedelta(weeks=moved)).isoformat()}


def replan(user_id: str, now: datetime | None = None) -> dict[str, Any]:
    """Catch up by moving the plan: the earliest week with unfinished work becomes this week, and the finish moves
    later by the same number of weeks. It also reopens a plan whose last week has passed. Finished work is kept.
    Returns the plan and how many weeks it moved."""
    plan = get_plan(user_id, now)
    assert plan is not None
    sched = schedule.for_plan(plan)
    today = user_today(user_id, now)
    current = week_number(plan, today)
    if current < 1:
        return {"plan": plan, "movedWeeks": 0, "week": current}
    current = _calendar_week(sched, today)
    open_weeks = [n for n, _ in _unfinished(user_id, sched) if n < current]
    first = min(open_weeks, default=current)
    moved = current - first
    if moved:
        start = date.fromisoformat(plan["startDate"]) + timedelta(weeks=moved)
        with get_conn() as conn:
            conn.execute("UPDATE prep_plans SET start_date = ?, updated_at = ? WHERE user_id = ?",
                         (start.isoformat(), utc_now_iso(), user_id))
        plan = get_plan(user_id, now)
        assert plan is not None
    return {"plan": plan, "movedWeeks": moved, "week": first}


_KEEP: Any = object()


def save_plan(user_id: str, start: date | None = None, weeks: int | None = None, weekday: int | None = None,
              weekend: int | None = None, levels: dict[str, str] | None = None, level: str | None = None,
              now: datetime | None = None) -> dict[str, Any]:
    """Create or change the plan. Anything left out keeps its saved value (or the default for a new plan).

    The start can be any day: a start after Monday adds a short first week. Changing the timeline or the time
    keeps everything already done; the rest of the plan is fitted again."""
    content = get_prep()
    current = get_plan(user_id)
    if start is None:
        start = date.fromisoformat(current["startDate"]) if current else next_monday(user_today(user_id, now))
    weeks = weeks or (current["timelineWeeks"] if current else PLAN_WEEKS)
    weeks = max(schedule.MIN_WEEKS, min(schedule.MAX_WEEKS, int(weeks)))
    wd_default, we_default = default_minutes(weeks)
    weekday = weekday or (current["weekdayMinutes"] if current else wd_default)
    if weekend is None:
        weekend = current["weekendMinutes"] if current else we_default
    if levels is None:
        levels = current["trackLevels"] if current else {}
    level = schedule.target_level(content, level or (current["level"] if current else None)).id
    hours = round((5 * weekday + 2 * weekend) / 60, 1)
    stamp = utc_now_iso()
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO prep_plans (user_id, plan_id, start_date, hours_per_week, level, language, created_at, updated_at)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?) ON CONFLICT(user_id) DO UPDATE SET start_date = excluded.start_date,"
            " hours_per_week = excluded.hours_per_week, level = excluded.level, language = excluded.language,"
            " updated_at = excluded.updated_at",
            (user_id, content.plan.id, start.isoformat(), hours, level, content.plan.defaults.language, stamp, stamp),
        )
        conn.execute("UPDATE prep_plans SET timeline_weeks = ?, weekday_minutes = ?, weekend_minutes = ?,"
                     " track_levels = ?, interview_date = NULL WHERE user_id = ?",
                     (weeks, weekday, weekend, json.dumps(levels, sort_keys=True), user_id))
        # Setting up the plan is the onboarding now: never send this learner to the old questions.
        conn.execute("UPDATE users SET onboarded_at = COALESCE(onboarded_at, ?) WHERE id = ?", (stamp, user_id))
    plan = get_plan(user_id)
    assert plan is not None
    return plan


def n_weeks(plan: dict[str, Any]) -> int:
    return schedule.for_plan(plan).n_weeks


def week_dates(plan: dict[str, Any], n: int) -> tuple[date, date]:
    """Monday and Sunday of week n (the first week may start before the plan does)."""
    w = schedule.for_plan(plan).week(n)
    return w.start, w.end


def week_number(plan: dict[str, Any], day: date) -> int:
    """1-based week of the plan that holds ``day``; 0 before the start, one past the last week after the end."""
    sched = schedule.for_plan(plan)
    if day < date.fromisoformat(plan["startDate"]):
        return 0
    if day > sched.end:
        return sched.n_weeks + 1
    return (day - sched.weeks[0].start).days // 7 + 1


def target(plan: dict[str, Any], n: int) -> int:
    """New problems on week n's days."""
    sched = schedule.for_plan(plan)
    return len(sched.week(n).problems) if sched.has_week(n) else 0


def day_minutes(plan: dict[str, Any], day: date, content: PrepContent | None = None) -> int:
    """The time the learner said a usual weekday or weekend day has."""
    return int(plan["weekendMinutes"] if day.weekday() >= 5 else plan["weekdayMinutes"])


# ---------- days of a week ----------

DAYS_PER_WEEK = 7
WEEKDAY_SHORT = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
WEEKDAY_NAME = dict(zip(WEEKDAY_SHORT, ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]))


def day_ranges(plan: dict[str, Any], n: int) -> list[tuple[date, date]]:
    """Calendar day of each of week n's 7 days (one date each)."""
    return [(d.date, d.date) for d in schedule.for_plan(plan).week(n).days]


def day_number(plan: dict[str, Any], n: int, day: date) -> int:
    """1-based day of week n that holds ``day`` (clamped to 1..7)."""
    a, b = week_dates(plan, n)
    if day < a:
        return 1
    if day > b:
        return DAYS_PER_WEEK
    return day.weekday() + 1


def week_days(plan: dict[str, Any], n: int, content: PrepContent | None = None) -> list[dict[str, Any]]:
    """Week n's days as plain dicts, from the schedule fitted to the learner's timeline."""
    return [{"day": d.day, "title": d.title, "level": d.level, "note": d.note, "catchUp": d.catch_up,
             "off": d.off, "rest": d.rest, "tasks": d.tasks, "problems": d.problems, "studyMinutes": d.minutes,
             "mock": {"taskId": d.mock, "part": d.mock_part, "parts": d.mock_parts, "minutes": d.mock_minutes}
             if d.mock else None}
            for d in schedule.for_plan(plan).week(n).days]


def _item_json(content: PrepContent, kind: str, iid: str, status: dict[str, dict[str, Any]],
               done: dict[str, dict[str, Any]], week: int | None = None) -> dict[str, Any]:
    if kind == "task":
        d = done.get(iid)
        out = {"type": "task", **content.task_json(iid), "label": schedule.item_label(content, iid), "done": bool(d), "doneOn": d["done_on"] if d else None,
               "confidence": d["confidence"] if d else None}
        if week is not None:
            out["week"] = week
        return out
    hide = content.is_mixed(iid) and iid not in status  # the learner names the pattern first
    return {"type": "problem", **content.problem_json(iid, hide), **status.get(iid, {}), "done": iid in status}


def pattern_lessons(content: PrepContent, problem_ids: list[str], status: dict[str, dict[str, Any]],
                    skim: bool = False) -> list[dict[str, Any]]:
    """The lessons to read before these problems: one for each pattern the learner has not tried a problem of yet."""
    tried = {content.problems[p][0].id for p in status if p in content.problems}
    out = []
    for pattern in dict.fromkeys(content.problems[p][0].id for p in problem_ids if p in content.problems):
        gid = content.primers.get(pattern)
        if gid and pattern not in tried:
            meta = content.guides[gid].meta
            out.append({"guideId": gid, "patternId": pattern, "title": meta.title,
                        "summary": meta.summary, "minutes": schedule.SKIM_MINUTES if skim else meta.minutes})
    return out


def _day_label(lo: date, hi: date, k: int) -> str:
    return WEEKDAY_SHORT[lo.weekday()] if lo == hi else f"Day {k}"


def days_view(plan: dict[str, Any], n: int, today: date, content: PrepContent, status: dict[str, dict[str, Any]],
              done: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    """Each day of week n with its items and a state the page can show without judging:

    done (every item done), today, behind (a past day with work left: it carries over, nothing is lost),
    upcoming, catchup (the week's catch-up day when it is not today), or off (before the plan starts)."""
    out = []
    ranges = day_ranges(plan, n)
    skim = (plan.get("trackLevels") or {}).get("dsa") == "comfortable"
    first_day = {i.id: i.lesson for d in schedule.for_plan(plan).week(n).days for i in d.items if i.lesson}
    for d in week_days(plan, n, content):
        lo, hi = ranges[d["day"] - 1]
        items = [_item_json(content, "task", t, status, done, n) for t in d["tasks"] if t in content.tasks] + \
                [_item_json(content, "problem", p, status, done) for p in d["problems"] if p in content.problems]
        left = sum(1 for i in items if not i["done"])
        minutes = sum(i["minutes"] for i in items if i["type"] == "task") + NEW_PROBLEM_MINUTES * \
            sum(1 for i in items if i["type"] == "problem")
        starts = [p for p in d["problems"] if p in first_day]  # problems that open a pattern in this plan
        lessons = pattern_lessons(content, starts, {}, skim)
        minutes += sum(lesson["minutes"] for lesson in lessons)
        mock = d["mock"]
        if mock:  # count the part of the mock that falls on this day
            minutes += mock["minutes"] - (content.tasks[mock["taskId"]][1].minutes if mock["part"] == 1 else 0)
        if d["off"]:
            state = "off"
        elif lo <= today <= hi:
            state = "today"
        elif items and left == 0:
            state = "done"
        elif d["catchUp"]:
            state = "catchup"
        elif hi < today:
            state = "behind"
        else:
            state = "upcoming"
        out.append({**{k: v for k, v in d.items() if k not in ("tasks", "problems")},
                    "startDate": lo.isoformat(), "endDate": hi.isoformat(), "label": _day_label(lo, hi, d["day"]),
                    "state": state, "minutes": minutes, "lessons": lessons, "total": len(items), "left": left, "items": items})
    return out


def week_progress(user_id: str, plan: dict[str, Any], content: PrepContent | None = None) -> dict[int, dict[str, int]]:
    """Per week: items on its days (tasks and new problems) and how many are done, for the week tiles."""
    done = _tasks_done(user_id)
    tried = {a["problem_id"] for a in _attempts(user_id)}
    out = {}
    for w in schedule.for_plan(plan).weeks:
        out[w.week] = {"done": sum(1 for t in w.tasks if t in done) + sum(1 for p in w.problems if p in tried),
                       "total": len(w.tasks) + len(w.problems)}
    return out


def weeks_json(plan: dict[str, Any] | None, content: PrepContent | None = None) -> list[dict[str, Any]]:
    """The plan's weeks for the tiles: phase, focus, dates and counts. Without a plan, the 12-week syllabus."""
    content = content or get_prep()
    if not plan:
        return [{"week": w.week, "phase": w.phase, "focus": w.focus, "dsaTarget": w.dsa_target, "mixed": w.mixed,
                 "tasks": len(w.tasks), "short": False} for w in content.plan.weeks]
    return [{"week": w.week, "phase": w.phase, "focus": w.focus, "also": w.also, "dsaTarget": len(w.problems), "mixed": False,
             "tasks": len(w.tasks), "short": w.short, "startDate": w.start.isoformat(), "endDate": w.end.isoformat()}
            for w in schedule.for_plan(plan).weeks]


# ---------- what the learner logged ----------

def _attempts(user_id: str) -> list[dict[str, Any]]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM prep_attempts WHERE user_id = ? ORDER BY attempted_on, created_at", (user_id,)
        ).fetchall()
    return [dict(r) for r in rows]


def _resolves(user_id: str) -> dict[str, dict[str, Any]]:
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM prep_resolves WHERE user_id = ?", (user_id,)).fetchall()
    return {r["problem_id"]: dict(r) for r in rows}


def _tasks_done(user_id: str) -> dict[str, dict[str, Any]]:
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM prep_tasks WHERE user_id = ?", (user_id,)).fetchall()
    return {r["task_id"]: dict(r) for r in rows}


LATE_CHECK_DAYS = 21  # the last check before a once-helped problem retires


def next_resolve(result: Result, first: bool, streak: int, helped: bool = False) -> tuple[int | None, int]:
    """(days until the next re-solve or None when retired, new clean streak).

    helped: an earlier attempt at this problem was not clean (failed, a hint or the solution). Such a problem
    needs three clean solves in a row to retire, the last one 21 days after the second, so recall is tested
    after a real gap and not only a week later."""
    if result in ("failed", "solution"):
        return 1, 0
    if result == "hint":
        return 3, 0
    if first:
        return 14, 1
    streak += 1
    needed = 3 if helped else 2
    if streak >= needed:
        return None, streak
    if helped and streak == 2:
        return LATE_CHECK_DAYS, streak
    return 7, streak


def log_attempt(user_id: str, problem_id: str, minutes: int, result: Result, mistake: str | None, note: str | None,
                now: datetime | None = None) -> dict[str, Any]:
    today = user_today(user_id, now)
    prior = [a for a in _attempts(user_id) if a["problem_id"] == problem_id]
    first = not prior
    state = _resolves(user_id).get(problem_id)
    helped = any(a["result"] != "clean" for a in prior)
    days, streak = next_resolve(result, first, state["clean_streak"] if state else 0, helped)
    due = (today + timedelta(days=days)).isoformat() if days is not None else None
    stamp = utc_now_iso()
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO prep_attempts (id, user_id, problem_id, kind, attempted_on, minutes, result, mistake, note, created_at)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (uuid.uuid4().hex, user_id, problem_id, "new" if first else "resolve", today.isoformat(), minutes, result,
             mistake, note, stamp),
        )
        conn.execute(
            "INSERT INTO prep_resolves (user_id, problem_id, due_on, clean_streak, retired, updated_at) VALUES (?, ?, ?, ?, ?, ?)"
            " ON CONFLICT(user_id, problem_id) DO UPDATE SET due_on = excluded.due_on, clean_streak = excluded.clean_streak,"
            " retired = excluded.retired, updated_at = excluded.updated_at",
            (user_id, problem_id, due, streak, 0 if due else 1, stamp),
        )
    card = False
    if note and note.strip():
        from backend.app.services.highlights import enroll_insight

        content = get_prep()
        pattern = content.problems[problem_id][0] if problem_id in content.problems else None
        topic = (content.primers.get(pattern.id) or pattern.id) if pattern else problem_id
        card = enroll_insight(user_id, problem_id, topic, now)
    pattern = get_prep().problems[problem_id][0].title if problem_id in get_prep().problems else None
    return {"problemId": problem_id, "patternTitle": pattern, "kind": "new" if first else "resolve", "result": result, "nextDueOn": due,
            "retired": due is None, "cleanStreak": streak, "insightCard": card}


def set_task(user_id: str, task_id: str, done: bool, confidence: Confidence | None, note: str | None,
             now: datetime | None = None) -> dict[str, Any]:
    stamp = utc_now_iso()
    with get_conn() as conn:
        if not done:
            conn.execute("DELETE FROM prep_tasks WHERE user_id = ? AND task_id = ?", (user_id, task_id))
        else:
            conn.execute(
                "INSERT INTO prep_tasks (user_id, task_id, done_on, confidence, note, updated_at) VALUES (?, ?, ?, ?, ?, ?)"
                " ON CONFLICT(user_id, task_id) DO UPDATE SET confidence = excluded.confidence, note = excluded.note,"
                " updated_at = excluded.updated_at",
                (user_id, task_id, user_today(user_id, now).isoformat(), confidence, note, stamp),
            )
    return {"taskId": task_id, "done": done, "confidence": confidence if done else None}


def tick_chapter(user_id: str, topic_id: str, now: datetime | None = None) -> str | None:
    """Finishing a chapter ticks the plan task that asked for it: the first study task on that chapter, so a
    revision task late in the plan stays open. Returns the task ticked, or None when there is nothing to tick."""
    content = get_prep()
    task = next((t for w in content.plan.weeks for t in w.tasks if t.topic_id == topic_id and t.kind == "study"), None)
    if not task or task.id in _tasks_done(user_id):
        return None
    set_task(user_id, task.id, True, None, None, now)
    return task.id


# ---------- views ----------

def _problem_status(content: PrepContent, attempts: list[dict[str, Any]], resolves: dict[str, dict[str, Any]],
                    today: date) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    for a in attempts:
        s = out.setdefault(a["problem_id"], {"attempts": 0, "firstOn": a["attempted_on"]})
        s["attempts"] += 1
        s["lastResult"] = a["result"]
        s["lastOn"] = a["attempted_on"]
        s["lastMinutes"] = a["minutes"]
    for pid, r in resolves.items():
        if pid in out:
            out[pid]["dueOn"] = r["due_on"]
            out[pid]["retired"] = bool(r["retired"])
            out[pid]["due"] = bool(r["due_on"] and r["due_on"] <= today.isoformat())
    return out


def _new_in_range(attempts: list[dict[str, Any]], a: date, b: date) -> int:
    return sum(1 for x in attempts if x["kind"] == "new" and a.isoformat() <= x["attempted_on"] <= b.isoformat())


def readiness(user_id: str, plan: dict[str, Any], today: date, content: PrepContent | None = None) -> dict[str, Any]:
    """Per track: coverage of the whole plan x quality of recent work, plus pace against the plan so far."""
    content = content or get_prep()
    attempts = _attempts(user_id)
    done = _tasks_done(user_id)
    wk = week_number(plan, today)
    sched = schedule.for_plan(plan)

    total_dsa = sum(len(w.problems) for w in sched.weeks)
    attempted = {a["problem_id"] for a in attempts}
    recent = attempts[-QUALITY_WINDOW:]
    dsa_quality = sum(RESULT_SCORE[a["result"]] for a in recent) / len(recent) if recent else None
    dsa_cov = min(1.0, len(attempted) / total_dsa) if total_dsa else 0.0
    expected_dsa = 0.0
    for w in sched.weeks:
        if w.week < wk:
            expected_dsa += len(w.problems)
        elif w.week == wk:
            expected_dsa += sum(len(d.problems) for d in w.days if d.date < today)  # today's own are not late yet
    tracks: dict[str, Any] = {
        "dsa": {"coverage": round(dsa_cov, 3), "quality": None if dsa_quality is None else round(dsa_quality, 3),
                "readiness": round(100 * dsa_cov * (dsa_quality if dsa_quality is not None else 0)),
                "done": len(attempted), "total": total_dsa, "expectedByNow": math.floor(expected_dsa),
                "behind": max(0, math.floor(expected_dsa) - len(attempted))},
    }
    for track in ("lld", "hld"):
        tasks = [(w.week, content.tasks[tid][1]) for w in sched.weeks for tid in w.tasks
                 if content.tasks[tid][1].track == track]
        finished = [t for _, t in tasks if t.id in done]
        scored = [CONFIDENCE_SCORE[done[t.id]["confidence"]] for t in finished
                  if t.kind in PRACTICE_KINDS and done[t.id].get("confidence")]
        quality = sum(scored) / len(scored) if scored else None
        cov = len(finished) / len(tasks) if tasks else 0.0
        expected = sum(1 for week, _ in tasks if week < wk)
        overdue = sum(1 for week, t in tasks if week < wk and t.id not in done)
        tracks[track] = {"coverage": round(cov, 3), "quality": None if quality is None else round(quality, 3),
                         "readiness": round(100 * cov * (quality if quality is not None else 1.0)),
                         "done": len(finished), "total": len(tasks), "expectedByNow": expected, "behind": overdue}
    return tracks


def week_view(user_id: str, plan: dict[str, Any], n: int, now: datetime | None = None) -> dict[str, Any]:
    content = get_prep()
    today = user_today(user_id, now)
    sched = schedule.for_plan(plan)
    w = sched.week(n)
    attempts = _attempts(user_id)
    status = _problem_status(content, attempts, _resolves(user_id), today)
    done = _tasks_done(user_id)
    in_plan = set(sched.item_week)
    week_problems = set(w.problems)
    patterns = []
    for p in content.dsa.patterns:
        if not any(pr.id in week_problems for pr in p.problems):
            continue
        patterns.append({"id": p.id, "title": p.title, "signal": p.signal, "primerId": content.primers.get(p.id),
                         "problems": [{**content.problem_json(pr.id), **status.get(pr.id, {}),
                                       "inPlan": pr.id in in_plan, "planWeek": sched.item_week.get(pr.id)}
                                      for pr in p.problems]})
    tasks = []
    for tid in w.tasks:
        d = done.get(tid)
        tasks.append({**content.task_json(tid), "week": n, "done": bool(d), "doneOn": d["done_on"] if d else None,
                      "confidence": d["confidence"] if d else None})
    return {
        "week": n, "phase": w.phase, "focus": w.focus, "also": w.also, "startDate": w.start.isoformat(), "endDate": w.end.isoformat(),
        "mixed": False, "short": w.short, "weeks": sched.n_weeks,
        "dsa": {"target": len(w.problems), "done": sum(1 for pid in w.problems if pid in status), "patterns": patterns,
                "pool": []},
        "tasks": tasks,
        "isCurrent": week_number(plan, today) == n,
        "curated": True,
        "days": days_view(plan, n, today, content, status, done),
        # Problems of this week's patterns that the timeline leaves out: there to do when there is time.
        "extras": [{**content.problem_json(pr.id), **status.get(pr.id, {})}
                   for p in content.dsa.patterns if any(pr.id in week_problems for pr in p.problems)
                   for pr in p.problems if pr.id not in in_plan],
    }


def all_tasks(user_id: str, track: str | None = None) -> list[dict[str, Any]]:
    """Every plan task in week order, short lessons included, with this learner's done state (for the Library's
    HLD list)."""
    content = get_prep()
    done = _tasks_done(user_id)
    out = []
    short = {}
    for c in content.condensed.values():
        short.setdefault(c.week, []).append(c)
    for w in content.plan.weeks:
        # A short lesson sits just before the week it condenses lessons from.
        for t in [*short.get(w.week, []), *w.tasks]:
            if track and t.track != track:
                continue
            d = done.get(t.id)
            out.append({**content.task_json(t.id), "done": bool(d), "doneOn": d["done_on"] if d else None,
                        "confidence": d["confidence"] if d else None})
    return out


def dsa_view(user_id: str, now: datetime | None = None) -> dict[str, Any]:
    content = get_prep()
    today = user_today(user_id, now)
    status = _problem_status(content, _attempts(user_id), _resolves(user_id), today)
    return {
        "patterns": [{"id": p.id, "title": p.title, "week": p.week, "signal": p.signal, "primerId": content.primers.get(p.id),
                      "problems": [{**content.problem_json(pr.id), **status.get(pr.id, {})} for pr in p.problems]}
                     for p in content.dsa.patterns],
        "mistakeTags": [m.model_dump() for m in content.plan.mistake_tags],
    }


_LESSON_PREFIX = re.compile(r"^(Layer \d+|LLD problem|Timed design|Patterns):\s*")
_LAYER = re.compile(r"^Layer (\d+)[:,]\s*")

# Where a lesson sits, said before its summary: the lists show that already.
_SUMMARY_LEAD = re.compile(r"^(Layer \d+ of the request path\.|Layer \d+, |For short plans\.)?\s*([Ss]econd half:)?\s*")


def lesson_name(title: str) -> str:
    """A lesson's name for the Library's lists: "Layer 6: queues and streams" -> "Queues and streams",
    "Trees, on Thali's delivery-area map" -> "Trees". Commas stay, because they often join two subjects."""
    title = _LESSON_PREFIX.sub("", title)
    if not title.startswith("Machine coding"):
        title = title.split(": ")[0]
    title = re.split(r" \(|, (?:on|in|at|learned|shown|one|\d+ minutes)\b", title)[0]
    return title[:1].upper() + title[1:]


def _first_sentence(text: str) -> str:
    text = _SUMMARY_LEAD.sub("", text.strip())
    text = re.split(r"(?<=[.?!])\s", text, maxsplit=1)[0]
    return text[:1].upper() + text[1:]


def course_view(user_id: str, plan: dict[str, Any] | None, now: datetime | None = None) -> dict[str, Any]:
    """Everything there is to learn, for the Library: each pattern, lesson, problem and timed design once, with the
    week of the learner's own plan that holds it (None when the plan leaves it out). Without a plan the weeks are
    the full syllabus's. Checks, mocks and drills are not here: they are practice, not lessons."""
    content = get_prep()
    today = user_today(user_id, now)
    sched = schedule.for_plan(plan) if plan else None
    done = _tasks_done(user_id)
    solved = {a["problem_id"] for a in _attempts(user_id) if a["result"] != "failed"}

    def week_of(iid: str, syllabus: int) -> int | None:
        return sched.item_week.get(iid) if sched else None if iid in content.condensed else syllabus

    items: list[dict[str, Any]] = []
    for p in content.dsa.patterns:
        weeks = [w for w in (week_of(pr.id, p.week) for pr in p.problems) if w]
        items.append({"id": p.id, "track": "dsa", "kind": "pattern", "title": p.title, "summary": p.signal,
                      "week": min(weeks, default=None), "guideId": content.primers.get(p.id),
                      "solved": sum(1 for pr in p.problems if pr.id in solved), "total": len(p.problems)})
    listed: set[str] = set()
    for tid, (syllabus, t) in content.tasks.items():
        guide = content.guides.get(t.guide_id or "")
        design = content.designs.get(t.design_id or "")
        if not (guide or design or t.topic_id or t.machine_id in content.machine) or t.kind in ("check", "mock", "drill"):
            continue
        if guide:
            listed.add(guide.meta.id)
        track = "design" if design else guide.meta.track if guide else t.track
        kind = "design" if design else "problem" if t.kind == "problem" else "lesson"
        machine = content.machine.get(t.machine_id or "")
        chapter = get_content().public(t.topic_id) if t.topic_id and not (guide or design) else None
        about = (guide.meta.summary if guide else design.prompt if design else machine.meta.summary if machine
                 else chapter["summary"] if chapter else "")
        layer = _LAYER.match(t.title)
        items.append({"id": tid, "track": track, "kind": kind, "title": lesson_name(t.title),
                      "summary": _first_sentence(about),
                      "minutes": t.minutes, "week": week_of(tid, syllabus), "done": tid in done,
                      "layer": int(layer.group(1)) if layer else None, "guideId": guide.meta.id if guide else None,
                      "topicId": t.topic_id, "designId": design.id if design else None, "machineId": t.machine_id})
    for g in content.guides.values():  # lessons no plan task opens: always outside the weeks
        if g.meta.id in listed or g.meta.pattern_id:
            continue
        layer = _LAYER.match(g.meta.summary)
        items.append({"id": g.meta.id, "track": g.meta.track, "kind": "problem" if g.meta.kind == "problem" else "lesson",
                      "title": lesson_name(g.meta.title), "summary": _first_sentence(g.meta.summary),
                      "minutes": g.meta.minutes, "week": None, "done": False,
                      "layer": int(layer.group(1)) if layer else None, "guideId": g.meta.id})
    return {"hasPlan": bool(plan), "weeks": sched.n_weeks if sched else len(content.weeks),
            "currentWeek": week_number(plan, today) if plan else None, "items": items}



def practice_weeks(user_id: str) -> dict[str, int]:
    """The week of the learner's plan that holds each task, long mocks (which have days of their own) included."""
    plan = get_plan(user_id)
    if not plan:
        return {}
    sched = schedule.for_plan(plan)
    mocks: dict[str, int] = {}
    for w in sched.weeks:
        for d in w.days:
            if d.mock:
                mocks.setdefault(d.mock, w.week)
    return {**mocks, **sched.item_week}


WAITING_SHOWN = 5
RESOLVES_PER_DAY = 2  # a backlog of re-solves is spread over the next days, most at risk first
SHORT_DAY_MINUTES = 20
RESULT_RISK = {"failed": 0, "solution": 1, "hint": 2, "clean": 3}


def _spent_today(content: PrepContent, today: date, attempts: list[dict[str, Any]], done: dict[str, dict[str, Any]],
                 skim: bool) -> int:
    """Minutes of the plan's work finished today, counted as the plan counts them."""
    iso = today.isoformat()
    spent = sum(content.tasks[t][1].minutes for t, d in done.items() if d["done_on"] == iso and t in content.tasks)
    now = [a for a in attempts if a["attempted_on"] == iso]
    spent += sum(NEW_PROBLEM_MINUTES if a["kind"] == "new" else RESOLVE_MINUTES for a in now)
    before = {a["problem_id"]: {} for a in attempts if a["attempted_on"] < iso}
    return spent + sum(x["minutes"] for x in pattern_lessons(content, [a["problem_id"] for a in now], before, skim))


def plan_today(user_id: str, plan: dict[str, Any], now: datetime | None = None, short: bool = False) -> dict[str, Any]:
    """Today's work: re-solves first, then this day's tasks and problems from the week's day split, then anything
    earlier days left undone, as far as today's time allows.

    The catch-up day has nothing new: it gathers this week's and earlier weeks' leftovers. ``short`` is the
    20-minute version of the day (one re-solve or one problem), which still counts as a study day."""
    content = get_prep()
    today = user_today(user_id, now)
    wk = week_number(plan, today)
    budget = day_minutes(plan, today, content)
    base = {"date": today.isoformat(), "week": wk, "minutes": budget, "plan": plan,
            "readiness": readiness(user_id, plan, today, content)}
    if plan.get("pausedOn"):
        return {**base, "state": "paused", "pausedOn": plan["pausedOn"], "cards": [], "isBuffer": False}
    if wk == 0:
        return {**base, "state": "not_started", "startsOn": plan["startDate"], "cards": [], "isBuffer": False}
    sched = schedule.for_plan(plan)
    if wk > sched.n_weeks:
        return {**base, "state": "finished", "cards": [], "isBuffer": False,
                "unfinished": _after_the_end(user_id, sched, today)}

    attempts = _attempts(user_id)
    resolves = _resolves(user_id)
    status = _problem_status(content, attempts, resolves, today)
    done = _tasks_done(user_id)
    left = budget
    cards: list[dict[str, Any]] = []

    due = sorted((r for r in resolves.values() if r["due_on"] and r["due_on"] <= today.isoformat() and not r["retired"]
                  and r["problem_id"] in content.problems),
                 key=lambda r: (RESULT_RISK.get(status.get(r["problem_id"], {}).get("lastResult", "clean"), 3),
                                r["due_on"], r["problem_id"]))
    if not budget:
        due = []  # a day the learner keeps free: re-solves wait for the next study day
    clears_on = None
    if due:
        pick = due[: 1 if short else RESOLVES_PER_DAY]
        problems = [{**content.problem_json(r["problem_id"]), **status.get(r["problem_id"], {})} for r in pick]
        rest = len(due) - len(pick)
        if rest:
            clears_on = (today + timedelta(days=math.ceil(rest / RESOLVES_PER_DAY))).isoformat()
        mins = RESOLVE_MINUTES * len(problems)
        reason = "From earlier attempts, the shakiest first; solve from a blank editor"
        if rest:
            reason += f". The other {rest} wait for the next days, {RESOLVES_PER_DAY} a day"
        cards.append({"kind": "resolve", "title": f"Re-solve {len(problems)} problem{'s' if len(problems) != 1 else ''}",
                      "reason": reason, "minutes": mins, "problems": problems, "waiting": rest, "clearsOn": clears_on})
        left -= mins

    a, b = week_dates(plan, wk)
    w = sched.week(wk)
    k = day_number(plan, wk, today)
    days = days_view(plan, wk, today, content, status, done)
    todays = days[k - 1]
    ranges = day_ranges(plan, wk)

    # Today's own items, then anything earlier this week left undone ("carried over", never "missed").
    # The catch-up day also gathers earlier weeks' leftovers.
    mine = [dict(i, why=None) for i in todays["items"] if not i["done"]]
    mock = todays["mock"]
    if mock and mock["parts"] > 1:
        if mock["part"] > 1 and mock["taskId"] not in done:
            mine.insert(0, _item_json(content, "task", mock["taskId"], status, done, wk))
        for i in mine:
            if i["id"] == mock["taskId"]:
                i["why"] = f"Round {mock['part']} of {mock['parts']} today" if mock["part"] == 1 else "The next round today"
                i["minutes"] = mock["minutes"]
    carried: list[dict[str, Any]] = []
    if todays["catchUp"]:  # oldest first: earlier weeks' material comes before what builds on it
        for n in range(1, wk):
            for d in days_view(plan, n, today, content, status, done):
                for i in d["items"]:
                    if not i["done"]:
                        carried.append(dict(i, why=f"Left from week {n}"))
    for d in days[: k - 1]:
        for i in d["items"]:
            if not i["done"]:
                carried.append(dict(i, why=f"Left from {WEEKDAY_NAME.get(d['label'], d['label'])}"))

    skim = (plan.get("trackLevels") or {}).get("dsa") == "comfortable"
    opened: set[str] = set()  # lessons already counted in today's time

    def cost(i: dict[str, Any]) -> int:
        if i["type"] != "problem":
            return int(i["minutes"])
        lesson = next((x for x in pattern_lessons(content, [i["id"]], status, skim) if x["guideId"] not in opened), None)
        return NEW_PROBLEM_MINUTES + (lesson["minutes"] if lesson else 0)

    def take(i: dict[str, Any]) -> int:
        c = cost(i)
        opened.update(x["guideId"] for x in pattern_lessons(content, [i["id"]], status, skim) if i["type"] == "problem")
        return c

    if not budget and not todays["catchUp"]:  # a day the learner keeps free: nothing carries onto it
        carried = []
    in_hand = {i["id"] for i in mine}
    carried = [i for i in carried if i["id"] not in in_hand]
    picked = list(mine)
    left -= sum(take(i) for i in mine)
    spent = _spent_today(content, today, attempts, done, skim)
    left -= spent  # finishing today's work ends the day: it doesn't make room for more
    shown_carried = 0
    waiting: list[dict[str, Any]] = []  # no room today: listed under today's work, for anyone with time to spare
    for i in carried:
        # Fit carried work into what is left of today's time; always offer one item when today has nothing of its own.
        if cost(i) <= left + 10 or (not picked and shown_carried == 0 and not spent):
            picked.append(i)
            left -= take(i)
            shown_carried += 1
        else:
            waiting.append(i)
    for i in picked:  # what a lesson is about, for the one at the top of the page
        guide = content.guides.get(i.get("guideId") or "")
        if guide:
            i["summary"] = guide.meta.summary

    problems = [i for i in picked if i["type"] == "problem"]
    tasks = [i for i in picked if i["type"] == "task"]
    label = todays["title"]
    if problems:
        mins = NEW_PROBLEM_MINUTES * len(problems)
        new_today = sum(1 for i in problems if not i["why"])
        lessons = pattern_lessons(content, [i["id"] for i in problems], status, skim)
        cards.append({"kind": "dsa", "lessons": lessons, "title": f"Solve {len(problems)} problem{'s' if len(problems) != 1 else ''}",
                      "reason": (f"Day {k}: {label}" if new_today else "Problems carried over from earlier days"),
                      "minutes": mins,
                      "problems": [{k2: v for k2, v in i.items() if k2 not in ("type", "done")} for i in problems]})
    if tasks:
        reasons = [t["why"] for t in tasks if t["why"]]
        cards.append({"kind": "tasks", "title": "Study and practice",
                      "reason": f"Week {wk}, day {k}: {label}" if len(reasons) < len(tasks) else reasons[0],
                      "minutes": sum(t["minutes"] for t in tasks),
                      "tasks": [{k2: v for k2, v in t.items() if k2 != "type"} for t in tasks]})

    # Nothing left today: offer the next day with work, so a free evening can get ahead.
    ahead = None
    if not mine and not carried:
        nxt = next((d for d in days[k:] if d["left"] > 0), None)
        if nxt:
            ahead = {"day": nxt["day"], "label": nxt["label"], "title": nxt["title"], "left": nxt["left"],
                     "startDate": nxt["startDate"]}

    backlog_problems = sum(1 for n in range(1, wk) for pid in sched.week(n).problems if pid not in status)
    overdue = [t for n in range(1, wk) for t in sched.week(n).tasks if t not in done]
    total_items = sum(d["total"] for d in days)
    if short:
        cards = _short_day(cards)
    return {**base, "state": "active", "isBuffer": bool(todays["catchUp"]), "cards": cards, "short": short,
            "minutesLeft": max(0, left),
            "day": {"week": wk, "day": k, "label": todays["label"], "title": todays["title"], "level": todays["level"],
                    "note": todays["note"], "catchUp": todays["catchUp"], "startDate": ranges[k - 1][0].isoformat(),
                    "endDate": ranges[k - 1][1].isoformat(), "carried": len(carried), "carriedShown": shown_carried,
                    "waiting": waiting[:WAITING_SHOWN], "ahead": ahead},
            "weekProgress": {"dsaDone": sum(1 for pid in w.problems if pid in status), "dsaTarget": len(w.problems),
                             "tasksDone": sum(1 for t in w.tasks if t in done), "tasksTotal": len(w.tasks),
                             "itemsDone": total_items - sum(d["left"] for d in days), "itemsTotal": total_items,
                             "days": [{"day": d["day"], "label": d["label"], "state": d["state"], "left": d["left"],
                                       "total": d["total"], "catchUp": d["catchUp"]} for d in days]},
            "backlog": {"problems": backlog_problems, "tasks": len(overdue)}}


def _short_day(cards: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The 20-minute version of today: one re-solve if any is due, else one problem, else the shortest task."""
    for kind, key in (("resolve", "problems"), ("dsa", "problems")):
        card = next((c for c in cards if c["kind"] == kind and c.get(key)), None)
        if card:
            minutes = RESOLVE_MINUTES if kind == "resolve" else NEW_PROBLEM_MINUTES
            return [{**card, "title": "Solve 1 problem" if kind == "dsa" else "Re-solve 1 problem", key: card[key][:1],
                     "minutes": minutes, "reason": "The short version of today: one problem still counts as a study day"}]
    card = next((c for c in cards if c["kind"] == "tasks" and c.get("tasks")), None)
    if card:
        task = min(card["tasks"], key=lambda t: t["minutes"])
        return [{**card, "tasks": [task], "minutes": task["minutes"],
                 "reason": "The short version of today: one thing still counts as a study day"}]
    return []


def problem_attempts(user_id: str, problem_id: str) -> list[dict[str, Any]]:
    return [{"attemptedOn": a["attempted_on"], "kind": a["kind"], "minutes": a["minutes"], "result": a["result"],
             "mistake": a["mistake"], "note": a["note"]}
            for a in _attempts(user_id) if a["problem_id"] == problem_id]


def mistakes(user_id: str) -> list[dict[str, Any]]:
    """Attempts grouped by mistake tag, most frequent first."""
    content = get_prep()
    counts: dict[str, int] = {}
    for a in _attempts(user_id):
        if a["mistake"]:
            counts[a["mistake"]] = counts.get(a["mistake"], 0) + 1
    labels = {m.id: m.label for m in content.plan.mistake_tags}
    return [{"id": k, "label": labels.get(k, k), "count": v} for k, v in sorted(counts.items(), key=lambda kv: -kv[1])]



# ---------- timed design write-ups ----------

WRITEUP_MAX_CHARS = 20_000


def writeup_confidence(score: int) -> Confidence:
    """12-point rubric to the plan's confidence: 10+ solid, 7-9 ok, below 7 shaky."""
    return "solid" if score >= 10 else "ok" if score >= 7 else "shaky"


def _writeup_json(row: dict[str, Any], with_answers: bool) -> dict[str, Any]:
    out = {"id": row["id"], "designId": row["design_id"], "writtenOn": row["written_on"], "seconds": row["seconds"],
           "score": row["score"], "ticks": json.loads(row["ticks"]) if row["ticks"] else None,
           "confidence": writeup_confidence(row["score"]) if row["score"] is not None else None}
    if with_answers:
        out["answers"] = json.loads(row["answers"])
    return out


def writeups(user_id: str, design_id: str) -> list[dict[str, Any]]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM prep_writeups WHERE user_id = ? AND design_id = ? ORDER BY created_at DESC", (user_id, design_id)
        ).fetchall()
    return [_writeup_json(dict(r), with_answers=False) for r in rows]


def get_writeup(user_id: str, writeup_id: str) -> dict[str, Any] | None:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM prep_writeups WHERE id = ? AND user_id = ?", (writeup_id, user_id)).fetchone()
    return _writeup_json(dict(row), with_answers=True) if row else None


def submit_writeup(user_id: str, design_id: str, answers: dict[str, str], seconds: int,
                   now: datetime | None = None) -> dict[str, Any]:
    stamp = utc_now_iso()
    wid = uuid.uuid4().hex
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO prep_writeups (id, user_id, design_id, written_on, seconds, answers, ticks, score, created_at, updated_at)"
            " VALUES (?, ?, ?, ?, ?, ?, NULL, NULL, ?, ?)",
            (wid, user_id, design_id, user_today(user_id, now).isoformat(), seconds, json.dumps(answers), stamp, stamp),
        )
    return get_writeup(user_id, wid)  # type: ignore[return-value]


def grade_writeup(user_id: str, writeup_id: str, ticks: list[str], task_id: str | None,
                  now: datetime | None = None) -> dict[str, Any] | None:
    """Store the self-graded rubric and mark the design's plan task done with a confidence from the score."""
    score = len(ticks)
    with get_conn() as conn:
        cur = conn.execute(
            "UPDATE prep_writeups SET ticks = ?, score = ?, updated_at = ? WHERE id = ? AND user_id = ?",
            (json.dumps(ticks), score, utc_now_iso(), writeup_id, user_id),
        )
        if cur.rowcount == 0:
            return None
    if task_id:
        set_task(user_id, task_id, True, writeup_confidence(score), f"Timed write-up: {score}/12", now)
    out = get_writeup(user_id, writeup_id)
    if out is not None:
        out["taskId"] = task_id
    return out


# ---------- mistake journal ----------

def mistake_journal(user_id: str) -> dict[str, Any]:
    """Every attempt that went wrong or carried a mistake tag, newest first, grouped by tag, plus drill misses."""
    content = get_prep()
    labels = {m.id: m.label for m in content.plan.mistake_tags}
    resolves = _resolves(user_id)
    entries = []
    for a in reversed(_attempts(user_id)):
        if not a["mistake"] and a["result"] == "clean":
            continue
        if a["problem_id"] not in content.problems:
            continue
        r = resolves.get(a["problem_id"])
        entries.append({"problem": content.problem_json(a["problem_id"]), "attemptedOn": a["attempted_on"],
                        "result": a["result"], "minutes": a["minutes"], "mistake": a["mistake"], "note": a["note"],
                        "nextDueOn": r["due_on"] if r else None, "retired": bool(r and r["retired"])})
    groups: dict[str, list[dict[str, Any]]] = {}
    for e in entries:
        groups.setdefault(e["mistake"] or "untagged", []).append(e)
    ordered = sorted(groups.items(), key=lambda kv: (kv[0] == "untagged", -len(kv[1])))
    by_pattern: dict[str, int] = {}
    for e in entries:
        by_pattern[e["problem"]["patternTitle"]] = by_pattern.get(e["problem"]["patternTitle"], 0) + 1
    return {
        "total": len(entries),
        "groups": [{"id": k, "label": labels.get(k, "No tag"), "count": len(v), "entries": v} for k, v in ordered],
        "byPattern": [{"pattern": k, "count": v} for k, v in sorted(by_pattern.items(), key=lambda kv: -kv[1])],
        "drillMisses": drill_misses(user_id),
    }


# ---------- pattern recognition drills ----------

DRILL_SIZE = 10
DRILL_OPTIONS = 4


def drill_confidence(right: int, total: int) -> Confidence:
    share = right / total if total else 0
    return "solid" if share >= 0.9 else "ok" if share >= 0.7 else "shaky"


def _drill_answers(user_id: str) -> list[dict[str, Any]]:
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM prep_drill_answers WHERE user_id = ? ORDER BY created_at", (user_id,)).fetchall()
    return [dict(r) for r in rows]


MIN_DRILL_PATTERNS = 3  # fewer than this and a drill is guessing, not recognising


def item_date(plan: dict[str, Any], item_id: str) -> date | None:
    """The day the learner's plan puts a task or problem on, or None when the plan leaves it out."""
    for w in schedule.for_plan(plan).weeks:
        for d in w.days:
            if any(i.id == item_id for i in d.items):
                return d.date
    return None


def patterns_met(plan: dict[str, Any], by: date, at_least: int = 0) -> list[str]:
    """DSA patterns in the learner's own plan whose first problem falls on or before ``by``, in plan order.
    Patterns the timeline leaves out never count. With ``at_least``, the next patterns in the plan fill up to it."""
    content = get_prep()
    order: list[str] = []
    met: set[str] = set()
    for w in schedule.for_plan(plan).weeks:
        for d in w.days:
            for i in d.items:
                if i.kind != "problem":
                    continue
                pid = content.problems[i.id][0].id
                if pid not in order:
                    order.append(pid)
                if d.date <= by:
                    met.add(pid)
    out = [p for p in order if p in met]
    for p in order:
        if len(out) >= at_least:
            break
        if p not in out:
            out.append(p)
    return out


def start_drill(user_id: str, up_to_week: int, task_id: str | None, rng: random.Random | None = None,
                patterns: list[str] | None = None) -> dict[str, Any]:
    """Pick up to 10 items: missed before unseen before answered right, each with the right pattern and 3 others from the same weeks."""
    content = get_prep()
    rng = rng or random.Random()
    titles = {p.id: p.title for p in content.dsa.patterns}
    if patterns is None:
        patterns = [p.id for p in content.dsa.patterns if p.week <= up_to_week]
    eligible = list(patterns)
    others = [p.id for p in content.dsa.patterns if p.id not in eligible]
    history: dict[str, list[int]] = {}
    for a in _drill_answers(user_id):
        history.setdefault(a["item_id"], []).append(a["correct"])
    items = [i for i in content.drills.values() if i.pattern in eligible]

    def rank(item_id: str) -> tuple[float, float]:
        h = history.get(item_id, [])
        if not h:
            return (0, rng.random())
        return (1 + sum(h) - 2 * (len(h) - sum(h)) + len(h) * 0.1, rng.random())

    picked = sorted(items, key=lambda i: rank(i.id))[:DRILL_SIZE]
    rng.shuffle(picked)
    out_items = []
    for item in picked:
        pool = [p for p in eligible if p != item.pattern]
        if len(pool) < DRILL_OPTIONS - 1:
            pool += rng.sample(others, min(len(others), DRILL_OPTIONS - 1 - len(pool)))
        options = rng.sample(pool, DRILL_OPTIONS - 1) + [item.pattern]
        rng.shuffle(options)
        out_items.append({"itemId": item.id, "options": options})
    sid = uuid.uuid4().hex
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO prep_drill_sessions (id, user_id, up_to_week, items, task_id, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (sid, user_id, up_to_week, json.dumps(out_items), task_id, utc_now_iso()),
        )
    return {"id": sid, "upToWeek": up_to_week, "taskId": task_id, "patterns": len(eligible), "items": [
        {"itemId": i["itemId"], "prompt": content.drills[i["itemId"]].prompt,
         "options": [{"id": o, "title": titles[o]} for o in i["options"]]} for i in out_items]}


class DrillError(Exception):
    def __init__(self, status: int, detail: str) -> None:
        super().__init__(detail)
        self.status = status
        self.detail = detail


def answer_drill(user_id: str, session_id: str, item_id: str, chosen: str, ms: int,
                 now: datetime | None = None) -> dict[str, Any]:
    content = get_prep()
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM prep_drill_sessions WHERE id = ? AND user_id = ?", (session_id, user_id)).fetchone()
        if not row:
            raise DrillError(404, "Unknown drill")
        items = json.loads(row["items"])
        mine = next((i for i in items if i["itemId"] == item_id), None)
        if not mine:
            raise DrillError(404, "That question is not in this drill")
        done = {r["item_id"] for r in conn.execute(
            "SELECT item_id FROM prep_drill_answers WHERE session_id = ?", (session_id,)).fetchall()}
        if item_id in done:
            raise DrillError(409, "Already answered")
        if chosen not in mine["options"]:
            raise DrillError(400, "Pick one of the offered patterns")
        item = content.drills[item_id]
        correct = chosen == item.pattern
        conn.execute(
            "INSERT INTO prep_drill_answers (session_id, item_id, user_id, chosen, correct, ms, answered_on, created_at)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (session_id, item_id, user_id, chosen, int(correct), ms, user_today(user_id, now).isoformat(), utc_now_iso()),
        )
        answers = conn.execute("SELECT * FROM prep_drill_answers WHERE session_id = ?", (session_id,)).fetchall()
    titles = {p.id: p.title for p in content.dsa.patterns}
    out: dict[str, Any] = {
        "itemId": item_id, "correct": correct, "pattern": item.pattern, "patternTitle": titles[item.pattern],
        "why": item.why, "problem": content.problem_json(item.problem) if item.problem else None,
        "primerId": content.primers.get(item.pattern), "answered": len(answers), "total": len(items),
    }
    if len(answers) == len(items):
        right = sum(a["correct"] for a in answers)
        out["summary"] = {"right": right, "total": len(items), "seconds": round(sum(a["ms"] for a in answers) / 1000),
                          "confidence": drill_confidence(right, len(items))}
        if row["task_id"]:
            set_task(user_id, row["task_id"], True, drill_confidence(right, len(items)),
                     f"Recognition drill: {right}/{len(items)}", now)
    return out


def drill_stats(user_id: str) -> list[dict[str, Any]]:
    """Per pattern: questions answered, right, and average seconds."""
    content = get_prep()
    stats: dict[str, dict[str, Any]] = {}
    for a in _drill_answers(user_id):
        item = content.drills.get(a["item_id"])
        if not item:
            continue
        s = stats.setdefault(item.pattern, {"answered": 0, "right": 0, "ms": 0})
        s["answered"] += 1
        s["right"] += a["correct"]
        s["ms"] += a["ms"]
    out = []
    for p in content.dsa.patterns:
        s = stats.get(p.id)
        out.append({"patternId": p.id, "title": p.title, "week": p.week, "answered": s["answered"] if s else 0,
                    "right": s["right"] if s else 0,
                    "avgSeconds": round(s["ms"] / s["answered"] / 1000, 1) if s else None})
    return out


def drill_misses(user_id: str, limit: int = 20) -> list[dict[str, Any]]:
    content = get_prep()
    titles = {p.id: p.title for p in content.dsa.patterns}
    out = []
    for a in reversed(_drill_answers(user_id)):
        item = content.drills.get(a["item_id"])
        if a["correct"] or not item:
            continue
        out.append({"itemId": item.id, "prompt": item.prompt, "answeredOn": a["answered_on"],
                    "chose": titles.get(a["chosen"], a["chosen"]), "pattern": titles[item.pattern], "why": item.why,
                    "primerId": content.primers.get(item.pattern)})
        if len(out) >= limit:
            break
    return out


# ---------- mock interviews ----------

MOCK_NOTE_MAX = 4000


def mock_confidence(avg: float) -> Confidence:
    """Average rubric level (1 strong no .. 4 strong yes): 3.5+ solid, 2.75+ ok, else shaky."""
    return "solid" if avg >= 3.5 else "ok" if avg >= 2.75 else "shaky"


def pick_problem(user_id: str, up_to_week: int, taken: set[str], rng: random.Random,
                 patterns: list[str] | None = None, difficulty: str = "medium",
                 planned: set[str] | None = None) -> str | None:
    """A problem the learner has not attempted, and that ``planned`` (their own plan) does not use, when there is one."""
    content = get_prep()
    attempted = {a["problem_id"] for a in _attempts(user_id)} | taken
    allowed = set(patterns) if patterns is not None else {p.id for p in content.dsa.patterns if p.week <= up_to_week}
    pool = [pr.id for p in content.dsa.patterns if p.id in allowed for pr in p.problems if pr.difficulty == difficulty]
    fresh = [x for x in pool if x not in attempted]
    choice = [x for x in fresh if x not in (planned or set())] or fresh or [x for x in pool if x not in taken] or pool
    return rng.choice(choice) if choice else None


def _mock_json(row: dict[str, Any], owner: bool) -> dict[str, Any]:
    content = get_prep()
    m = content.mocks[row["mock_id"]]
    picks = json.loads(row["picks"])
    self_scores = json.loads(row["self_scores"]) if row["self_scores"] else {}
    peer_scores = json.loads(row["peer_scores"]) if row["peer_scores"] else {}
    answers = json.loads(row["answers"]) if row.get("answers") else {}
    rubrics = content.mock_set.rubrics if content.mock_set else {}
    rounds = []
    for r in m.rounds:
        guide = content.mock_guide(m.id, r)
        scored = r.id in (self_scores if owner else peer_scores)
        rounds.append({"id": r.id, "kind": r.kind, "minutes": r.minutes, "prompt": r.prompt,
                       # The pattern's name stays hidden until the round is scored.
                       "problem": content.problem_json(picks[r.id], hide_pattern=not scored)
                       if picks.get(r.id) in content.problems else None,
                       "parts": writeup_parts() if r.kind == "hld" else None, "answer": answers.get(r.id),
                       "rubric": [d.model_dump() for d in rubrics.get(r.kind, [])],
                       # The interviewer has the guide from the start; the learner gets it after scoring.
                       "guide": guide.json() if guide and (scored or not owner) else None,
                       "self": self_scores.get(r.id) if owner else None, "peer": peer_scores.get(r.id)})
    out = {"id": row["id"], "mockId": m.id, "title": m.title, "summary": m.summary, "week": m.week,
           "startedOn": row["started_on"], "finished": bool(row["finished_at"]), "rounds": rounds,
           "reviewer": peer_scores.get("_reviewer")}
    if owner:
        out["shareToken"] = row["share_token"]
        out["score"] = mock_score(row)
    return out


def writeup_parts() -> list[dict[str, Any]]:
    return [{"id": pid, "title": title, "minutes": minutes, "ask": ask} for pid, title, minutes, ask in WRITEUP_PARTS]


def clean_answer(answer: dict[str, Any], design: bool) -> dict[str, Any]:
    """A written answer as it is stored: code or text, or the six design parts, and the seconds on its clock."""
    out: dict[str, Any] = {"seconds": max(0, int(answer.get("seconds") or 0))}
    if design:
        parts = answer.get("parts") or {}
        if set(parts) - set(PART_IDS):
            raise DrillError(400, "Answers must use the six design parts")
        out["parts"] = parts
        size = sum(len(v) for v in parts.values())
    else:
        out["text"] = answer.get("text") or ""
        size = len(out["text"])
    if size > WRITEUP_MAX_CHARS:
        raise DrillError(413, "This answer is too long")
    return out


def save_mock_answer(user_id: str, run_id: str, round_id: str, answer: dict[str, Any]) -> None:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM prep_mocks WHERE id = ? AND user_id = ?", (run_id, user_id)).fetchone()
        if not row:
            raise DrillError(404, "Unknown mock")
        r = _round(row["mock_id"], round_id)
        current = json.loads(row["answers"]) if row["answers"] else {}
        current[round_id] = clean_answer(answer, r.kind == "hld")
        conn.execute("UPDATE prep_mocks SET answers = ?, updated_at = ? WHERE id = ?",
                     (json.dumps(current), utc_now_iso(), run_id))


def mock_score(row: dict[str, Any]) -> dict[str, Any]:
    """Average level per source; the peer's view counts when there is one."""
    def avg(scores: dict[str, Any]) -> float | None:
        vals = [v for k, r in scores.items() if not k.startswith("_") for d, v in r.get("scores", {}).items()]
        return round(sum(vals) / len(vals), 2) if vals else None
    s = avg(json.loads(row["self_scores"]) if row["self_scores"] else {})
    p = avg(json.loads(row["peer_scores"]) if row["peer_scores"] else {})
    used = p if p is not None else s
    return {"self": s, "peer": p, "confidence": mock_confidence(used) if used is not None else None}


def start_mock(user_id: str, mock_id: str, rng: random.Random | None = None, now: datetime | None = None) -> dict[str, Any]:
    content = get_prep()
    rng = rng or random.Random()
    m = content.mocks[mock_id]
    # The DSA pool follows the learner's own plan: patterns reached by the mock's day (or today, if later or if
    # the timeline leaves this mock out). Without a plan, the syllabus week in mocks.yaml decides.
    plan = get_plan(user_id)
    patterns = None
    if plan:
        today = user_today(user_id, now)
        task = content.mock_tasks.get(mock_id)
        on = item_date(plan, task) if task else None
        patterns = patterns_met(plan, max(on or today, today), at_least=MIN_DRILL_PATTERNS)
    picks: dict[str, str] = {}
    for r in m.rounds:
        if r.kind == "dsa" and r.problems_up_to_week:
            pick = pick_problem(user_id, r.problems_up_to_week, set(picks.values()), rng, patterns,
                                planned=set(schedule.for_plan(plan).item_week) if plan else None)
            if pick:
                picks[r.id] = pick
    rid = uuid.uuid4().hex
    stamp = utc_now_iso()
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO prep_mocks (id, user_id, mock_id, share_token, picks, self_scores, peer_scores, started_on,"
            " finished_at, created_at, updated_at) VALUES (?, ?, ?, ?, ?, NULL, NULL, ?, NULL, ?, ?)",
            (rid, user_id, mock_id, secrets.token_urlsafe(24), json.dumps(picks), user_today(user_id, now).isoformat(),
             stamp, stamp),
        )
    return get_mock_run(user_id, rid)  # type: ignore[return-value]


def mock_runs(user_id: str, mock_id: str) -> list[dict[str, Any]]:
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM prep_mocks WHERE user_id = ? AND mock_id = ? ORDER BY created_at DESC",
                            (user_id, mock_id)).fetchall()
    return [{"id": r["id"], "startedOn": r["started_on"], "finished": bool(r["finished_at"]), "score": mock_score(dict(r))}
            for r in rows]


def get_mock_run(user_id: str, run_id: str) -> dict[str, Any] | None:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM prep_mocks WHERE id = ? AND user_id = ?", (run_id, user_id)).fetchone()
    return _mock_json(dict(row), owner=True) if row else None


def _validate_scores(kind: str, scores: dict[str, int]) -> None:
    content = get_prep()
    dims = {d.id for d in (content.mock_set.rubrics.get(kind, []) if content.mock_set else [])}  # type: ignore[call-overload]
    if set(scores) != dims:
        raise DrillError(400, f"Score every dimension: {', '.join(sorted(dims))}")
    if any(not isinstance(v, int) or v < 1 or v > 4 for v in scores.values()):
        raise DrillError(400, "Scores run from 1 to 4")


def _round(mock_id: str, round_id: str) -> Any:
    m = get_prep().mocks[mock_id]
    r = next((r for r in m.rounds if r.id == round_id), None)
    if not r:
        raise DrillError(404, "Unknown round")
    return r


def _sync_mock_task(user_id: str, row: dict[str, Any], now: datetime | None) -> None:
    content = get_prep()
    task_id = content.mock_tasks.get(row["mock_id"])
    conf = mock_score(row)["confidence"]
    if task_id and row["finished_at"] and conf:
        set_task(user_id, task_id, True, conf, "Mock interview", now)


def score_mock_round(user_id: str, run_id: str, round_id: str, scores: dict[str, int], note: str | None,
                     now: datetime | None = None) -> dict[str, Any]:
    content = get_prep()
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM prep_mocks WHERE id = ? AND user_id = ?", (run_id, user_id)).fetchone()
        if not row:
            raise DrillError(404, "Unknown mock")
        r = _round(row["mock_id"], round_id)
        _validate_scores(r.kind, scores)
        current = json.loads(row["self_scores"]) if row["self_scores"] else {}
        current[round_id] = {"scores": scores, "note": note}
        rounds = {x.id for x in content.mocks[row["mock_id"]].rounds}
        finished = row["finished_at"] or (utc_now_iso() if rounds <= set(current) else None)
        conn.execute("UPDATE prep_mocks SET self_scores = ?, finished_at = ?, updated_at = ? WHERE id = ?",
                     (json.dumps(current), finished, utc_now_iso(), run_id))
        fresh = dict(conn.execute("SELECT * FROM prep_mocks WHERE id = ?", (run_id,)).fetchone())
    _sync_mock_task(user_id, fresh, now)
    return _mock_json(fresh, owner=True)


def mock_for_reviewer(token: str) -> dict[str, Any] | None:
    with get_conn() as conn:
        row = conn.execute("SELECT m.*, u.display_name AS learner FROM prep_mocks m JOIN users u ON u.id = m.user_id"
                           " WHERE m.share_token = ?", (token,)).fetchone()
    if not row:
        return None
    out = _mock_json(dict(row), owner=False)
    out["learner"] = row["learner"]
    del out["id"]
    return out


def score_mock_as_reviewer(token: str, reviewer: str, round_id: str, scores: dict[str, int], note: str | None,
                           now: datetime | None = None) -> dict[str, Any]:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM prep_mocks WHERE share_token = ?", (token,)).fetchone()
        if not row:
            raise DrillError(404, "This review link does not exist")
        r = _round(row["mock_id"], round_id)
        _validate_scores(r.kind, scores)
        current = json.loads(row["peer_scores"]) if row["peer_scores"] else {}
        current[round_id] = {"scores": scores, "note": note}
        current["_reviewer"] = reviewer
        conn.execute("UPDATE prep_mocks SET peer_scores = ?, updated_at = ? WHERE id = ?",
                     (json.dumps(current), utc_now_iso(), row["id"]))
        fresh = dict(conn.execute("SELECT * FROM prep_mocks WHERE id = ?", (row["id"],)).fetchone())
    _sync_mock_task(fresh["user_id"], fresh, now)
    return mock_for_reviewer(token)  # type: ignore[return-value]


# --- judged lesson exercises -------------------------------------------------------------------

def exercise_attempts(user_id: str, guide_id: str) -> dict[str, dict[str, Any]]:
    """Per exercise key and stage: the latest Submit (with its code) and whether any Submit passed."""
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM prep_exercise_attempts WHERE user_id = ? AND guide_id = ? ORDER BY created_at, id",
            (user_id, guide_id),
        ).fetchall()
    out: dict[str, dict[str, Any]] = {}
    for r in rows:
        r = dict(r)
        stage = out.setdefault(r["exercise_key"], {}).setdefault(r["stage"], {"attempts": 0, "everPassed": False,
                                                                             "passedCode": None})
        stage["attempts"] += 1
        stage["latest"] = {"code": r["code"], "passed": bool(r["passed"]), "testsPassed": r["tests_passed"],
                           "testsTotal": r["tests_total"], "findings": json.loads(r["findings"]),
                           "sawAnswer": bool(r["saw_answer"]), "at": r["created_at"]}
        if r["passed"]:
            stage["everPassed"] = True
            stage["passedCode"] = r["code"]
            stage["passedWithAnswer"] = bool(r["saw_answer"])
    return out


def log_exercise_attempt(user_id: str, guide_id: str, key: str, stage: str, language: str, code: str, passed: bool,
                         tests_passed: int, tests_total: int, findings: list[dict[str, Any]], saw_answer: bool) -> dict[str, Any]:
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO prep_exercise_attempts (id, user_id, guide_id, exercise_key, stage, language, code, passed,"
            " tests_passed, tests_total, findings, saw_answer, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (uuid.uuid4().hex, user_id, guide_id, key, stage, language, code, 1 if passed else 0, tests_passed,
             tests_total, json.dumps(findings), 1 if saw_answer else 0, utc_now_iso()),
        )
    return exercise_attempts(user_id, guide_id).get(key, {})
