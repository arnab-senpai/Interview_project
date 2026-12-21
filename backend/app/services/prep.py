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
import secrets
import math
import uuid
from datetime import date, datetime, timedelta
from typing import Any, Literal

from backend.app.content.prep import PrepContent, get_prep
from backend.app.db.database import get_conn, user_today, utc_now_iso

Result = Literal["clean", "hint", "solution", "failed"]
Confidence = Literal["shaky", "ok", "solid"]

PLAN_WEEKS = 12  # stages of the plan ("week 1".."week 12"); on the calendar each may be shorter or longer
MAX_STAGE_DAYS = 14  # with time to spare a stage stretches up to two calendar weeks
MIN_PLAN_DAYS = 28  # an interview sooner than four weeks out is too close to plan for
RESOLVE_OVERHEAD = 1.15  # re-solves add about 15% on top of new work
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


def stage_minutes(content: PrepContent, targets: dict[int, int] | None = None) -> dict[int, float]:
    """Minutes each stage of the plan needs: its tasks, its new problems, and re-solves on top."""
    out = {}
    for w in content.plan.weeks:
        goal = targets[w.week] if targets else w.dsa_target
        out[w.week] = (sum(t.minutes for t in w.tasks) + goal * NEW_PROBLEM_MINUTES) * RESOLVE_OVERHEAD
    return out


def layout(start: date, hours: float, interview: date | None, content: PrepContent | None = None) -> dict[str, Any]:
    """Fit the 12 stages to the learner's hours and, when given, their interview date.

    - Enough hours: 12 calendar weeks, the designed pace.
    - Fewer hours: the plan stretches (each stage up to two weeks) until the work fits the hours.
    - An interview date sooner than that: the plan squeezes into the days left; if the hours still do not
      cover it, stretch problems in the mixed weeks are dropped (latest first) and the cut is reported.
    Core problems and tasks are never dropped: when they alone do not fit, ``fits`` is false and
    ``hoursNeeded`` says how many hours a week would."""
    content = content or get_prep()
    base_targets = {w.week: w.dsa_target for w in content.plan.weeks}
    need = sum(stage_minutes(content).values())
    per_week = max(1.0, hours) * 60
    days = 7 * min(PLAN_WEEKS * MAX_STAGE_DAYS // 7, max(PLAN_WEEKS, math.ceil(need / per_week)))
    targets = dict(base_targets)
    cut = 0
    if interview is not None:
        available = (interview - start).days  # the interview day itself is not a study day
        if available < days:
            days = max(MIN_PLAN_DAYS, available)
            capacity = days / 7 * per_week
            over = need - capacity
            saves = NEW_PROBLEM_MINUTES * RESOLVE_OVERHEAD
            for w in sorted((w for w in content.plan.weeks if w.mixed), key=lambda w: -w.week):
                while over > 0 and targets[w.week] > 0:
                    targets[w.week] -= 1
                    cut += 1
                    over -= saves
    need_after = sum(stage_minutes(content, targets).values())
    hours_needed = math.ceil(need_after / (days / 7) / 60)
    return {"totalDays": days, "weeks": round(days / 7, 1), "dsaTargets": targets, "problemsCut": cut,
            "hoursNeeded": hours_needed, "fits": hours_needed <= hours + 0.01}


def get_plan(user_id: str, now: datetime | None = None) -> dict[str, Any] | None:
    """The learner's plan. While paused, dates are shown as if the plan resumed today, so the week does not move."""
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM prep_plans WHERE user_id = ?", (user_id,)).fetchone()
    if not row:
        return None
    paused_on = row["paused_on"]
    shift = _paused_weeks(paused_on, user_today(user_id, now))
    start = date.fromisoformat(row["start_date"]) + timedelta(weeks=shift)
    interview = date.fromisoformat(row["interview_date"]) if row["interview_date"] else None
    # A break pushes the start later, but the interview stays put: the plan squeezes, as it would for a later start.
    fit = layout(start, row["hours_per_week"], interview)
    return {"planId": row["plan_id"], "startDate": start.isoformat(),
            "endDate": (start + timedelta(days=fit["totalDays"] - 1)).isoformat(),
            "hoursPerWeek": row["hours_per_week"], "level": row["level"], "language": row["language"], "pausedOn": paused_on,
            "interviewDate": row["interview_date"], **fit}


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


def replan(user_id: str, now: datetime | None = None) -> dict[str, Any]:
    """Catch up by moving the plan: the earliest week with unfinished work becomes this week.

    Finished work is kept. Returns the plan and how many weeks it moved (0 when nothing is behind)."""
    content = get_prep()
    plan = get_plan(user_id, now)
    assert plan is not None
    today = user_today(user_id, now)
    current = week_number(plan, today)
    if current < 1 or current > PLAN_WEEKS:
        return {"plan": plan, "movedWeeks": 0, "week": current}
    done = _tasks_done(user_id)
    tried = {a["problem_id"] for a in _attempts(user_id)}
    first = current
    for n in range(1, current):
        w = content.weeks[n]
        solved = sum(1 for pid in _week_problem_pool(content, n) if pid in tried)
        if any(t.id not in done for t in w.tasks) or solved < target(plan, n):
            first = n
            break
    moved = current - first
    if moved:
        start = _monday(today) - timedelta(days=(first - 1) * _total_days(plan) // PLAN_WEEKS)
        with get_conn() as conn:
            conn.execute("UPDATE prep_plans SET start_date = ?, updated_at = ? WHERE user_id = ?",
                         (start.isoformat(), utc_now_iso(), user_id))
        plan = get_plan(user_id, now)
        assert plan is not None
    return {"plan": plan, "movedWeeks": moved, "week": first}


_KEEP: Any = object()


def save_plan(user_id: str, start: date | None, hours: float | None, level: str | None, language: str | None,
              now: datetime | None = None, interview: date | None | Any = _KEEP) -> dict[str, Any]:
    """Create or change the plan. ``interview`` left out keeps the saved date; None clears it."""
    content = get_prep()
    d = content.plan.defaults
    current = get_plan(user_id)
    if start is None:
        start = date.fromisoformat(current["startDate"]) if current else next_monday(user_today(user_id, now))
    start = start - timedelta(days=start.weekday())  # weeks run Monday to Sunday
    hours = hours if hours is not None else (current["hoursPerWeek"] if current else d.hours_per_week)
    level = level or (current["level"] if current else d.level)
    language = language or (current["language"] if current else d.language)
    if interview is _KEEP:
        interview = date.fromisoformat(current["interviewDate"]) if current and current.get("interviewDate") else None
    stamp = utc_now_iso()
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO prep_plans (user_id, plan_id, start_date, hours_per_week, level, language, created_at, updated_at)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?) ON CONFLICT(user_id) DO UPDATE SET start_date = excluded.start_date,"
            " hours_per_week = excluded.hours_per_week, level = excluded.level, language = excluded.language,"
            " updated_at = excluded.updated_at",
            (user_id, content.plan.id, start.isoformat(), hours, level, language, stamp, stamp),
        )
        conn.execute("UPDATE prep_plans SET interview_date = ? WHERE user_id = ?",
                     (interview.isoformat() if interview else None, user_id))
        # Setting up the plan is the onboarding now: never send this learner to the old questions.
        conn.execute("UPDATE users SET onboarded_at = COALESCE(onboarded_at, ?) WHERE id = ?", (stamp, user_id))
    plan = get_plan(user_id)
    assert plan is not None
    return plan


def _total_days(plan: dict[str, Any]) -> int:
    return int(plan.get("totalDays") or 7 * PLAN_WEEKS)


def week_dates(plan: dict[str, Any], n: int) -> tuple[date, date]:
    """Calendar days of stage n: the plan's days split evenly over its 12 stages (7 each at the designed pace)."""
    start = date.fromisoformat(plan["startDate"])
    total = _total_days(plan)
    a = start + timedelta(days=(n - 1) * total // PLAN_WEEKS)
    b = start + timedelta(days=n * total // PLAN_WEEKS - 1)
    return a, b


def week_number(plan: dict[str, Any], day: date) -> int:
    """1-based stage of the plan that holds ``day``; 0 before the start, 13 after the end."""
    start = date.fromisoformat(plan["startDate"])
    if day < start:
        return 0
    offset = (day - start).days
    total = _total_days(plan)
    if offset >= total:
        return PLAN_WEEKS + 1
    n = 1
    while n < PLAN_WEEKS and offset >= n * total // PLAN_WEEKS:
        n += 1
    return n


def target(plan: dict[str, Any], n: int) -> int:
    """Stage n's new-problem target after any trimming for the interview date."""
    targets = plan.get("dsaTargets") or {}
    return int(targets[n]) if n in targets else get_prep().weeks[n].dsa_target


def day_minutes(plan: dict[str, Any], day: date, content: PrepContent) -> int:
    """15 h a week = 2 h on each weekday and 2.5 h on each weekend day; other totals scale the same way."""
    share = content.plan.defaults.weekend_share
    unit = plan["hoursPerWeek"] * 60 / (5 * 2 + 2 * share)
    return round(unit * (share if day.weekday() >= 5 else 2))


# ---------- days of a week ----------

DAYS_PER_WEEK = 7
WEEKDAY_SHORT = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def day_ranges(plan: dict[str, Any], n: int) -> list[tuple[date, date]]:
    """Calendar days of each of stage n's 7 days. At the designed pace day k is one date; a stretched stage
    spreads the 7 days over its longer span, so a day may cover two dates."""
    a, b = week_dates(plan, n)
    span = (b - a).days + 1
    out = []
    for k in range(DAYS_PER_WEEK):
        lo = k * span // DAYS_PER_WEEK
        hi = max(lo, (k + 1) * span // DAYS_PER_WEEK - 1)
        out.append((a + timedelta(days=lo), a + timedelta(days=hi)))
    return out


def day_number(plan: dict[str, Any], n: int, day: date) -> int:
    """1-based day of stage n that holds ``day`` (clamped to 1..7)."""
    for k, (lo, hi) in enumerate(day_ranges(plan, n), start=1):
        if lo <= day <= hi:
            return k
    return 1 if day < day_ranges(plan, n)[0][0] else DAYS_PER_WEEK


def week_days(plan: dict[str, Any] | None, n: int, content: PrepContent) -> list[dict[str, Any]]:
    """Stage n's days as plain dicts. When an interview date trims the week's target, problems drop from the end
    of the week's day order, so the hardest, least essential ones go first."""
    days = content.days(n)
    goal = target(plan, n) if plan else content.weeks[n].dsa_target
    keep = goal
    out = []
    for d in days:
        probs = []
        for pid in d.problems:
            if keep > 0:
                probs.append(pid)
                keep -= 1
        out.append({"day": d.day, "title": d.title, "level": d.level, "note": d.note, "catchUp": d.catch_up,
                    "tasks": list(d.tasks), "problems": probs})
    return out


def _item_json(content: PrepContent, kind: str, iid: str, status: dict[str, dict[str, Any]],
               done: dict[str, dict[str, Any]]) -> dict[str, Any]:
    if kind == "task":
        d = done.get(iid)
        return {"type": "task", **content.task_json(iid), "done": bool(d), "doneOn": d["done_on"] if d else None,
                "confidence": d["confidence"] if d else None}
    return {"type": "problem", **content.problem_json(iid), **status.get(iid, {}), "done": iid in status}


def _day_label(lo: date, hi: date, k: int) -> str:
    return WEEKDAY_SHORT[lo.weekday()] if lo == hi else f"Day {k}"


def days_view(plan: dict[str, Any], n: int, today: date, content: PrepContent, status: dict[str, dict[str, Any]],
              done: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    """Each day of stage n with its items and a state the page can show without judging:

    done (every item done), today, behind (a past day with work left: it carries over, nothing is lost),
    upcoming, or catchup (the week's catch-up day when it is not today)."""
    out = []
    ranges = day_ranges(plan, n)
    for d in week_days(plan, n, content):
        lo, hi = ranges[d["day"] - 1]
        items = [_item_json(content, "task", t, status, done) for t in d["tasks"] if t in content.tasks] + \
                [_item_json(content, "problem", p, status, done) for p in d["problems"] if p in content.problems]
        left = sum(1 for i in items if not i["done"])
        minutes = sum(i["minutes"] for i in items if i["type"] == "task") + NEW_PROBLEM_MINUTES * \
            sum(1 for i in items if i["type"] == "problem")
        if lo <= today <= hi:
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
                    "state": state, "minutes": minutes, "total": len(items), "left": left, "items": items})
    return out


def week_progress(user_id: str, plan: dict[str, Any], content: PrepContent | None = None) -> dict[int, dict[str, int]]:
    """Per stage: items on its days (tasks and new problems) and how many are done, for the week tiles."""
    content = content or get_prep()
    done = _tasks_done(user_id)
    tried = {a["problem_id"] for a in _attempts(user_id)}
    out = {}
    for w in content.plan.weeks:
        days = week_days(plan, w.week, content)
        tasks = [t for d in days for t in d["tasks"]]
        probs = [p for d in days for p in d["problems"]]
        out[w.week] = {"done": sum(1 for t in tasks if t in done) + sum(1 for p in probs if p in tried),
                       "total": len(tasks) + len(probs)}
    return out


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
    return {"problemId": problem_id, "kind": "new" if first else "resolve", "result": result, "nextDueOn": due,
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


def _week_problem_pool(content: PrepContent, n: int) -> list[str]:
    """Problems that count toward week n's target, in the order to do them."""
    return content.week_pool(n)


def _new_in_range(attempts: list[dict[str, Any]], a: date, b: date) -> int:
    return sum(1 for x in attempts if x["kind"] == "new" and a.isoformat() <= x["attempted_on"] <= b.isoformat())


def readiness(user_id: str, plan: dict[str, Any], today: date, content: PrepContent | None = None) -> dict[str, Any]:
    """Per track: coverage of the whole plan x quality of recent work, plus pace against the plan so far."""
    content = content or get_prep()
    attempts = _attempts(user_id)
    done = _tasks_done(user_id)
    wk = week_number(plan, today)

    total_dsa = sum(target(plan, w.week) for w in content.plan.weeks)
    attempted = {a["problem_id"] for a in attempts}
    recent = attempts[-QUALITY_WINDOW:]
    dsa_quality = sum(RESULT_SCORE[a["result"]] for a in recent) / len(recent) if recent else None
    dsa_cov = min(1.0, len(attempted) / total_dsa) if total_dsa else 0.0
    expected_dsa = 0.0
    for w in content.plan.weeks:
        if w.week < wk:
            expected_dsa += target(plan, w.week)
        elif w.week == wk:
            a, b = week_dates(plan, wk)
            expected_dsa += target(plan, w.week) * min(1.0, ((today - a).days + 1) / ((b - a).days + 1))
    tracks: dict[str, Any] = {
        "dsa": {"coverage": round(dsa_cov, 3), "quality": None if dsa_quality is None else round(dsa_quality, 3),
                "readiness": round(100 * dsa_cov * (dsa_quality if dsa_quality is not None else 0)),
                "done": len(attempted), "total": total_dsa, "expectedByNow": math.floor(expected_dsa),
                "behind": max(0, math.floor(expected_dsa) - len(attempted))},
    }
    for track in ("lld", "hld"):
        tasks = [(w.week, t) for w in content.plan.weeks for t in w.tasks if t.track == track]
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
    w = content.weeks[n]
    a, b = week_dates(plan, n)
    attempts = _attempts(user_id)
    status = _problem_status(content, attempts, _resolves(user_id), today)
    done = _tasks_done(user_id)
    patterns = []
    for p in content.dsa.patterns:
        if p.week != n:
            continue
        patterns.append({"id": p.id, "title": p.title, "signal": p.signal, "primerId": content.primers.get(p.id),
                         "problems": [{**content.problem_json(pr.id), **status.get(pr.id, {})} for pr in p.problems]})
    tasks = []
    for t in w.tasks:
        d = done.get(t.id)
        tasks.append({**content.task_json(t.id), "done": bool(d), "doneOn": d["done_on"] if d else None,
                      "confidence": d["confidence"] if d else None})
    return {
        "week": n, "phase": w.phase, "focus": w.focus, "startDate": a.isoformat(), "endDate": b.isoformat(),
        "mixed": w.mixed,
        "dsa": {"target": target(plan, n), "done": _new_in_range(attempts, a, b), "patterns": patterns,
                "pool": [] if not w.mixed else [{**content.problem_json(pid), **status.get(pid, {})}
                                                for pid in _week_problem_pool(content, n)]},
        "tasks": tasks,
        "isCurrent": week_number(plan, today) == n,
        "curated": content.is_curated(n),
        "days": days_view(plan, n, today, content, status, done),
        "extras": [] if w.mixed else [{**content.problem_json(pr.id), **status.get(pr.id, {})}
                                      for p in content.dsa.patterns if p.week == n for pr in p.problems
                                      if pr.tier == "stretch"],
    }


def all_tasks(user_id: str, track: str | None = None) -> list[dict[str, Any]]:
    """Every plan task in week order, with this learner's done state (for the Library's HLD list)."""
    content = get_prep()
    done = _tasks_done(user_id)
    out = []
    for w in content.plan.weeks:
        for t in w.tasks:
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


def plan_today(user_id: str, plan: dict[str, Any], now: datetime | None = None) -> dict[str, Any]:
    """Today's work: re-solves first, then this day's tasks and problems from the week's day split, then anything
    earlier days left undone, as far as today's time allows.

    The catch-up day has nothing new: it gathers this week's and earlier weeks' leftovers."""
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
    if wk > PLAN_WEEKS:
        return {**base, "state": "finished", "cards": [], "isBuffer": False}

    attempts = _attempts(user_id)
    resolves = _resolves(user_id)
    status = _problem_status(content, attempts, resolves, today)
    done = _tasks_done(user_id)
    left = budget
    cards: list[dict[str, Any]] = []

    due = sorted((r for r in resolves.values() if r["due_on"] and r["due_on"] <= today.isoformat() and not r["retired"]),
                 key=lambda r: (r["due_on"], r["problem_id"]))
    if due:
        cap = max(1, (budget // 4) // RESOLVE_MINUTES)
        pick = due[:cap]
        problems = [{**content.problem_json(r["problem_id"]), **status.get(r["problem_id"], {})}
                    for r in pick if r["problem_id"] in content.problems]
        if problems:
            mins = RESOLVE_MINUTES * len(problems)
            cards.append({"kind": "resolve", "title": f"Re-solve {len(problems)} problem{'s' if len(problems) != 1 else ''}",
                          "reason": f"{len(due)} due from earlier attempts; solve from a blank editor",
                          "minutes": mins, "problems": problems})
            left -= mins

    a, b = week_dates(plan, wk)
    w = content.weeks[wk]
    k = day_number(plan, wk, today)
    days = days_view(plan, wk, today, content, status, done)
    todays = days[k - 1]
    ranges = day_ranges(plan, wk)

    # Today's own items, then anything earlier this week left undone ("carried over", never "missed").
    # The catch-up day also gathers earlier weeks' leftovers.
    mine = [dict(i, why=None) for i in todays["items"] if not i["done"]]
    carried: list[dict[str, Any]] = []
    if todays["catchUp"]:  # oldest first: earlier weeks' material comes before what builds on it
        for n in range(1, wk):
            for d in days_view(plan, n, today, content, status, done):
                for i in d["items"]:
                    if not i["done"]:
                        carried.append(dict(i, why=f"Left over from week {n}"))
    for d in days[: k - 1]:
        for i in d["items"]:
            if not i["done"]:
                carried.append(dict(i, why=f"Carried over from {d['label']}"))

    def cost(i: dict[str, Any]) -> int:
        return NEW_PROBLEM_MINUTES if i["type"] == "problem" else int(i["minutes"])

    picked = list(mine)
    left -= sum(cost(i) for i in mine)
    shown_carried = 0
    for i in carried:
        # Fit carried work into what is left of today's time; always offer one item when today has nothing of its own.
        if cost(i) <= left + 10 or (not picked and shown_carried == 0):
            picked.append(i)
            left -= cost(i)
            shown_carried += 1

    problems = [i for i in picked if i["type"] == "problem"]
    tasks = [i for i in picked if i["type"] == "task"]
    label = todays["title"]
    if problems:
        mins = NEW_PROBLEM_MINUTES * len(problems)
        new_today = sum(1 for i in problems if not i["why"])
        cards.append({"kind": "dsa", "title": f"Solve {len(problems)} problem{'s' if len(problems) != 1 else ''}",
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

    backlog_problems = sum(1 for n in range(1, wk) for pid in _week_problem_pool(content, n)[: target(plan, n)]
                           if pid not in status)
    overdue = [t for n in range(1, wk) for t in content.weeks[n].tasks if t.id not in done]
    total_items = sum(d["total"] for d in days)
    return {**base, "state": "active", "isBuffer": bool(todays["catchUp"]), "cards": cards,
            "minutesLeft": max(0, left),
            "day": {"week": wk, "day": k, "label": todays["label"], "title": todays["title"], "level": todays["level"],
                    "note": todays["note"], "catchUp": todays["catchUp"], "startDate": ranges[k - 1][0].isoformat(),
                    "endDate": ranges[k - 1][1].isoformat(), "carried": len(carried), "carriedShown": shown_carried,
                    "ahead": ahead},
            "weekProgress": {"dsaDone": _new_in_range(attempts, a, b), "dsaTarget": target(plan, wk),
                             "tasksDone": sum(1 for t in w.tasks if t.id in done), "tasksTotal": len(w.tasks),
                             "itemsDone": total_items - sum(d["left"] for d in days), "itemsTotal": total_items,
                             "days": [{"day": d["day"], "label": d["label"], "state": d["state"], "left": d["left"],
                                       "total": d["total"], "catchUp": d["catchUp"]} for d in days]},
            "backlog": {"problems": backlog_problems, "tasks": len(overdue)}}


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


def start_drill(user_id: str, up_to_week: int, task_id: str | None, rng: random.Random | None = None) -> dict[str, Any]:
    """Pick up to 10 items: missed before unseen before answered right, each with the right pattern and 3 others from the same weeks."""
    content = get_prep()
    rng = rng or random.Random()
    titles = {p.id: p.title for p in content.dsa.patterns}
    eligible = [p.id for p in content.dsa.patterns if p.week <= up_to_week]
    others = [p.id for p in content.dsa.patterns if p.week > up_to_week]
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
    return {"id": sid, "upToWeek": up_to_week, "taskId": task_id, "items": [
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


def _pick_problem(user_id: str, up_to_week: int, taken: set[str], rng: random.Random) -> str | None:
    content = get_prep()
    attempted = {a["problem_id"] for a in _attempts(user_id)} | taken
    pool = [pr.id for p in content.dsa.patterns if p.week <= up_to_week for pr in p.problems if pr.difficulty == "medium"]
    fresh = [x for x in pool if x not in attempted]
    choice = fresh or [x for x in pool if x not in taken] or pool
    return rng.choice(choice) if choice else None


def _mock_json(row: dict[str, Any], owner: bool) -> dict[str, Any]:
    content = get_prep()
    m = content.mocks[row["mock_id"]]
    picks = json.loads(row["picks"])
    self_scores = json.loads(row["self_scores"]) if row["self_scores"] else {}
    peer_scores = json.loads(row["peer_scores"]) if row["peer_scores"] else {}
    rubrics = content.mock_set.rubrics if content.mock_set else {}
    rounds = []
    for r in m.rounds:
        rounds.append({"id": r.id, "kind": r.kind, "minutes": r.minutes, "prompt": r.prompt,
                       "problem": content.problem_json(picks[r.id]) if picks.get(r.id) in content.problems else None,
                       "rubric": [d.model_dump() for d in rubrics.get(r.kind, [])],
                       "self": self_scores.get(r.id) if owner else None, "peer": peer_scores.get(r.id)})
    out = {"id": row["id"], "mockId": m.id, "title": m.title, "summary": m.summary, "week": m.week,
           "startedOn": row["started_on"], "finished": bool(row["finished_at"]), "rounds": rounds,
           "reviewer": peer_scores.get("_reviewer")}
    if owner:
        out["shareToken"] = row["share_token"]
        out["score"] = mock_score(row)
    return out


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
    picks: dict[str, str] = {}
    for r in m.rounds:
        if r.kind == "dsa" and r.problems_up_to_week:
            pick = _pick_problem(user_id, r.problems_up_to_week, set(picks.values()), rng)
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
