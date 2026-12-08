"""The 12-week prep loop: plan dates, today's work across tracks, the solve log, re-solves and readiness.

Everything reads three things: the plan content (content/prep/*.yaml), the learner's plan row
(start date, hours a week) and what they logged (prep_attempts, prep_tasks).

Re-solve rule (prep_resolves):
- failed, or needed the solution: back tomorrow, clean streak reset
- solved with a hint: back in 3 days, clean streak reset
- solved clean on the first attempt: back once in 14 days
- a clean re-solve: back in 7 days; the second clean in a row retires the problem
"""

from __future__ import annotations

import json
import math
import uuid
from datetime import date, datetime, timedelta
from typing import Any, Literal

from backend.app.content.prep import PrepContent, get_prep
from backend.app.db.database import get_conn, user_today, utc_now_iso

Result = Literal["clean", "hint", "solution", "failed"]
Confidence = Literal["shaky", "ok", "solid"]

PLAN_WEEKS = 12
NEW_PROBLEM_MINUTES = 25
RESOLVE_MINUTES = 15
RESULT_SCORE = {"clean": 1.0, "hint": 0.6, "solution": 0.2, "failed": 0.0}
CONFIDENCE_SCORE = {"solid": 1.0, "ok": 0.7, "shaky": 0.4}
PRACTICE_KINDS = {"problem", "design", "mock", "check", "drill"}
QUALITY_WINDOW = 20


# ---------- the plan row ----------

def next_monday(day: date) -> date:
    return day + timedelta(days=(7 - day.weekday()) % 7)


def get_plan(user_id: str) -> dict[str, Any] | None:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM prep_plans WHERE user_id = ?", (user_id,)).fetchone()
    if not row:
        return None
    start = date.fromisoformat(row["start_date"])
    return {"planId": row["plan_id"], "startDate": row["start_date"], "endDate": (start + timedelta(days=7 * PLAN_WEEKS - 1)).isoformat(),
            "hoursPerWeek": row["hours_per_week"], "level": row["level"], "language": row["language"]}


def save_plan(user_id: str, start: date | None, hours: float | None, level: str | None, language: str | None,
              now: datetime | None = None) -> dict[str, Any]:
    content = get_prep()
    d = content.plan.defaults
    current = get_plan(user_id)
    if start is None:
        start = date.fromisoformat(current["startDate"]) if current else next_monday(user_today(user_id, now))
    start = start - timedelta(days=start.weekday())  # weeks run Monday to Sunday
    hours = hours if hours is not None else (current["hoursPerWeek"] if current else d.hours_per_week)
    level = level or (current["level"] if current else d.level)
    language = language or (current["language"] if current else d.language)
    stamp = utc_now_iso()
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO prep_plans (user_id, plan_id, start_date, hours_per_week, level, language, created_at, updated_at)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?) ON CONFLICT(user_id) DO UPDATE SET start_date = excluded.start_date,"
            " hours_per_week = excluded.hours_per_week, level = excluded.level, language = excluded.language,"
            " updated_at = excluded.updated_at",
            (user_id, content.plan.id, start.isoformat(), hours, level, language, stamp, stamp),
        )
    plan = get_plan(user_id)
    assert plan is not None
    return plan


def week_number(plan: dict[str, Any], day: date) -> int:
    """1-based week of the plan that holds ``day``; 0 before the start, 13 after the end."""
    start = date.fromisoformat(plan["startDate"])
    if day < start:
        return 0
    return min(PLAN_WEEKS + 1, (day - start).days // 7 + 1)


def week_dates(plan: dict[str, Any], n: int) -> tuple[date, date]:
    start = date.fromisoformat(plan["startDate"]) + timedelta(days=7 * (n - 1))
    return start, start + timedelta(days=6)


def day_minutes(plan: dict[str, Any], day: date, content: PrepContent) -> int:
    """15 h a week = 2 h on each weekday and 2.5 h on each weekend day; other totals scale the same way."""
    share = content.plan.defaults.weekend_share
    unit = plan["hoursPerWeek"] * 60 / (5 * 2 + 2 * share)
    return round(unit * (share if day.weekday() >= 5 else 2))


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


def next_resolve(result: Result, first: bool, streak: int) -> tuple[int | None, int]:
    """(days until the next re-solve or None when retired, new clean streak)."""
    if result in ("failed", "solution"):
        return 1, 0
    if result == "hint":
        return 3, 0
    if first:
        return 14, 1
    streak += 1
    return (None, streak) if streak >= 2 else (7, streak)


def log_attempt(user_id: str, problem_id: str, minutes: int, result: Result, mistake: str | None, note: str | None,
                now: datetime | None = None) -> dict[str, Any]:
    today = user_today(user_id, now)
    prior = [a for a in _attempts(user_id) if a["problem_id"] == problem_id]
    first = not prior
    state = _resolves(user_id).get(problem_id)
    days, streak = next_resolve(result, first, state["clean_streak"] if state else 0)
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
    return {"problemId": problem_id, "kind": "new" if first else "resolve", "result": result, "nextDueOn": due,
            "retired": due is None, "cleanStreak": streak}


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
    w = content.weeks[n]
    if not w.mixed:
        return [pr.id for p in content.dsa.patterns if p.week == n for pr in p.problems if pr.tier == "core"]
    # Mixed weeks: stretch problems, one pattern after another so a sitting mixes patterns.
    lanes = [[pr.id for pr in p.problems if pr.tier == "stretch"] for p in content.dsa.patterns]
    pool: list[str] = []
    for i in range(max(len(l) for l in lanes)):
        pool += [l[i] for l in lanes if i < len(l)]
    return pool


def _new_in_range(attempts: list[dict[str, Any]], a: date, b: date) -> int:
    return sum(1 for x in attempts if x["kind"] == "new" and a.isoformat() <= x["attempted_on"] <= b.isoformat())


def readiness(user_id: str, plan: dict[str, Any], today: date, content: PrepContent | None = None) -> dict[str, Any]:
    """Per track: coverage of the whole plan x quality of recent work, plus pace against the plan so far."""
    content = content or get_prep()
    attempts = _attempts(user_id)
    done = _tasks_done(user_id)
    wk = week_number(plan, today)

    total_dsa = sum(w.dsa_target for w in content.plan.weeks)
    attempted = {a["problem_id"] for a in attempts}
    recent = attempts[-QUALITY_WINDOW:]
    dsa_quality = sum(RESULT_SCORE[a["result"]] for a in recent) / len(recent) if recent else None
    dsa_cov = min(1.0, len(attempted) / total_dsa) if total_dsa else 0.0
    expected_dsa = 0.0
    for w in content.plan.weeks:
        if w.week < wk:
            expected_dsa += w.dsa_target
        elif w.week == wk:
            a, _ = week_dates(plan, wk)
            expected_dsa += w.dsa_target * min(1.0, ((today - a).days + 1) / 7)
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
        "dsa": {"target": w.dsa_target, "done": _new_in_range(attempts, a, b), "patterns": patterns,
                "pool": [] if not w.mixed else [{**content.problem_json(pid), **status.get(pid, {})}
                                                for pid in _week_problem_pool(content, n)]},
        "tasks": tasks,
        "isCurrent": week_number(plan, today) == n,
    }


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
    """Today's work: re-solves first, then new problems at the pace the week needs, then the week's tasks.

    The buffer day (Friday) only catches up: earlier weeks' unsolved problems and unfinished tasks."""
    content = get_prep()
    today = user_today(user_id, now)
    wk = week_number(plan, today)
    budget = day_minutes(plan, today, content)
    base = {"date": today.isoformat(), "week": wk, "minutes": budget, "plan": plan,
            "readiness": readiness(user_id, plan, today, content)}
    if wk == 0:
        return {**base, "state": "not_started", "startsOn": plan["startDate"], "cards": [], "isBuffer": False}
    if wk > PLAN_WEEKS:
        return {**base, "state": "finished", "cards": [], "isBuffer": False}

    attempts = _attempts(user_id)
    resolves = _resolves(user_id)
    status = _problem_status(content, attempts, resolves, today)
    done = _tasks_done(user_id)
    is_buffer = today.weekday() == content.plan.defaults.buffer_weekday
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
    backlog = [pid for n in range(1, wk) for pid in _week_problem_pool(content, n) if pid not in status]
    week_pool = [pid for pid in _week_problem_pool(content, wk) if pid not in status]
    done_this_week = _new_in_range(attempts, a, b)
    if is_buffer:
        picks = backlog[:3]
        reason = "Buffer day: problems left over from earlier weeks" if picks else ""
    else:
        days_left = sum(1 for i in range((b - today).days + 1)
                        if (today + timedelta(days=i)).weekday() != content.plan.defaults.buffer_weekday)
        need = max(0, w.dsa_target - done_this_week)
        per_day = math.ceil(need / max(1, days_left)) if need else 0
        per_day = min(per_day, max(1, int(left * 0.6) // NEW_PROBLEM_MINUTES)) if per_day else 0
        picks = week_pool[:per_day]
        reason = f"{done_this_week} of {w.dsa_target} new problems done this week"
    if picks:
        mins = NEW_PROBLEM_MINUTES * len(picks)
        cards.append({"kind": "dsa", "title": f"Solve {len(picks)} new problem{'s' if len(picks) != 1 else ''}",
                      "reason": reason, "minutes": mins,
                      "problems": [content.problem_json(pid) for pid in picks]})
        left -= mins

    weekend = today.weekday() >= 5
    pending = [t for t in w.tasks if t.id not in done]
    overdue = [t for n in range(1, wk) for t in content.weeks[n].tasks if t.id not in done]
    if is_buffer:
        queue = overdue + pending
    else:
        queue = sorted(pending, key=lambda t: (0 if (t.kind in PRACTICE_KINDS) == weekend else 1))
    picked: list[dict[str, Any]] = []
    for t in queue:
        if len(picked) >= 2 or (picked and t.minutes > left):
            break
        week_of_task = content.tasks[t.id][0]
        picked.append({**content.task_json(t.id), "done": False,
                       "why": (f"Left over from week {week_of_task}" if week_of_task < wk
                               else ("Weekend: timed practice" if weekend and t.kind in PRACTICE_KINDS else None))})
        left -= t.minutes
    if picked:
        reasons = [p["why"] for p in picked if p["why"]]
        cards.append({"kind": "tasks", "title": "Study and practice",
                      "reason": reasons[0] if reasons else f"Week {wk}: {w.focus}",
                      "minutes": sum(p["minutes"] for p in picked), "tasks": picked})

    return {**base, "state": "active", "isBuffer": is_buffer, "cards": cards, "minutesLeft": max(0, left),
            "weekProgress": {"dsaDone": done_this_week, "dsaTarget": w.dsa_target,
                             "tasksDone": sum(1 for t in w.tasks if t.id in done), "tasksTotal": len(w.tasks)},
            "backlog": {"problems": len(backlog), "tasks": len(overdue)}}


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
