"""The 12-week prep loop: plan, today, solve log, re-solves, tasks and readiness."""

from __future__ import annotations

from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.app.content.prep import check_prep, load_prep
from backend.app.services import prep


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("SYSTEMCRAFT_DB_PATH", str(tmp_path / "prep.db"))
    monkeypatch.setenv("SYSTEMCRAFT_JWT_SECRET", "p" * 48)
    from backend.app.main import create_app
    from backend.app.services.guest import guest_limiter

    guest_limiter.reset()
    with TestClient(create_app()) as c:
        yield c


def _signup(client: TestClient, username: str) -> tuple[dict[str, str], str]:
    res = client.post("/api/auth/register", json={"username": username, "password": "strongpassword123"})
    assert res.status_code == 201, res.text
    from backend.app.db.database import get_conn

    with get_conn() as conn:
        uid = conn.execute("SELECT id FROM users WHERE username = ?", (username,)).fetchone()["id"]
    return {"Authorization": f"Bearer {res.json()['accessToken']}"}, uid


def _this_monday() -> date:
    today = datetime.now(timezone.utc).date()
    return today - timedelta(days=today.weekday())


def _at(day: date) -> datetime:
    return datetime.combine(day, time(12), tzinfo=timezone.utc)


def test_content_is_consistent() -> None:
    content = load_prep()
    assert check_prep(content) == []
    assert len(content.dsa.patterns) == 19
    assert sum(w.dsa_target for w in content.plan.weeks) == 122
    java = [t for _, t in content.tasks.values() if t.language == "java"]
    assert java and all(t.java_reason for t in java)
    assert content.plan.defaults.language == "python"


def test_resolve_rule() -> None:
    assert prep.next_resolve("failed", True, 0) == (1, 0)
    assert prep.next_resolve("solution", False, 1) == (1, 0)
    assert prep.next_resolve("hint", True, 0) == (3, 0)
    assert prep.next_resolve("clean", True, 0) == (14, 1)
    assert prep.next_resolve("clean", False, 0) == (7, 1)
    assert prep.next_resolve("clean", False, 1) == (None, 2)


def test_plan_defaults_start_next_monday_and_wait(client: TestClient) -> None:
    h, _ = _signup(client, "planner")
    assert client.get("/api/prep/plan", headers=h).json()["plan"] is None
    assert client.get("/api/prep/today", headers=h).status_code == 404
    plan = client.put("/api/prep/plan", headers=h, json={}).json()
    start = date.fromisoformat(plan["startDate"])
    assert start.weekday() == 0 and start >= datetime.now(timezone.utc).date() - timedelta(days=1)
    assert plan["hoursPerWeek"] == 15 and plan["language"] == "python" and plan["level"] == "sde2-senior"
    assert date.fromisoformat(plan["endDate"]) - start == timedelta(days=83)
    if start > datetime.now(timezone.utc).date():
        today = client.get("/api/prep/today", headers=h).json()
        assert today["state"] == "not_started" and today["cards"] == []


def test_start_date_snaps_to_monday(client: TestClient) -> None:
    h, _ = _signup(client, "snapper")
    plan = client.put("/api/prep/plan", headers=h, json={"startDate": "2026-12-17", "hoursPerWeek": 10}).json()
    assert plan["startDate"] == "2026-12-14" and plan["hoursPerWeek"] == 10


def test_week_one_monday_plan(client: TestClient) -> None:
    h, uid = _signup(client, "weekone")
    client.put("/api/prep/plan", headers=h, json={"startDate": _this_monday().isoformat()})
    plan = prep.get_plan(uid)
    monday = date.fromisoformat(plan["startDate"])
    today = prep.plan_today(uid, plan, now=_at(monday))
    assert today["state"] == "active" and today["week"] == 1 and today["minutes"] == 120
    kinds = [c["kind"] for c in today["cards"]]
    assert kinds[0] == "dsa"
    dsa = today["cards"][0]
    # 8 problems over the 6 non-buffer days left in the week: 2 today, first ones in the catalog.
    assert [p["id"] for p in dsa["problems"]] == ["contains-duplicate", "valid-anagram"]
    assert dsa["problems"][0]["url"] == "https://leetcode.com/problems/contains-duplicate/"
    assert kinds == ["dsa", "tasks"] and all(c["reason"] for c in today["cards"])
    # Weekdays lead with study, weekends with timed practice.
    assert today["cards"][1]["tasks"][0]["kind"] == "study"
    saturday = prep.plan_today(uid, plan, now=_at(monday + timedelta(days=5)))
    assert saturday["minutes"] == 150
    assert next(c for c in saturday["cards"] if c["kind"] == "tasks")["tasks"][0]["kind"] in prep.PRACTICE_KINDS


def test_buffer_day_only_catches_up(client: TestClient) -> None:
    h, uid = _signup(client, "buffer")
    monday = _this_monday() - timedelta(days=7)
    client.put("/api/prep/plan", headers=h, json={"startDate": monday.isoformat()})
    plan = prep.get_plan(uid)
    friday = monday + timedelta(days=11)  # week 2
    today = prep.plan_today(uid, plan, now=_at(friday))
    assert today["isBuffer"] is True and today["week"] == 2
    dsa = next(c for c in today["cards"] if c["kind"] == "dsa")
    assert dsa["problems"][0]["patternId"] == "arrays-hashing"  # week 1 leftovers, not week 2's
    card = next(c for c in today["cards"] if c["kind"] == "tasks")
    assert card["tasks"][0]["week"] == 1 and card["reason"] == "Left over from week 1"
    assert today["backlog"] == {"problems": 8, "tasks": 8}


def test_attempts_schedule_resolves_and_feed_readiness(client: TestClient) -> None:
    h, uid = _signup(client, "solver")
    client.put("/api/prep/plan", headers=h, json={"startDate": _this_monday().isoformat()})
    res = client.post("/api/prep/problems/two-sum/attempts", headers=h,
                      json={"minutes": 18, "result": "failed", "mistake": "edge-case", "note": "forgot duplicates"})
    assert res.status_code == 201, res.text
    body = res.json()
    today = datetime.now(timezone.utc).date()
    assert body["kind"] == "new" and body["nextDueOn"] == (today + timedelta(days=1)).isoformat()
    again = client.post("/api/prep/problems/two-sum/attempts", headers=h, json={"minutes": 9, "result": "clean"}).json()
    assert again["kind"] == "resolve" and again["nextDueOn"] == (today + timedelta(days=7)).isoformat()
    last = client.post("/api/prep/problems/two-sum/attempts", headers=h, json={"minutes": 7, "result": "clean"}).json()
    assert last["retired"] is True and last["nextDueOn"] is None
    client.post("/api/prep/problems/valid-anagram/attempts", headers=h, json={"minutes": 10, "result": "hint"})

    hist = client.get("/api/prep/problems/two-sum/attempts", headers=h).json()["attempts"]
    assert [a["result"] for a in hist] == ["failed", "clean", "clean"]
    dsa = client.get("/api/prep/dsa", headers=h).json()
    assert dsa["mistakes"] == [{"id": "edge-case", "label": "Missed an edge case", "count": 1}]
    two_sum = next(p for pat in dsa["patterns"] for p in pat["problems"] if p["id"] == "two-sum")
    assert two_sum["attempts"] == 3 and two_sum["retired"] is True

    plan = client.get("/api/prep/plan", headers=h).json()
    r = plan["readiness"]["dsa"]
    assert r["done"] == 2 and r["total"] == 122
    assert r["quality"] == pytest.approx((0 + 1 + 1 + 0.6) / 4, abs=1e-3)
    week = client.get("/api/prep/week", headers=h).json()
    assert week["week"] == 1 and week["dsa"]["done"] == 2 and week["dsa"]["target"] == 8

    # A due re-solve comes first the next day.
    nxt = prep.plan_today(uid, prep.get_plan(uid), now=_at(today + timedelta(days=3)))
    if nxt["state"] == "active":
        assert nxt["cards"][0]["kind"] == "resolve"
        assert [p["id"] for p in nxt["cards"][0]["problems"]] == ["valid-anagram"]


def test_tasks_and_validation(client: TestClient) -> None:
    h, _ = _signup(client, "tasker")
    client.put("/api/prep/plan", headers=h, json={"startDate": _this_monday().isoformat()})
    assert client.put("/api/prep/tasks/w2-lld-logger", headers=h, json={"done": True, "confidence": "shaky"}).status_code == 200
    assert client.put("/api/prep/tasks/w1-lld-oop", headers=h, json={"done": True}).status_code == 200
    lld = client.get("/api/prep/plan", headers=h).json()["readiness"]["lld"]
    assert lld["done"] == 2 and lld["quality"] == pytest.approx(0.4)
    week2 = client.get("/api/prep/week?n=2", headers=h).json()
    logger = next(t for t in week2["tasks"] if t["id"] == "w2-lld-logger")
    assert logger["done"] and logger["confidence"] == "shaky" and logger["language"] == "python"
    week5 = client.get("/api/prep/week?n=5", headers=h).json()
    conc = next(t for t in week5["tasks"] if t["id"] == "w5-lld-concurrency")
    assert conc["language"] == "java" and conc["javaReason"]
    client.put("/api/prep/tasks/w2-lld-logger", headers=h, json={"done": False})
    assert client.get("/api/prep/plan", headers=h).json()["readiness"]["lld"]["done"] == 1

    assert client.put("/api/prep/tasks/nope", headers=h, json={"done": True}).status_code == 404
    assert client.post("/api/prep/problems/nope/attempts", headers=h, json={"minutes": 5, "result": "clean"}).status_code == 404
    bad = client.post("/api/prep/problems/two-sum/attempts", headers=h, json={"minutes": 5, "result": "clean", "mistake": "typo"})
    assert bad.status_code == 400
    assert client.get("/api/prep/today").status_code == 401


def test_guides_load_and_their_code_runs(client: TestClient) -> None:
    """Every Python block in a guide runs, and the guide's own tests pass, so the study material stays correct."""
    import re
    import sys
    import types

    content = load_prep()
    assert {"dsa-arrays-hashing", "dsa-two-pointers", "dsa-sliding-window", "dsa-stack", "lld-solid",
            "lld-problem-template", "lld-vending-machine"} <= set(content.guides)
    for gid, g in content.guides.items():
        mod = types.ModuleType(f"guide_{gid.replace('-', '_')}")
        sys.modules[mod.__name__] = mod  # dataclasses look their module up by name
        try:
            for code in re.findall(r"```python\n(.*?)```", g.body, re.S):
                exec(compile(code, f"<{gid}>", "exec"), mod.__dict__)  # noqa: S102 - our own reviewed content
        finally:
            del sys.modules[mod.__name__]

    h, _ = _signup(client, "reader")
    client.put("/api/prep/plan", headers=h, json={"startDate": _this_monday().isoformat()})
    g = client.get("/api/prep/guides/dsa-arrays-hashing", headers=h).json()
    assert g["patternId"] == "arrays-hashing" and "```python" in g["body"] and g["sources"]
    assert client.get("/api/prep/guides/nope", headers=h).status_code == 404
    week = client.get("/api/prep/week?n=1", headers=h).json()
    assert week["dsa"]["patterns"][0]["primerId"] == "dsa-arrays-hashing"
    assert next(t for t in week["tasks"] if t["id"] == "w1-lld-oop")["guideId"] == "lld-oop-pillars"
    listing = client.get("/api/prep/guides", headers=h).json()["guides"]
    assert all("body" not in x for x in listing)


def test_timed_writeup_hides_reference_until_submit_and_grading_sets_task_confidence(client: TestClient) -> None:
    import re

    content = load_prep()
    d = content.designs["url-shortener"]
    for p in d.parts:  # the reference answer's code runs
        for code in re.findall(r"```python\n(.*?)```", p.reference, re.S):
            exec(compile(code, f"<{d.id}:{p.id}>", "exec"), {})  # noqa: S102 - our own reviewed content

    h, _ = _signup(client, "writer")
    client.put("/api/prep/plan", headers=h, json={"startDate": _this_monday().isoformat()})
    week4 = client.get("/api/prep/week?n=4", headers=h).json()
    assert next(t for t in week4["tasks"] if t["id"] == "w4-hld-url")["designId"] == "url-shortener"

    got = client.get("/api/prep/designs/url-shortener", headers=h).json()
    assert [p["id"] for p in got["parts"]] == ["requirements", "estimates", "api", "data", "design", "deep-dives"]
    assert sum(p["minutes"] for p in got["parts"]) == 45 and len(got["rubric"]) == 12
    assert all("reference" not in p for p in got["parts"]) and got["task"]["id"] == "w4-hld-url"
    assert got["writeups"] == []
    assert client.get("/api/prep/designs/nope", headers=h).status_code == 404

    bad = client.post("/api/prep/designs/url-shortener/writeups", headers=h, json={"answers": {"x": "y"}, "seconds": 5})
    assert bad.status_code == 400
    res = client.post("/api/prep/designs/url-shortener/writeups", headers=h,
                      json={"answers": {"requirements": "create, redirect", "api": "POST /links"}, "seconds": 2650})
    assert res.status_code == 201, res.text
    w = res.json()
    assert w["score"] is None and w["answers"]["estimates"] == "" and w["seconds"] == 2650
    assert all(p["reference"] for p in w["design"]["parts"])

    ids = [r["id"] for r in got["rubric"]]
    assert client.put(f"/api/prep/writeups/{w['id']}/grade", headers=h, json={"ticks": ["nope"]}).status_code == 400
    graded = client.put(f"/api/prep/writeups/{w['id']}/grade", headers=h, json={"ticks": ids[:8] + ids[:2]}).json()
    assert graded["score"] == 8 and graded["confidence"] == "ok" and graded["taskId"] == "w4-hld-url"
    week4 = client.get("/api/prep/week?n=4", headers=h).json()
    task = next(t for t in week4["tasks"] if t["id"] == "w4-hld-url")
    assert task["done"] and task["confidence"] == "ok"

    again = client.get("/api/prep/designs/url-shortener", headers=h).json()["writeups"]
    assert len(again) == 1 and again[0]["score"] == 8 and "answers" not in again[0]
    assert client.get(f"/api/prep/writeups/{w['id']}", headers=h).json()["answers"]["requirements"] == "create, redirect"
    other, _ = _signup(client, "someone_else")
    assert client.get(f"/api/prep/writeups/{w['id']}", headers=other).status_code == 404
    assert [prep.writeup_confidence(s) for s in (12, 10, 9, 7, 6, 0)] == ["solid", "solid", "ok", "ok", "shaky", "shaky"]
