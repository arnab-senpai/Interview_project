"""Falling behind without guilt: where the learner is against the suggested pace, and what the plan offers.

Nothing is ever overdue. The plan is an ordered list with a suggested pace; this module only measures the gap and
offers ways to close it:

- up to about 3 study days of work behind: nothing is said; Fridays and weekends absorb it
- more than about a week behind: one check-in, with three choices that each say what they change:
  push the finish (default), keep the finish and trim extras, or keep both and add a little time a day
  (offered only when that is at most 30% more). Dismissing it keeps everything, and it stays away for 2 weeks.
- 14 days or more without study (or back from a break): a welcome back with a 20-minute warm-up first
- every change from the check-in can be undone

Also the weekly rhythm (days studied this week against the learner's goal, and weeks in a row that met it), which
replaces a daily streak: a short day counts, and one missed week in any four does not break the run.
"""

from __future__ import annotations

import json
import math
import uuid
from datetime import date, datetime, timedelta
from typing import Any, Literal

from backend.app.content.prep import get_prep
from backend.app.db.database import get_conn, user_today, utc_now_iso
from backend.app.services import prep, schedule

QUIET_DAYS = 3  # study days of drift nobody mentions
CHECKIN_DAYS = 6  # study days of drift (about a week) before the check-in appears
CHECKIN_SNOOZE_DAYS = 14
WELCOME_BACK_DAYS = 14
MAX_ADD_TIME = 1.3
RATE_WINDOW_DAYS = 14
DEFAULT_STUDY_DAYS = 4
STUDY_WEEK_DAYS = 6  # study days in a plan week (Friday is catch-up)

Choice = Literal["push", "trim", "add_time"]


def _done_dates(user_id: str) -> dict[str, str]:
    """First day each plan item was done: a task ticked, or a problem first attempted."""
    out: dict[str, str] = {}
    for a in prep._attempts(user_id):
        out.setdefault(a["problem_id"], a["attempted_on"])
    for tid, t in prep._tasks_done(user_id).items():
        out[tid] = t["done_on"]
    return out


def last_active(user_id: str) -> date | None:
    """The last day with any study: a logged problem, a ticked task, or any activity the app records."""
    days: list[str] = list(_done_dates(user_id).values())
    with get_conn() as conn:
        row = conn.execute("SELECT MAX(activity_date) AS d FROM daily_activity WHERE user_id = ? AND total_actions > 0",
                           (user_id,)).fetchone()
    if row and row["d"]:
        days.append(row["d"])
    return date.fromisoformat(max(days)) if days else None


def _study_day_minutes(plan: dict[str, Any]) -> float:
    days = 4 + (2 if plan["weekendMinutes"] else 0)
    return (4 * plan["weekdayMinutes"] + 2 * plan["weekendMinutes"]) / days


def _row(user_id: str) -> dict[str, Any]:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM prep_plans WHERE user_id = ?", (user_id,)).fetchone()
    return dict(row) if row else {}


def _option(plan: dict[str, Any], kind: Choice, weeks: int, done: dict[str, str]) -> dict[str, Any] | None:
    """One check-in choice and what it changes, as the plan's new answers plus a preview of the result."""
    start = date.fromisoformat(plan["startDate"]) + timedelta(weeks=weeks)
    timeline = plan["timelineWeeks"]
    wd, we = plan["weekdayMinutes"], plan["weekendMinutes"]
    if kind == "push":
        new = {"startDate": start, "timelineWeeks": timeline, "weekdayMinutes": wd, "weekendMinutes": we}
    else:
        if timeline - weeks < schedule.MIN_WEEKS:
            return None
        new = {"startDate": start, "timelineWeeks": timeline - weeks, "weekdayMinutes": wd, "weekendMinutes": we}
        if kind == "add_time":
            factor = timeline / (timeline - weeks)
            if factor > MAX_ADD_TIME:
                return None
            new["weekdayMinutes"] = int(math.ceil(wd * factor / 15) * 15)
            new["weekendMinutes"] = int(math.ceil(we * factor / 15) * 15)
    content = get_prep()
    after = schedule.for_plan({**plan, **new, "startDate": start.isoformat()})
    before = schedule.for_plan(plan)
    before_kept = {i.id for i in before.kept}
    after_kept = {k.id for k in after.kept}
    dropped = [i for i in before.kept if i.id not in after_kept and i.id not in done]
    if kind == "add_time" and _option(plan, "trim", weeks, done)["dropsItems"] == 0:  # type: ignore[index]
        return None  # everything left already fits before the finish, so more time a day buys nothing
    per_day = after.need_minutes / max(1.0, after.budget_minutes)
    return {"choice": kind, "weeks": weeks, "endDate": after.end.isoformat(),
            "weekdayMinutes": new["weekdayMinutes"], "weekendMinutes": new["weekendMinutes"],
            "drops": schedule.summary(content, dropped), "dropsItems": len(dropped),
            # How full the days get, and whether even the must list fits: said plainly when nothing can be trimmed.
            "fits": after.fits, "dayMinutes": round(new["weekdayMinutes"] * per_day / 5) * 5,
            "adds": len([i for i in after.kept if i.id not in before_kept])}


def pace(user_id: str, plan: dict[str, Any], now: datetime | None = None) -> dict[str, Any]:
    """Where the learner is against the suggested pace, in plain words, and the check-in when it is due."""
    today = user_today(user_id, now)
    sched = schedule.for_plan(plan)
    done = _done_dates(user_id)
    dated = [(d.date, i) for w in sched.weeks for d in w.days for i in d.items]
    behind = [i for d, i in dated if d < today and i.id not in done]
    ahead = [i for d, i in dated if d > today and i.id in done]
    lag_minutes = sum(i.cost for i in behind)
    lag_days = lag_minutes / max(1.0, _study_day_minutes(plan))
    if lag_days <= QUIET_DAYS:
        state = "ahead" if len(ahead) >= 2 and not behind else "on_pace"
    elif lag_days <= CHECKIN_DAYS:
        state = "a_little_behind"
    else:
        state = "behind"

    # Projected finish from the last two weeks of real work (minutes of plan items finished per day).
    remaining = sum(i.cost for _, i in dated if i.id not in done)
    window_start = (today - timedelta(days=RATE_WINDOW_DAYS - 1)).isoformat()
    recent = sum(i.cost for _, i in dated if done.get(i.id, "") >= window_start)
    projected = None
    if remaining == 0:
        projected = today.isoformat()
    elif recent > 0:
        projected = (today + timedelta(days=math.ceil(remaining / (recent / RATE_WINDOW_DAYS)))).isoformat()

    out: dict[str, Any] = {"state": state, "lagDays": round(lag_days, 1), "lagItems": len(behind),
                           "aheadItems": len(ahead), "remainingMinutes": round(remaining),
                           "projectedFinish": projected, "endDate": sched.end.isoformat(), "checkin": None,
                           "lastChange": last_change(user_id)}
    if plan.get("pausedOn") or state != "behind":
        return out
    dismissed = _row(user_id).get("checkin_dismissed_on")
    if dismissed and (today - date.fromisoformat(dismissed)).days < CHECKIN_SNOOZE_DAYS:
        return out
    weeks = max(1, math.ceil(lag_days / STUDY_WEEK_DAYS))
    options = [o for o in (_option(plan, k, weeks, done) for k in ("push", "trim", "add_time")) if o]
    out["checkin"] = {"weeks": weeks, "newWeek": today.weekday() == 0, "options": options}
    return out


def welcome_back(user_id: str, plan: dict[str, Any], now: datetime | None = None) -> dict[str, Any] | None:
    """After 14 days or more without study (a break included): a short warm-up before anything new."""
    today = user_today(user_id, now)
    last = last_active(user_id)
    start = date.fromisoformat(plan["startDate"])
    if plan.get("pausedOn") or last is None or last < start - timedelta(days=7):
        return None
    away = (today - last).days
    if away < WELCOME_BACK_DAYS:
        return None
    content = get_prep()
    clean = [a for a in prep._attempts(user_id) if a["result"] == "clean" and a["problem_id"] in content.problems]
    # One problem they solved cleanly, easiest first: a win to start on, from a pattern they already know.
    rank = {"easy": 0, "medium": 1, "hard": 2}
    pick = min(clean, key=lambda a: (rank[content.problems[a["problem_id"]][1].difficulty], a["attempted_on"]),
               default=None)
    from backend.app.services import review

    _, due = review.due_items(user_id, limit=1)
    return {"daysAway": away, "lastActive": last.isoformat(), "reviewCards": min(10, due),
            "problem": content.problem_json(pick["problem_id"]) if pick else None, "minutes": 20}


# ---------- check-in choices, dismissal and undo ----------

def _answers(plan: dict[str, Any]) -> dict[str, Any]:
    return {k: plan[k] for k in ("startDate", "timelineWeeks", "weekdayMinutes", "weekendMinutes")}


def apply_checkin(user_id: str, choice: Choice, now: datetime | None = None) -> dict[str, Any]:
    plan = prep.get_plan(user_id, now)
    assert plan is not None
    p = pace(user_id, plan, now)
    if not p["checkin"]:
        raise ValueError("Nothing to adjust: the plan is on pace")
    option = next((o for o in p["checkin"]["options"] if o["choice"] == choice), None)
    if not option:
        raise ValueError("That choice is not offered for this plan")
    before = _answers(plan)
    start = date.fromisoformat(plan["startDate"]) + timedelta(weeks=option["weeks"])
    weeks = plan["timelineWeeks"] - (0 if choice == "push" else option["weeks"])
    with get_conn() as conn:
        conn.execute("INSERT INTO prep_plan_changes (id, user_id, kind, before_json, created_at) VALUES (?, ?, ?, ?, ?)",
                     (uuid.uuid4().hex, user_id, choice, json.dumps(before), utc_now_iso()))
    new = prep.save_plan(user_id, start=start, weeks=weeks, weekday=option["weekdayMinutes"],
                         weekend=option["weekendMinutes"], now=now)
    return {"plan": new, "change": last_change(user_id)}


def dismiss_checkin(user_id: str, now: datetime | None = None) -> None:
    with get_conn() as conn:
        conn.execute("UPDATE prep_plans SET checkin_dismissed_on = ? WHERE user_id = ?",
                     (user_today(user_id, now).isoformat(), user_id))


def last_change(user_id: str) -> dict[str, Any] | None:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM prep_plan_changes WHERE user_id = ? AND undone_at IS NULL"
                           " ORDER BY created_at DESC LIMIT 1", (user_id,)).fetchone()
    if not row:
        return None
    return {"id": row["id"], "kind": row["kind"], "createdAt": row["created_at"], "before": json.loads(row["before_json"])}


def undo_change(user_id: str, now: datetime | None = None) -> dict[str, Any]:
    change = last_change(user_id)
    if not change:
        raise ValueError("No plan change to undo")
    b = change["before"]
    with get_conn() as conn:
        conn.execute("UPDATE prep_plan_changes SET undone_at = ? WHERE id = ?", (utc_now_iso(), change["id"]))
    return prep.save_plan(user_id, start=date.fromisoformat(b["startDate"]), weeks=b["timelineWeeks"],
                          weekday=b["weekdayMinutes"], weekend=b["weekendMinutes"], now=now)


# ---------- weekly rhythm ----------

def study_days_goal(user_id: str) -> int:
    return int(_row(user_id).get("study_days") or DEFAULT_STUDY_DAYS)


def set_study_days(user_id: str, days: int) -> None:
    with get_conn() as conn:
        conn.execute("UPDATE prep_plans SET study_days = ? WHERE user_id = ?", (max(1, min(7, days)), user_id))


def rhythm(user_id: str, now: datetime | None = None) -> dict[str, Any]:
    """Days studied this week against the goal, and weeks in a row that met it. The current week counts once it
    meets the goal; until then the run is the weeks before it. One missed week in any four is forgiven."""
    today = user_today(user_id, now)
    goal = study_days_goal(user_id)
    with get_conn() as conn:
        rows = conn.execute("SELECT activity_date FROM daily_activity WHERE user_id = ? AND total_actions > 0",
                            (user_id,)).fetchall()
    days = {r["activity_date"] for r in rows} | set(_done_dates(user_id).values())
    by_week: dict[date, int] = {}
    for d in days:
        day = date.fromisoformat(d)
        monday = day - timedelta(days=day.weekday())
        by_week[monday] = by_week.get(monday, 0) + 1
    this_monday = today - timedelta(days=today.weekday())
    this_week = by_week.get(this_monday, 0)
    run = 1 if this_week >= goal else 0
    misses: list[int] = []  # positions (weeks back) of forgiven misses
    k = 1
    first = min(by_week) if by_week else this_monday
    while this_monday - timedelta(weeks=k) >= first:
        met = by_week.get(this_monday - timedelta(weeks=k), 0) >= goal
        if met:
            run += 1
        elif not any(k - m < 4 for m in misses) and run > 0:
            misses.append(k)  # forgiven: the run carries on through it
        else:
            break
        k += 1
    return {"goal": goal, "thisWeek": this_week, "weeksInARow": run, "metThisWeek": this_week >= goal}
