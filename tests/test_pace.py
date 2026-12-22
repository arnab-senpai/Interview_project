"""Falling behind without guilt: pace, the check-in and its undo, welcome back, caps, the short day, weekly rhythm."""

from __future__ import annotations

from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.app.db.database import get_conn
from backend.app.services import pace, prep


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("SYSTEMCRAFT_DB_PATH", str(tmp_path / "pace.db"))
    monkeypatch.setenv("SYSTEMCRAFT_JWT_SECRET", "p" * 48)
    from backend.app.main import create_app
    from backend.app.services.guest import guest_limiter

    guest_limiter.reset()
    with TestClient(create_app()) as c:
        yield c


def _signup(client: TestClient, username: str) -> tuple[dict[str, str], str]:
    res = client.post("/api/auth/register", json={"username": username, "password": "strongpassword123"})
    assert res.status_code == 201, res.text
    with get_conn() as conn:
        uid = conn.execute("SELECT id FROM users WHERE username = ?", (username,)).fetchone()["id"]
    return {"Authorization": f"Bearer {res.json()['accessToken']}"}, uid


def _today() -> date:
    return datetime.now(timezone.utc).date()


def _at(day: date) -> datetime:
    return datetime.combine(day, time(12), tzinfo=timezone.utc)


def _plan(client: TestClient, h: dict, start: date, weeks: int = 8) -> dict:
    return client.put("/api/prep/plan", headers=h, json={"startDate": start.isoformat(), "timelineWeeks": weeks}).json()


def test_a_fresh_plan_is_on_pace_and_says_nothing(client: TestClient) -> None:
    h, _ = _signup(client, "fresh")
    _plan(client, h, _today())
    today = client.get("/api/prep/today", headers=h).json()
    assert today["pace"]["state"] == "on_pace" and today["pace"]["checkin"] is None
    assert today["welcomeBack"] is None and today["rhythm"]["goal"] == 4


def test_three_weeks_behind_gets_one_check_in_with_choices(client: TestClient) -> None:
    h, uid = _signup(client, "behind")
    plan = _plan(client, h, _today() - timedelta(weeks=3), weeks=12)
    p = pace.pace(uid, prep.get_plan(uid))
    assert p["state"] == "behind" and p["lagItems"] > 0
    check = p["checkin"]
    kinds = [o["choice"] for o in check["options"]]
    assert kinds[0] == "push" and "trim" in kinds  # pushing the finish is the default, listed first
    push = check["options"][0]
    assert date.fromisoformat(push["endDate"]) == date.fromisoformat(plan["endDate"]) + timedelta(weeks=check["weeks"])
    trim = next(o for o in check["options"] if o["choice"] == "trim")
    assert trim["endDate"] == plan["endDate"] and trim["dropsItems"] > 0

    # Keep the finish and trim: the end stays, the plan is shorter, and the change can be undone.
    out = client.post("/api/prep/plan/checkin", headers=h, json={"choice": "trim"}).json()
    assert out["plan"]["endDate"] == plan["endDate"] and out["plan"]["timelineWeeks"] == 12 - check["weeks"]
    assert out["change"]["kind"] == "trim"
    back = client.post("/api/prep/plan/undo", headers=h).json()["plan"]
    assert back["startDate"] == plan["startDate"] and back["timelineWeeks"] == 12
    assert client.post("/api/prep/plan/undo", headers=h).status_code == 409


def test_pushing_the_finish_moves_the_week_back_to_the_first_unfinished_one(client: TestClient) -> None:
    h, uid = _signup(client, "pusher")
    _plan(client, h, _today() - timedelta(weeks=3), weeks=12)
    out = client.post("/api/prep/plan/checkin", headers=h, json={"choice": "push"}).json()
    assert out["plan"]["timelineWeeks"] == 12
    assert client.get("/api/prep/plan", headers=h).json()["currentWeek"] < 4


def test_dismissing_keeps_the_plan_and_snoozes_two_weeks(client: TestClient) -> None:
    h, uid = _signup(client, "dismisser")
    plan = _plan(client, h, _today() - timedelta(weeks=3), weeks=12)
    out = client.post("/api/prep/plan/checkin", headers=h, json={"choice": "dismiss"}).json()
    assert out["plan"]["startDate"] == plan["startDate"]
    assert pace.pace(uid, prep.get_plan(uid))["checkin"] is None
    later = _at(_today() + timedelta(days=15))
    assert pace.pace(uid, prep.get_plan(uid, later), later)["checkin"] is not None


def test_welcome_back_after_two_weeks_away(client: TestClient) -> None:
    h, uid = _signup(client, "returner")
    start = _today() - timedelta(weeks=4)
    _plan(client, h, start, weeks=12)
    first = start.isoformat()
    with get_conn() as conn:
        conn.execute("INSERT INTO prep_attempts (id, user_id, problem_id, kind, attempted_on, minutes, result, created_at)"
                     " VALUES ('a1', ?, 'two-sum', 'new', ?, 20, 'clean', ?)", (uid, first, first))
    wb = pace.welcome_back(uid, prep.get_plan(uid))
    assert wb and wb["daysAway"] >= 14 and wb["problem"]["id"] == "two-sum" and wb["minutes"] == 20
    today = client.get("/api/prep/today", headers=h).json()  # warm up first: no check-in on the same visit
    assert today["welcomeBack"] and today["pace"]["state"] == "behind" and today["pace"]["checkin"] is None
    with get_conn() as conn:  # studied yesterday: no welcome back
        conn.execute("INSERT INTO prep_attempts (id, user_id, problem_id, kind, attempted_on, minutes, result, created_at)"
                     " VALUES ('a2', ?, 'valid-anagram', 'new', ?, 20, 'clean', ?)",
                     (uid, (_today() - timedelta(days=1)).isoformat(), first))
    assert pace.welcome_back(uid, prep.get_plan(uid)) is None


def test_re_solves_are_capped_at_two_a_day_shakiest_first(client: TestClient) -> None:
    h, uid = _signup(client, "resolver")
    _plan(client, h, _today() - timedelta(weeks=2), weeks=12)
    day = (_today() - timedelta(days=10)).isoformat()
    results = {"two-sum": "clean", "valid-anagram": "failed", "contains-duplicate": "hint", "group-anagrams": "clean"}
    with get_conn() as conn:
        for i, (pid, res) in enumerate(results.items()):
            conn.execute("INSERT INTO prep_attempts (id, user_id, problem_id, kind, attempted_on, minutes, result, created_at)"
                         " VALUES (?, ?, ?, 'new', ?, 20, ?, ?)", (f"r{i}", uid, pid, day, res, day))
            conn.execute("INSERT INTO prep_resolves (user_id, problem_id, due_on, clean_streak, retired, updated_at)"
                         " VALUES (?, ?, ?, 0, 0, ?)", (uid, pid, day, day))
    today = client.get("/api/prep/today", headers=h).json()
    card = next(c for c in today["cards"] if c["kind"] == "resolve")
    assert [p["id"] for p in card["problems"]] == ["valid-anagram", "contains-duplicate"]
    assert card["waiting"] == 2 and card["clearsOn"] == (_today() + timedelta(days=1)).isoformat()
    short = client.get("/api/prep/today?short=true", headers=h).json()
    assert short["short"] and len(short["cards"]) == 1 and len(short["cards"][0]["problems"]) == 1


def test_short_day_without_re_solves_is_one_problem_or_one_task(client: TestClient) -> None:
    h, _ = _signup(client, "shorty")
    _plan(client, h, _today(), weeks=12)
    short = client.get("/api/prep/today?short=true", headers=h).json()
    assert len(short["cards"]) <= 1
    if short["cards"]:
        c = short["cards"][0]
        assert len(c.get("problems", [])) + len(c.get("tasks", [])) == 1 and c["minutes"] <= 60


def test_weekly_rhythm_counts_weeks_that_met_the_goal_and_forgives_one(client: TestClient) -> None:
    h, uid = _signup(client, "rhythm")
    client.put("/api/prep/plan", headers=h, json={"studyDays": 2})
    monday = _today() - timedelta(days=_today().weekday())
    days = [monday - timedelta(weeks=1), monday - timedelta(weeks=1) + timedelta(days=2),  # last week: met
            monday - timedelta(weeks=3), monday - timedelta(weeks=3) + timedelta(days=1)]  # 3 weeks ago: met
    with get_conn() as conn:  # 2 weeks ago: missed, forgiven
        for d in days:
            conn.execute("INSERT INTO daily_activity (user_id, activity_date, total_actions, updated_at) VALUES (?, ?, 1, ?)",
                         (uid, d.isoformat(), d.isoformat()))
    r = pace.rhythm(uid)
    assert r["goal"] == 2 and r["thisWeek"] == 0 and not r["metThisWeek"]
    assert r["weeksInARow"] == 2


def test_review_queue_is_capped_per_day(client: TestClient) -> None:
    from backend.app.services import review

    h, uid = _signup(client, "reviewer")
    now = datetime.now(timezone.utc).isoformat()
    with get_conn() as conn:
        for i in range(20):
            conn.execute("INSERT INTO review_items (user_id, item_ref, topic_id, kind, due_at, last_rating, created_at,"
                         " updated_at) VALUES (?, ?, 't', 'recall', ?, 'good', ?, ?)",
                         (uid, f"t:{i}", "2000-01-01T00:00:00+00:00", "2000-01-01", "2000-01-01T00:00:00+00:00"))
        for i in range(10):  # ten reviewed already today
            conn.execute("UPDATE review_items SET updated_at = ? WHERE item_ref = ?", (now, f"t:{i}"))
    assert review.reviewed_today(uid) == 10
    q = client.get("/api/review/queue?limit=50", headers=h).json()
    assert q["dailyCap"] == 15 and q["reviewedToday"] == 10 and q["due"] == 20
    assert q["waiting"] == 15 and q["clearsInDays"] == 1


def test_when_everything_still_fits_the_check_in_says_how_full_the_days_get(client: TestClient) -> None:
    """Three weeks behind with room to spare: nothing is trimmed, so it says what a day takes, and more time a day
    (which would buy nothing) is not offered."""
    h, uid = _signup(client, "roomy")
    client.put("/api/prep/plan", headers=h, json={"startDate": (_today() - timedelta(weeks=3)).isoformat(), "timelineWeeks": 26, "level": "sde1",
                                                  "weekdayMinutes": 120, "weekendMinutes": 150})
    options = {o["choice"]: o for o in pace.pace(uid, prep.get_plan(uid))["checkin"]["options"]}
    trim = options["trim"]
    assert trim["dropsItems"] == 0 and trim["fits"] and 0 < trim["dayMinutes"] <= 120
    assert "add_time" not in options
