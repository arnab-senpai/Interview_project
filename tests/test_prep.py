"""The 12-week prep loop: plan, today, solve log, re-solves, tasks and readiness."""

from __future__ import annotations

import shutil
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.app.content.prep import check_prep, load_prep
from backend.app.services import prep, schedule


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
    assert len(content.dsa.patterns) == 21
    assert sum(w.dsa_target for w in content.plan.weeks) == 124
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
    # Once helped: the second clean re-solve comes back in 21 days, and only the third clean retires it.
    assert prep.next_resolve("clean", False, 0, helped=True) == (7, 1)
    assert prep.next_resolve("clean", False, 1, helped=True) == (21, 2)
    assert prep.next_resolve("clean", False, 2, helped=True) == (None, 3)
    assert prep.next_resolve("hint", False, 2, helped=True) == (3, 0)


def test_plan_defaults_start_next_monday_and_wait(client: TestClient) -> None:
    h, _ = _signup(client, "planner")
    assert client.get("/api/prep/plan", headers=h).json()["plan"] is None
    assert client.get("/api/prep/today", headers=h).status_code == 404
    plan = client.put("/api/prep/plan", headers=h, json={}).json()
    start = date.fromisoformat(plan["startDate"])
    assert start.weekday() == 0 and start >= datetime.now(timezone.utc).date() - timedelta(days=1)
    assert plan["hoursPerWeek"] == 15 and "language" not in plan and plan["level"] == "sde2"
    assert date.fromisoformat(plan["endDate"]) - start == timedelta(days=83)
    if start > datetime.now(timezone.utc).date():
        today = client.get("/api/prep/today", headers=h).json()
        assert today["state"] == "not_started" and today["cards"] == []


def test_mid_week_start_adds_a_short_first_week(client: TestClient) -> None:
    h, _ = _signup(client, "snapper")
    plan = client.put("/api/prep/plan", headers=h, json={"startDate": "2026-12-17", "timelineWeeks": 4}).json()
    assert plan["startDate"] == "2026-12-17" and plan["shortFirstWeek"] and plan["weeks"] == 5
    assert plan["endDate"] == "2027-01-17"  # Monday 14 Dec + 5 weeks, ending on a Sunday
    week = client.get("/api/prep/week?n=1", headers=h).json()
    assert [d["state"] for d in week["days"][:3]] == ["off"] * 3 and all(d["total"] == 0 for d in week["days"][:3])
    assert week["short"] and client.get("/api/prep/week?n=6", headers=h).status_code == 404


def test_week_one_monday_plan(client: TestClient) -> None:
    h, uid = _signup(client, "weekone")
    client.put("/api/prep/plan", headers=h, json={"startDate": _this_monday().isoformat()})
    plan = prep.get_plan(uid)
    monday = date.fromisoformat(plan["startDate"])
    today = prep.plan_today(uid, plan, now=_at(monday))
    assert today["state"] == "active" and today["week"] == 1 and today["minutes"] == 120
    assert today["day"]["day"] == 1 and today["day"]["label"] == "Mon" and not today["day"]["catchUp"]
    day1 = schedule.for_plan(plan).weeks[0].days[0]
    # Today is exactly the plan's day 1: its problems and its tasks, nothing from later days.
    tasks = next(c for c in today["cards"] if c["kind"] == "tasks")
    assert [t["id"] for t in tasks["tasks"]] == day1.tasks
    assert all(c["reason"] for c in today["cards"])
    first = next(d for d in schedule.for_plan(plan).weeks[0].days if d.problems)
    dsa = next(c for c in prep.plan_today(uid, plan, now=_at(first.date))["cards"] if c["kind"] == "dsa")
    assert [p["id"] for p in dsa["problems"]][-len(first.problems):] == first.problems
    # The pattern's lesson comes before its first problem, and its minutes are in the day's time.
    assert [x["guideId"] for x in dsa["lessons"]] == ["dsa-arrays-hashing"] and dsa["lessons"][0]["minutes"] == 45
    assert prep.week_view(uid, plan, 1, now=_at(monday))["days"][first.day - 1]["minutes"] == (
        sum(prep.get_prep().tasks[t][1].minutes for t in first.tasks) + 25 * len(first.problems) + 45)
    assert dsa["problems"][0]["url"].startswith("https://leetcode.com/problems/")
    saturday = prep.plan_today(uid, plan, now=_at(monday + timedelta(days=5)))
    assert saturday["minutes"] == 150 and saturday["day"]["day"] == 6


def test_every_week_splits_into_seven_days(client: TestClient) -> None:
    content = prep.get_prep()
    for w in content.plan.weeks:
        days = content.days(w.week)
        assert [d.day for d in days] == list(range(1, 8))
        assert sum(1 for d in days if d.catch_up) == 1
        assert sorted(t for d in days for t in d.tasks) == sorted(t.id for t in w.tasks)
        problems = [p for d in days for p in d.problems]
        assert len(problems) == len(set(problems)) >= w.dsa_target
        assert set(problems) <= set(content.week_pool(w.week))


def test_missed_day_carries_over_and_catch_up_day_gathers(client: TestClient) -> None:
    h, uid = _signup(client, "carry")
    monday = _this_monday() - timedelta(days=7)
    client.put("/api/prep/plan", headers=h, json={"startDate": monday.isoformat()})
    plan = prep.get_plan(uid)
    w2 = schedule.for_plan(plan).weeks[1].days
    # Nothing done on week 2's Monday: on Tuesday its work comes back, marked as carried over, not missed.
    tuesday = prep.plan_today(uid, plan, now=_at(monday + timedelta(days=8)))
    assert tuesday["day"]["day"] == 2 and tuesday["day"]["carried"] == len(w2[0].tasks) + len(w2[0].problems)
    # Carried work fits beside today's own as far as today's minutes allow; the rest waits, counted.
    assert 0 <= tuesday["day"]["carriedShown"] <= tuesday["day"]["carried"]
    # With room to spare (5 hours a day), all of Monday's leftovers join Tuesday.
    client.put("/api/prep/plan", headers=h, json={"weekdayMinutes": 300, "weekendMinutes": 300, "timelineWeeks": 12})
    w2 = schedule.for_plan(prep.get_plan(uid)).weeks[1].days
    roomy = prep.plan_today(uid, prep.get_plan(uid), now=_at(monday + timedelta(days=8)))
    assert roomy["day"]["carriedShown"] == roomy["day"]["carried"]
    whys = [i.get("why") for c in roomy["cards"] for i in c.get("problems", []) + c.get("tasks", [])]
    assert whys.count("Left from Monday") == len(w2[0].tasks) + len(w2[0].problems)
    client.put("/api/prep/plan", headers=h, json={"hoursPerWeek": 15})
    week = prep.week_view(uid, plan, 2, now=_at(monday + timedelta(days=8)))
    assert [d["state"] for d in week["days"]][:3] == ["behind", "today", "upcoming"]
    # Friday is the catch-up day: nothing new, week 1's leftovers first, then this week's.
    friday = prep.plan_today(uid, plan, now=_at(monday + timedelta(days=11)))
    assert friday["isBuffer"] is True and friday["week"] == 2 and friday["day"]["catchUp"]
    card = next(c for c in friday["cards"] if c["kind"] == "tasks")
    assert card["tasks"][0]["week"] == 1 and card["tasks"][0]["why"] == "Left from week 1"
    week1 = schedule.for_plan(plan).weeks[0]
    assert friday["backlog"] == {"problems": len(week1.problems), "tasks": len(week1.tasks)}


def test_done_day_offers_the_next_one(client: TestClient) -> None:
    h, uid = _signup(client, "ahead")
    monday = _this_monday()
    client.put("/api/prep/plan", headers=h, json={"startDate": monday.isoformat()})
    plan = prep.get_plan(uid)
    day1 = schedule.for_plan(plan).weeks[0].days[0]
    for t in day1.tasks:
        client.put(f"/api/prep/tasks/{t}", headers=h, json={"done": True, "confidence": "ok"})
    for p in day1.problems:
        client.post(f"/api/prep/problems/{p}/attempts", headers=h, json={"minutes": 20, "result": "clean"})
    today = prep.plan_today(uid, plan, now=_at(monday))
    assert not [c for c in today["cards"] if c["kind"] in ("dsa", "tasks")]
    assert today["day"]["ahead"]["day"] == 2
    week = client.get("/api/prep/week?n=1", headers=h).json()
    assert week["days"][0]["left"] == 0 and week["days"][0]["state"] in ("today", "done")
    tiles = client.get("/api/prep/plan", headers=h).json()["weeks"]
    assert tiles[0]["done"] == len(day1.tasks) + len(day1.problems) and tiles[0]["total"] > tiles[0]["done"]


def test_days_yaml_is_checked(tmp_path: Path) -> None:
    src = Path(__file__).resolve().parents[1] / "content" / "prep"
    for f in ("plan.yaml", "dsa.yaml"):
        shutil.copy(src / f, tmp_path / f)
    content = load_prep(tmp_path)
    w1 = [t.id for t in content.weeks[1].tasks]
    pool = content.week_pool(1)
    days = [{"day": k, "title": f"Day {k}", "tasks": [], "problems": []} for k in range(1, 8)]
    days[4] = {"day": 5, "title": "Catch up", "catchUp": True}
    days[0]["tasks"] = w1[1:] + ["w2-lld-solid"]
    days[0]["problems"] = pool[:3] + ["min-stack"]
    import yaml

    (tmp_path / "days.yaml").write_text(yaml.safe_dump({"schemaVersion": 1, "weeks": [{"week": 1, "days": days}]}))
    content = load_prep(tmp_path)
    assert content.is_curated(1) and not content.is_curated(2)
    errors = "\n".join(check_prep(content))
    assert f"task {w1[0]} is on no day" in errors
    assert "task w2-lld-solid is not a week 1 task" in errors
    assert "problem min-stack is not in week 1's pool" in errors
    assert "fewer than dsaTarget" in errors
    assert "too much for one day" in errors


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
    late = client.post("/api/prep/problems/two-sum/attempts", headers=h, json={"minutes": 7, "result": "clean"}).json()
    assert late["retired"] is False and late["nextDueOn"] == (today + timedelta(days=21)).isoformat()
    last = client.post("/api/prep/problems/two-sum/attempts", headers=h, json={"minutes": 6, "result": "clean"}).json()
    assert last["retired"] is True and last["nextDueOn"] is None
    client.post("/api/prep/problems/valid-anagram/attempts", headers=h, json={"minutes": 10, "result": "hint"})

    hist = client.get("/api/prep/problems/two-sum/attempts", headers=h).json()["attempts"]
    assert [a["result"] for a in hist] == ["failed", "clean", "clean", "clean"]
    dsa = client.get("/api/prep/dsa", headers=h).json()
    assert dsa["mistakes"] == [{"id": "edge-case", "label": "Missed an edge case", "count": 1}]
    two_sum = next(p for pat in dsa["patterns"] for p in pat["problems"] if p["id"] == "two-sum")
    assert two_sum["attempts"] == 4 and two_sum["retired"] is True

    plan = client.get("/api/prep/plan", headers=h).json()
    r = plan["readiness"]["dsa"]
    assert r["done"] == 2 and r["total"] == sum(i.kind == "problem" for i in _level("sde2", 12).kept)
    assert r["quality"] == pytest.approx((0 + 1 + 1 + 1 + 0.6) / 5, abs=1e-3)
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
            "lld-problem-template", "lld-vending-machine", "dsa-trees", "dsa-bst", "lld-lru-cache", "lld-wrappers", "lld-state-template", "lld-commands-trees",
            "dsa-heap", "dsa-intervals", "dsa-greedy", "lld-concurrency", "lld-thread-safe-rate-limiter",
            "dsa-backtracking", "dsa-trie", "lld-elevator", "lld-splitwise", "hld-cap-pacelc",
            "dsa-graphs", "dsa-union-find", "lld-movie-booking", "dsa-shortest-paths", "dsa-dp-1d",
            "lld-pubsub", "lld-snake-ladder", "hld-reliability-observability", "hld-scaling-reads-writes",
            "dsa-dp-2d", "dsa-bits-math", "lld-atm", "lld-food-delivery", "hld-realtime-contention-jobs",
            "hld-dns-cdn", "hld-realtime-transport", "hld-load-balancing",
            "hld-gateway-rate-limiting", "hld-retries-idempotency", "hld-sql-transactions",
            "hld-storage-engines", "hld-replication", "hld-sharding", "hld-consistent-hashing",
            "hld-queues-streams", "hld-outbox-cdc", "hld-sagas", "hld-distributed-locks",
            "dsa-python-for-interviews", "dsa-recursion", "dsa-prefix-sums"} <= set(content.guides)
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


@pytest.mark.skipif(not (shutil.which("javac") and shutil.which("java")), reason="needs a JDK")
def test_guide_java_blocks_compile_and_their_asserts_pass(tmp_path: Path) -> None:
    """Every Java block is a whole file whose first top-level class has main; it runs with assertions on (-ea)."""
    import re
    import subprocess

    blocks = [(gid, n, code) for gid, g in load_prep().guides.items()
              for n, code in enumerate(re.findall(r"```java\n(.*?)```", g.body, re.S))]
    assert len(blocks) >= 6  # lld-concurrency and lld-thread-safe-rate-limiter
    for gid, n, code in blocks:
        main = re.search(r"^(?:final )?class (\w+)", code, re.M)
        assert main and "static void main" in code, f"{gid} block {n} needs a top-level class with main"
        out = tmp_path / f"{gid}-{n}"
        out.mkdir()
        (out / "Block.java").write_text(code)
        subprocess.run(["javac", "-d", str(out), str(out / "Block.java")], check=True, capture_output=True)
        run = subprocess.run(["java", "-ea", "-cp", str(out), main.group(1)], capture_output=True, text=True, timeout=120)
        assert run.returncode == 0, f"{gid} block {n}: {run.stderr[-500:]}"


def test_timed_writeup_hides_reference_until_submit_and_grading_sets_task_confidence(client: TestClient) -> None:
    import re

    content = load_prep()
    assert {"url-shortener", "rate-limiter", "unique-id-generator", "key-value-store", "news-feed",
            "chat", "notification-system", "typeahead",
            "video-streaming", "file-sync", "ticket-booking",
            "ride-hailing", "payment-ledger", "web-crawler"} <= set(content.designs)
    for d in content.designs.values():  # every reference answer's code runs
        for p in d.parts:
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


def test_mistake_journal_groups_wrong_attempts_by_tag(client: TestClient) -> None:
    h, _ = _signup(client, "journal")
    client.put("/api/prep/plan", headers=h, json={"startDate": _this_monday().isoformat()})
    client.post("/api/prep/problems/two-sum/attempts", headers=h, json={"minutes": 20, "result": "clean"})
    client.post("/api/prep/problems/3sum/attempts", headers=h,
                json={"minutes": 40, "result": "hint", "mistake": "edge-case", "note": "forgot duplicate skip"})
    client.post("/api/prep/problems/valid-anagram/attempts", headers=h,
                json={"minutes": 15, "result": "clean", "mistake": "python-api"})
    client.post("/api/prep/problems/group-anagrams/attempts", headers=h, json={"minutes": 30, "result": "failed"})
    j = client.get("/api/prep/mistakes", headers=h).json()
    assert j["total"] == 3
    assert [g["id"] for g in j["groups"]][-1] == "untagged"
    edge = next(g for g in j["groups"] if g["id"] == "edge-case")
    e = edge["entries"][0]
    assert e["note"] == "forgot duplicate skip" and e["problem"]["id"] == "3sum" and e["nextDueOn"]
    assert j["drillMisses"] == []


def test_recognition_drill_scores_and_ticks_its_task(client: TestClient) -> None:
    content = load_prep()
    h, _ = _signup(client, "driller")
    client.put("/api/prep/plan", headers=h, json={"startDate": _this_monday().isoformat()})
    week3 = client.get("/api/prep/week?n=3", headers=h).json()
    assert next(t for t in week3["tasks"] if t["id"] == "w3-drill")["drillUpToWeek"] == 3

    s = client.post("/api/prep/drills/sessions", headers=h, json={"taskId": "w3-drill"}).json()
    allowed = {p.id for p in content.dsa.patterns if p.week <= 3}
    assert s["upToWeek"] == 3 and len(s["items"]) == 10
    assert len({i["itemId"] for i in s["items"]}) == 10
    for it in s["items"]:
        assert len(it["options"]) == 4 and len({o["id"] for o in it["options"]}) == 4
        assert content.drills[it["itemId"]].pattern in allowed and "pattern" not in it

    bad = client.post(f"/api/prep/drills/sessions/{s['id']}/answers", headers=h,
                      json={"itemId": s["items"][0]["itemId"], "chosen": "not-offered", "ms": 1000})
    assert bad.status_code == 400
    last = None
    for n, it in enumerate(s["items"]):
        right = content.drills[it["itemId"]].pattern
        chosen = right if n < 7 else next(o["id"] for o in it["options"] if o["id"] != right)
        last = client.post(f"/api/prep/drills/sessions/{s['id']}/answers", headers=h,
                           json={"itemId": it["itemId"], "chosen": chosen, "ms": 8000}).json()
        assert last["correct"] == (n < 7) and last["why"]
    again = client.post(f"/api/prep/drills/sessions/{s['id']}/answers", headers=h,
                        json={"itemId": s["items"][0]["itemId"], "chosen": "stack", "ms": 1})
    assert again.status_code == 409
    assert last["summary"] == {"right": 7, "total": 10, "seconds": 80, "confidence": "ok"}
    task = next(t for t in client.get("/api/prep/week?n=3", headers=h).json()["tasks"] if t["id"] == "w3-drill")
    assert task["done"] and task["confidence"] == "ok"

    stats = client.get("/api/prep/drills/stats", headers=h).json()
    assert sum(p["answered"] for p in stats["patterns"]) == 10 and len(stats["misses"]) == 3
    assert len(client.get("/api/prep/mistakes", headers=h).json()["drillMisses"]) == 3
    other, _ = _signup(client, "not_mine")
    assert client.post(f"/api/prep/drills/sessions/{s['id']}/answers", headers=other,
                       json={"itemId": s["items"][0]["itemId"], "chosen": "stack", "ms": 1}).status_code == 404

    # The next drill asks the missed questions first, before unseen ones and ones already answered right.
    s2 = client.post("/api/prep/drills/sessions", headers=h, json={"upToWeek": 3}).json()
    assert {m["itemId"] for m in stats["misses"]} <= {i["itemId"] for i in s2["items"]}


def test_mock_run_self_and_peer_scores_set_task_confidence(client: TestClient) -> None:
    h, uid = _signup(client, "mocker")
    client.put("/api/prep/plan", headers=h, json={"startDate": _this_monday().isoformat()})
    client.post("/api/prep/problems/3sum/attempts", headers=h, json={"minutes": 30, "result": "clean"})
    m = client.get("/api/prep/mocks/mock-1", headers=h).json()
    assert m["task"]["id"] == "w6-mock1" and [r["kind"] for r in m["rounds"]] == ["dsa", "hld"] and m["runs"] == []

    run = client.post("/api/prep/mocks/mock-1/runs", headers=h).json()
    dsa = run["rounds"][0]
    assert dsa["problem"]["difficulty"] == "medium" and dsa["problem"]["id"] != "3sum"
    content = load_prep()
    # The pool is the patterns the plan has reached by the mock's own day. Mocks take the roomiest day near their
    # place, so that can be a pattern of the week after.
    plan = prep.get_plan(uid)
    reached = prep.patterns_met(plan, prep.item_date(plan, "w6-mock1"), at_least=prep.MIN_DRILL_PATTERNS)
    assert dsa["problem"]["patternId"] is None  # hidden until the round is scored
    pattern = content.problems[dsa["problem"]["id"]][0]
    assert pattern.id in reached and pattern.week <= 7
    assert len(dsa["rubric"]) == 4 and run["shareToken"] and run["score"]["confidence"] is None

    dims = {d["id"]: 3 for d in dsa["rubric"]}
    assert client.put(f"/api/prep/mock-runs/{run['id']}/rounds/dsa", headers=h,
                      json={"scores": {**dims, "coding": 5}}).status_code == 400
    assert client.put(f"/api/prep/mock-runs/{run['id']}/rounds/dsa", headers=h,
                      json={"scores": {"coding": 3}}).status_code == 400
    r1 = client.put(f"/api/prep/mock-runs/{run['id']}/rounds/dsa", headers=h, json={"scores": dims, "note": "ok"}).json()
    assert not r1["finished"]
    hld_dims = {d["id"]: 4 for d in run["rounds"][1]["rubric"]}
    r2 = client.put(f"/api/prep/mock-runs/{run['id']}/rounds/hld", headers=h, json={"scores": hld_dims}).json()
    assert r2["finished"] and r2["score"]["self"] == 3.5 and r2["score"]["confidence"] == "solid"
    task = _task(client, h, "w6-mock1")
    assert task["done"] and task["confidence"] == "solid"

    # A colleague opens the share link without signing in; their scores win over self-scores.
    token = run["shareToken"]
    view = client.get(f"/api/mock-review/{token}").json()
    assert view["learner"] == "mocker" and "shareToken" not in view and all(r["self"] is None for r in view["rounds"])
    assert client.get("/api/mock-review/nope").status_code == 404
    low = {d: 2 for d in dims}
    put = client.put(f"/api/mock-review/{token}/rounds/dsa", json={"reviewer": "Priya", "scores": low, "note": "slow start"})
    assert put.status_code == 200 and put.json()["rounds"][0]["peer"]["note"] == "slow start"
    mine = client.get(f"/api/prep/mock-runs/{run['id']}", headers=h).json()
    assert mine["score"]["peer"] == 2.0 and mine["score"]["confidence"] == "shaky" and mine["reviewer"] == "Priya"
    task = _task(client, h, "w6-mock1")
    assert task["confidence"] == "shaky"
    assert client.get(f"/api/prep/mock-runs/{run['id']}", headers=_signup(client, "nosy")[0]).status_code == 404
    assert [prep.mock_confidence(x) for x in (4, 3.5, 3.0, 2.75, 2.5)] == ["solid", "solid", "ok", "ok", "shaky"]


def _task(client: TestClient, h: dict[str, str], task_id: str) -> dict:
    weeks = (client.get(f"/api/prep/week?n={n}", headers=h).json()["tasks"] for n in range(1, 13))
    return next(t for tasks in weeks for t in tasks if t["id"] == task_id)


def test_mock_list_is_in_plan_order_with_runs(client: TestClient) -> None:
    h, _ = _signup(client, "mocklister")
    client.post("/api/prep/mocks/mock-2/runs", headers=h)
    mocks = client.get("/api/prep/mocks", headers=h).json()["mocks"]
    assert [m["id"] for m in mocks] == ["mock-1", "mock-2", "mock-behavioral", "mock-3", "mock-4"]
    assert [m["week"] for m in mocks] == sorted(m["week"] for m in mocks)
    assert mocks[0]["runs"] == [] and len(mocks[1]["runs"]) == 1 and mocks[1]["minutes"] > 0


def test_plan_setup_counts_as_onboarding_and_plan_work_feeds_the_streak(client: TestClient) -> None:
    h, _ = _signup(client, "streaker")
    assert client.get("/api/me/profile", headers=h).json()["onboarded"] is False
    assert client.put("/api/prep/plan", json={"startDate": _this_monday().isoformat()}, headers=h).status_code == 200
    assert client.get("/api/me/profile", headers=h).json()["onboarded"] is True

    assert client.get("/api/progress/streak", headers=h).json()["currentStreak"] == 0
    pid = load_prep().dsa.patterns[0].problems[0].id
    res = client.post(f"/api/prep/problems/{pid}/attempts", json={"minutes": 20, "result": "clean"}, headers=h)
    assert res.status_code == 201, res.text
    streak = client.get("/api/progress/streak", headers=h).json()
    assert streak["currentStreak"] == 1 and streak["todayActions"] == 1

    task = load_prep().plan.weeks[0].tasks[2].id
    client.put(f"/api/prep/tasks/{task}", json={"done": True}, headers=h)
    assert client.get("/api/progress/streak", headers=h).json()["todayActions"] == 2
    client.put(f"/api/prep/tasks/{task}", json={"done": False}, headers=h)  # undoing is not study
    assert client.get("/api/progress/streak", headers=h).json()["todayActions"] == 2


def test_blank_note_does_not_count_as_study(client: TestClient) -> None:
    h, _ = _signup(client, "notetaker")
    client.put("/api/notes/scratch-1", json={"title": "Untitled", "contentMd": "", "tags": [], "pinned": False}, headers=h)
    assert client.get("/api/progress/streak", headers=h).json()["todayActions"] == 0
    client.put("/api/notes/scratch-1", json={"title": "Untitled", "contentMd": "two pointers", "tags": [], "pinned": False}, headers=h)
    assert client.get("/api/progress/streak", headers=h).json()["todayActions"] == 1


def test_all_tasks_by_track(client: TestClient) -> None:
    h, _ = _signup(client, "browser")
    tasks = client.get("/api/prep/tasks?track=hld", headers=h).json()["tasks"]
    assert tasks and all(t["track"] == "hld" for t in tasks)
    assert [t["week"] for t in tasks] == sorted(t["week"] for t in tasks)
    assert not any(t["done"] for t in tasks)


def test_course_lists_every_lesson_once_in_the_learners_weeks(client: TestClient) -> None:
    h, uid = _signup(client, "librarian")
    content = load_prep()
    course = client.get("/api/prep/course", headers=h).json()
    assert course["hasPlan"] is False and course["weeks"] == 12 and course["currentWeek"] is None
    ids = [i["id"] for i in course["items"]]
    assert len(ids) == len(set(ids))
    # Every guide is reachable from the Library, whether or not the plan has a task for it.
    assert {i.get("guideId") for i in course["items"]} >= set(content.guides)
    assert {i.get("designId") for i in course["items"]} >= set(content.designs)

    # A one-month plan has its own weeks, and what it leaves out stays in the list without one.
    prep.save_plan(uid, _this_monday(), 4, None, None)
    sched = schedule.for_plan(prep.get_plan(uid))
    course = client.get("/api/prep/course", headers=h).json()
    assert course["hasPlan"] and course["weeks"] == sched.n_weeks and course["currentWeek"] == 1
    assert [i["id"] for i in course["items"]] == ids
    tasks = [i for i in course["items"] if i["id"] in content.tasks]
    assert all(i["week"] == sched.item_week.get(i["id"]) for i in tasks)
    assert any(i["week"] is None for i in tasks)

    # A problem that was solved counts for its pattern; one that was not, does not.
    pattern = content.dsa.patterns[0]
    for problem, result in zip(pattern.problems, ("clean", "failed")):
        client.post(f"/api/prep/problems/{problem.id}/attempts", json={"minutes": 20, "result": result}, headers=h)
    row = next(i for i in client.get("/api/prep/course", headers=h).json()["items"] if i["id"] == pattern.id)
    assert (row["solved"], row["total"]) == (1, len(pattern.problems))


def test_practice_lists_use_the_weeks_of_the_learners_plan(client: TestClient) -> None:
    h, uid = _signup(client, "practiser")
    content = load_prep()
    assert all(m["planWeek"] is None for m in client.get("/api/prep/mocks", headers=h).json()["mocks"])
    prep.save_plan(uid, _this_monday(), 8, None, None)
    sched = schedule.for_plan(prep.get_plan(uid))
    days = {d.mock: w.week for w in reversed(sched.weeks) for d in reversed(w.days) if d.mock}
    for path, key, tasks in (("mocks", "mocks", content.mock_tasks), ("checks", "checks", content.check_tasks),
                             ("machine", "builds", content.machine_tasks), ("repair", "projects", content.repair_tasks)):
        for i in client.get(f"/api/prep/{path}", headers=h).json()[key]:
            task = tasks.get(i["id"])
            assert i["planWeek"] == sched.item_week.get(task, days.get(task)), i["id"]
    assert days  # the plan has at least one long mock, so the lookup above was used


def test_lesson_names_are_short_and_keep_joined_subjects() -> None:
    assert prep.lesson_name("Layer 1: HTTP, long polling, SSE and WebSockets") == "HTTP, long polling, SSE and WebSockets"
    assert prep.lesson_name("Timed design: file sync (Dropbox)") == "File sync"
    assert prep.lesson_name("Timed design: chat, 45 minutes") == "Chat"
    assert prep.lesson_name("Sagas, on a Thali order that spans four services") == "Sagas"
    assert prep.lesson_name("LLD problem: ATM (and how library management maps onto it)") == "ATM"


def test_pause_freezes_the_week_and_resume_slides_the_dates(client: TestClient) -> None:
    h, uid = _signup(client, "pauser")
    monday = _this_monday() - timedelta(weeks=2)  # in week 3
    prep.save_plan(uid, monday, None, None, None)
    prep.pause_plan(uid, now=_at(monday + timedelta(weeks=2, days=1)))
    # Two weeks into the break the learner is still in week 3, and Today plans nothing.
    later = _at(monday + timedelta(weeks=4, days=2))
    plan = prep.get_plan(uid, now=later)
    assert plan["pausedOn"] and prep.week_number(plan, later.date()) == 3
    assert prep.plan_today(uid, plan, now=later)["state"] == "paused"
    resumed = prep.resume_plan(uid, now=later)
    assert resumed["pausedOn"] is None
    assert resumed["startDate"] == (monday + timedelta(weeks=2)).isoformat()
    assert client.post("/api/prep/plan/pause", headers=h).json()["pausedOn"]
    assert client.post("/api/prep/plan/replan", headers=h).status_code == 409
    assert client.post("/api/prep/plan/resume", headers=h).json()["pausedOn"] is None


def test_replan_moves_the_first_unfinished_week_to_this_week(client: TestClient) -> None:
    h, uid = _signup(client, "replanner")
    client.put("/api/prep/plan", headers=h, json={"startDate": (_this_monday() - timedelta(weeks=3)).isoformat()})
    assert client.get("/api/prep/plan", headers=h).json()["currentWeek"] == 4
    out = client.post("/api/prep/plan/replan", headers=h).json()
    assert out["movedWeeks"] == 3 and out["week"] == 1
    assert client.get("/api/prep/plan", headers=h).json()["currentWeek"] == 1
    again = client.post("/api/prep/plan/replan", headers=h).json()
    assert again["movedWeeks"] == 0


def test_the_end_of_the_plan_says_what_is_open_and_offers_more_time(client: TestClient) -> None:
    h, uid = _signup(client, "late")
    start = _this_monday() - timedelta(weeks=5)
    client.put("/api/prep/plan", headers=h, json={"startDate": start.isoformat(), "timelineWeeks": 4})
    today = client.get("/api/prep/today", headers=h).json()
    assert today["state"] == "finished"
    left = today["unfinished"]
    sched = schedule.for_plan(prep.get_plan(uid))
    assert left["items"] == len(sched.kept) == left["problems"] + left["tasks"]
    assert len(left["titles"]) == 3
    moved = client.post("/api/prep/plan/replan", headers=h).json()
    assert moved["movedWeeks"] == 5  # nothing was done, so week 1 becomes this week
    assert schedule.for_plan(prep.get_plan(uid)).end.isoformat() == left["newEndDate"]
    assert client.get("/api/prep/today", headers=h).json()["state"] != "finished"


def test_a_finished_plan_with_nothing_open_stays_finished(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    h, _ = _signup(client, "done_on_time")
    client.put("/api/prep/plan", headers=h, json={"startDate": (_this_monday() - timedelta(weeks=5)).isoformat(), "timelineWeeks": 4})
    monkeypatch.setattr(prep, "_unfinished", lambda *_: [])
    left = client.get("/api/prep/today", headers=h).json()["unfinished"]
    assert left["items"] == 0 and left["newEndDate"] is None
    assert client.post("/api/prep/plan/replan", headers=h).json()["movedWeeks"] == 0


def test_finishing_a_chapter_ticks_its_study_task_only(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    from backend.app.routers import topics
    from backend.app.services.content_store import get_content

    monkeypatch.setattr(topics, "grade", lambda *_: {"passed": True, "score": 1.0})
    h, uid = _signup(client, "chapter_ticks")
    topic = get_content().topics["numbers-that-matter"].public
    checks = [b for b in topic["blocks"] if b.get("checkable")]
    for b in checks:
        assert "w1-hld-numbers" not in prep._tasks_done(uid), "ticked before the last check"
        res = client.post("/api/attempts", headers=h, json={"topicId": topic["id"], "blockId": b["id"],
                                                           "gradingVersion": b.get("gradingVersion", 1), "response": {}})
        assert res.status_code == 200, res.text
    done = prep._tasks_done(uid)
    assert "w1-hld-numbers" in done
    assert "w12-hld-sheets" not in done  # the revision task on the same chapter is still to do


def _sched(weeks: int, weekday: int = 120, weekend: int = 150, levels: dict | None = None,
           start: date = date(2027, 1, 4)) -> schedule.Schedule:
    return schedule.build(prep.get_prep(), start, weeks, weekday, weekend, levels or {})


LEVELS = ("sde1", "sde2", "senior")


def _level(level: str, weeks: int, weekday: int = 120, weekend: int = 150, levels: dict | None = None) -> schedule.Schedule:
    return schedule.build(prep.get_prep(), date(2027, 1, 4), weeks, weekday, weekend, levels or {}, level)


@pytest.mark.parametrize("level", LEVELS)
def test_every_timeline_keeps_the_levels_must_list(level: str) -> None:
    """1, 2 and 3 months at the suggested time: the whole must list is in, the plan fits, and lessons are counted."""
    content = prep.get_prep()
    lv = content.levels[level]
    kept = {}
    for weeks in (4, 8, 12):
        s = _level(level, weeks)
        ids = {i.id for i in s.kept}
        assert {t for t in lv.tasks if not content.tasks[t][1].new_to} <= ids and not set(lv.not_asked) & ids, weeks
        by_pattern: dict[str, list[schedule.Item]] = {}
        for i in s.kept:
            if i.kind == "problem":
                by_pattern.setdefault(content.problems[i.id][0].id, []).append(i)
        assert all(len(by_pattern[p]) >= 2 for p in lv.patterns), weeks
        for p, items in by_pattern.items():  # the lesson's time sits on the pattern's first problem, once
            minutes = content.guides[content.primers[p]].meta.minutes if p in content.primers else 0
            assert [i.lesson for i in items] == [minutes] + [0] * (len(items) - 1), p
        assert s.fits and s.weekday_minutes_needed == 120, weeks
        assert s.need_minutes == pytest.approx(sum(i.cost for i in s.kept)) and s.need_minutes <= s.budget_minutes * 1.02
        kept[weeks] = len(ids)
    assert kept[4] < kept[8] < kept[12]


@pytest.mark.parametrize("weeks,weekday,weekend", [(4, 120, 150), (8, 90, 30), (8, 120, 150), (12, 120, 150)])
def test_a_new_sde1_learner_is_taught_before_being_tested(weeks: int, weekday: int, weekend: int) -> None:
    content = prep.get_prep()
    s = _level("sde1", weeks, weekday, weekend, {"dsa": "new", "lld": "new", "hld": "new"})
    assert s.fits
    order = [i.id for w in s.weeks for d in w.days for i in d.items]
    at = {iid: n for n, iid in enumerate(order)}
    opened: dict[str, int] = {}
    for iid in order:
        if iid in content.problems:
            opened.setdefault(content.problems[iid][0].id, at[iid])

    assert order[:3] == ["w1-dsa-big-o", "w2-dsa-python", "w1-dsa-first"]
    assert not {"w1-baseline-code", "w1-baseline-design"} & set(order)
    # Recursion comes before the first problem that needs it.
    recursive = [n for p, n in opened.items() if p in ("trees", "bst", "backtracking", "graphs", "dp-1d")]
    assert at["w3-dsa-recursion"] < min(recursive + [at.get("generate-parentheses", len(order))])
    for tid in order:
        t = content.tasks[tid][1] if tid in content.tasks else None
        if t and t.kind in ("check", "drill", "mock"):
            assert sum(n < at[tid] for n in opened.values()) >= 3, tid
        for item in content.checks[t.check_id].items if t and t.check_id else []:
            assert not item.patterns or any(opened.get(p, len(order)) < at[tid] for p in item.patterns), tid


def test_first_lessons_are_only_for_people_new_to_coding_problems() -> None:
    first = {"w1-dsa-big-o", "w1-dsa-first"}
    for answer in ("rusty", "comfortable"):
        s = _level("sde1", 12, levels={"dsa": answer})
        assert not first & {i.id for i in s.kept + s.left_out + s.skipped}


def test_computer_science_basics_are_in_sde1_plans_only() -> None:
    content = prep.get_prep()
    basics = {"w2-cs-networks", "w3-cs-os", "w4-cs-databases"}
    for weeks, weekday, weekend in ((4, 120, 150), (8, 90, 30), (13, 120, 150)):
        assert basics <= {i.id for i in _level("sde1", weeks, weekday, weekend).kept}, weeks
        for level in ("sde2", "senior"):
            s = _level(level, weeks, weekday, weekend)
            assert not basics & {i.id for i in s.kept + s.left_out}, level
    for tid in basics:  # each lesson ends with the questions interviewers ask
        g = content.guides[content.tasks[tid][1].guide_id]
        assert g.meta.track == "cs" and "### The questions they ask" in g.body.split("## Interview notes")[1]


def test_the_target_level_changes_the_plan() -> None:
    kept = {lv: {i.id for i in _level(lv, 8, 90, 30).kept} for lv in LEVELS}
    assert "w1-lld-oop" in kept["sde1"] and "w1-lld-oop" not in kept["senior"]
    assert {"w5-lld-concurrency", "w7-lld-booking", "w4-hld-service", "w9-mock2"} <= kept["sde2"] - kept["sde1"]
    assert {"w8-hld-reliability", "w7-hld-outbox", "w11-hld-payments"} <= kept["senior"] - kept["sde2"]
    content = prep.get_prep()
    assert schedule.summary(content, _level("sde1", 26).kept)["designs"] == 2  # a short look at HLD, at any length
    # 3 months at the suggested time: only a few extras are left out. One more week takes the whole syllabus.
    assert len(_level("sde2", 12).left_out) <= 15 and all(i.priority == 3 for i in _level("sde2", 12).left_out)
    assert not _level("sde2", 13).left_out
    # Ids saved before the three levels still work.
    assert {i.id for i in _level("staff", 8).kept} == {i.id for i in _level("senior", 8).kept}
    assert {i.id for i in _level("sde2-senior", 8).kept} == {i.id for i in _level("sde2", 8).kept}


def test_new_to_a_track_is_taught_before_it_is_tested() -> None:
    both = {"w1-baseline-code", "w1-baseline-design"}
    assert both <= {i.id for i in _level("sde2", 12).kept}
    assert not both & {i.id for i in _level("sde2", 12, levels={"dsa": "new", "hld": "new"}).kept}
    only_dsa = {i.id for i in _level("sde2", 12, levels={"dsa": "new"}).kept}
    assert "w1-baseline-code" not in only_dsa and "w1-baseline-design" in only_dsa


def test_mocks_have_their_own_days_and_leave_a_week_to_fix_things() -> None:
    content = prep.get_prep()
    mock_ids = set(content.mock_tasks.values())
    for level in LEVELS:
        for weeks in (4, 8, 12, 13):
            for weekday, weekend in ((120, 150), (90, 30), (120, 0), (60, 90)):
                for start in (date(2027, 1, 4), date(2027, 1, 6)):  # a Monday and a Wednesday
                    s = schedule.build(content, start, weeks, weekday, weekend, {}, level)
                    days = [d for w in s.weeks for d in w.days]
                    case = (level, weeks, weekday, weekend, start)
                    placed = [i.id for d in days for i in d.items]
                    assert sorted(placed) == sorted(i.id for i in s.kept), case
                    assert all(len(mock_ids & {i.id for i in d.items}) <= 1 for d in days), case
                    last = max(d.date for d in days if d.mock)
                    assert (s.end - last).days >= 7, case
                    assert not any(d.items or d.mock for d in days if not d.minutes), case
                    for m in mock_ids & set(placed):  # its rounds are on consecutive study days and add up
                        span = [d for d in days if d.mock == m]
                        assert [d.mock_part for d in span] == list(range(1, len(span) + 1)), case
                        assert all(d.mock_minutes <= d.minutes for d in span), case


def test_day_titles_name_what_the_day_holds() -> None:
    content = prep.get_prep()
    for s in (_level("sde2", 12), _level("senior", 4), _level("sde1", 8, 90, 30)):
        for w in s.weeks:
            for d in w.days:
                if d.items:
                    names = {schedule._item_name(content, i) for i in d.items}
                    if d.mock and d.mock_part > 1:
                        names.add(d.title.split(" continued")[0] + " continued")
                    left = d.title.removesuffix(" and more").lower()
                    for n in sorted(names, key=len, reverse=True):
                        left = left.replace(n.lower(), "", 1)
                    assert not left.strip(", "), (d.date, d.title)
                    assert " · " not in d.title and ";" not in d.title
            assert ";" not in w.focus and ":" not in w.focus.replace("Design: ", ""), w.focus


def test_no_weekend_time_is_a_real_answer(client: TestClient) -> None:
    h, uid = _signup(client, "weekdays_only")
    monday = _this_monday()
    p = client.put("/api/prep/plan", headers=h, json={"startDate": monday.isoformat(), "timelineWeeks": 8, "weekendMinutes": 0}).json()
    assert p["weekendMinutes"] == 0 and p["hoursPerWeek"] == 10
    saturday = prep.plan_today(uid, prep.get_plan(uid), now=_at(monday + timedelta(days=5)))
    assert saturday["cards"] == [] and saturday["day"]["title"] == "Day off"  # nothing carries onto a free day
    preview = client.post("/api/prep/plan/preview", headers=h, json={"timelineWeeks": 8, "weekendMinutes": 0}).json()
    assert preview["weekendMinutes"] == 0


def test_a_mock_longer_than_the_day_comes_back_for_its_next_round(client: TestClient) -> None:
    h, uid = _signup(client, "rounds")
    monday = _this_monday()
    client.put("/api/prep/plan", headers=h, json={"startDate": monday.isoformat(), "timelineWeeks": 8, "weekdayMinutes": 90, "weekendMinutes": 30})
    plan = prep.get_plan(uid)
    span = [d for w in schedule.for_plan(plan).weeks for d in w.days if d.mock and d.mock_parts > 1][:2]
    for d in span:
        today = prep.plan_today(uid, plan, now=_at(d.date))
        tasks = next(c for c in today["cards"] if c["kind"] == "tasks")["tasks"]
        mine = [t for t in tasks if t["id"] == d.mock]
        assert len(mine) == 1 and mine[0]["minutes"] == d.mock_minutes and "round" in mine[0]["why"].lower()


def test_items_keep_the_order_and_never_land_on_rest_days() -> None:
    content = prep.get_prep()
    order = [i.id for i in schedule.spine(content)]
    for weeks, wd, we in ((4, 120, 150), (5, 60, 90), (8, 90, 120), (9, 120, 150), (20, 60, 90)):
        s = _sched(weeks, wd, we, start=date(2027, 1, 6))
        placed = [i for w in s.weeks for d in w.days for i in d.items]
        assert sorted(i.id for i in placed) == sorted(i.id for i in s.kept)  # every kept item once
        assert all(not d.items for w in s.weeks for d in w.days if d.off or d.catch_up or d.rest)
        # A mock may wait for the weekend; the rest keep their order. Short lessons have their own test.
        flowing = [i.id for i in placed if not i.long and i.id not in content.condensed]
        assert flowing == [x for x in order if x in set(flowing)]
        assert all(d.day >= 6 or not i.long for w in s.weeks for d in w.days for i in d.items if i.kind == "task"
                   and content.tasks[i.id][1].kind == "mock")


def test_days_carry_about_the_time_the_learner_has() -> None:
    for weeks, wd, we in ((4, 120, 150), (8, 90, 120), (16, 60, 90)):
        s = _sched(weeks, wd, we)
        biggest = max(i.cost for i in s.kept)
        for w in s.weeks:
            for d in w.days:
                load = sum(i.cost for i in d.items if not i.long)
                assert load <= d.minutes * max(1.0, s.need_minutes / s.budget_minutes) + biggest, (weeks, d.date, load)


def test_too_little_time_keeps_the_essentials_and_says_what_would_fit() -> None:
    s = _sched(3, 30, 30)
    assert not s.fits and s.weekday_minutes_needed > 30
    assert all(i.priority == 1 for i in s.kept) and {i.priority for i in s.left_out} >= {2, 3}


def test_comfortable_tracks_skip_their_basics() -> None:
    s = _sched(8, levels={"lld": "comfortable", "dsa": "comfortable"})
    skipped = {i.id for i in s.skipped}
    assert "w1-lld-oop" in skipped and "w1-hld-growth" not in skipped
    assert "two-sum" not in skipped and "contains-duplicate" in skipped  # essentials are never skipped
    assert not skipped & {i.id for i in s.kept}


def test_weeks_cover_every_day_once() -> None:
    plan = {"startDate": "2027-01-06", "timelineWeeks": 5, "weekdayMinutes": 90, "weekendMinutes": 120}
    seen = []
    for n in range(1, prep.n_weeks(plan) + 1):
        a, b = prep.week_dates(plan, n)
        assert b - a == timedelta(days=6) and prep.week_number(plan, b) == n
        seen.append((a, b))
    assert all(seen[i][1] + timedelta(days=1) == seen[i + 1][0] for i in range(len(seen) - 1))
    assert prep.week_number(plan, date(2027, 1, 5)) == 0 and prep.week_number(plan, date(2027, 1, 6)) == 1
    assert prep.week_number(plan, seen[-1][1] + timedelta(days=1)) == len(seen) + 1


def test_preview_shows_what_a_timeline_holds_and_there_is_no_interview_date(client: TestClient) -> None:
    h, _ = _signup(client, "previewer")
    out = client.post("/api/prep/plan/preview", headers=h, json={"timelineWeeks": 4}).json()
    assert out["includes"]["problems"] == 26 and out["fits"] and out["level"] == "sde2" and out["weekdayMinutes"] == 120
    assert any(x["kind"] == "problems" and x["wholePattern"] for x in out["leftOutItems"])
    assert client.get("/api/prep/plan", headers=h).json()["plan"] is None  # a preview saves nothing
    junior = client.post("/api/prep/plan/preview", headers=h, json={"timelineWeeks": 4, "level": "sde1"}).json()
    assert junior["level"] == "sde1" and junior["includes"]["designs"] == 2 < out["includes"]["designs"]
    tight = client.post("/api/prep/plan/preview", headers=h,
                        json={"timelineWeeks": 4, "weekdayMinutes": 30, "weekendMinutes": 30}).json()
    assert not tight["fits"] and tight["weekdayMinutesNeeded"] > 30
    p = client.put("/api/prep/plan", headers=h, json={"timelineWeeks": 8, "interviewDate": "2027-03-01"}).json()
    assert p["timelineWeeks"] == 8 and "interviewDate" not in p
    timelines = client.get("/api/prep/plan", headers=h).json()["timelines"]
    assert [t["weeks"] for t in timelines] == [4, 8, 12, 16, 26]


def test_lesson_blocks_are_checked() -> None:
    """Beginner lessons: blocks close, exercises carry an answer, and Interview notes comes last."""
    from backend.app.content.prep import check_lesson

    good = (
        "## Situation\n\n:::think\nWhere would it go?\n:::\n\n:::qa\n? Why?\nBecause.\n:::\n\n"
        ":::exercise Try it\nDo it.\n```python\nx = 1\n:::\n```\n--- hint\nLook up.\n--- answer\nDone.\n:::\n\n"
        "## Interview notes\n\nShort.\n"
    )
    assert check_lesson("g", good, is_lesson=True) == []
    # A guide in the old format may use no blocks at all.
    assert check_lesson("g", "## One\n\ntext\n", is_lesson=False) == []
    errors = check_lesson("g", good.replace("--- answer\n", "").replace("? Why?", "Why?"), is_lesson=True)
    assert any("no '--- answer'" in e for e in errors) and any("no '? ' question" in e for e in errors)
    assert any("not closed" in e for e in check_lesson("g", ":::think\nopen\n", is_lesson=False))
    assert any("unknown lesson block" in e for e in check_lesson("g", ":::tip\nx\n:::\n", is_lesson=False))
    late = good + "\n## After\n\ntext\n"
    assert any("must be last" in e for e in check_lesson("g", late, is_lesson=True))
    missing = check_lesson("g", "## Only\n\ntext\n", is_lesson=True)
    assert len([e for e in missing if "needs at least one" in e]) == 3 and any("Interview notes" in e for e in missing)


def test_a_key_insight_becomes_one_review_card(client: TestClient) -> None:
    h, uid = _signup(client, "insight")
    client.put("/api/prep/plan", headers=h, json={"startDate": _this_monday().isoformat()})
    out = client.post("/api/prep/problems/subarray-sum-equals-k/attempts", headers=h,
                      json={"minutes": 30, "result": "hint", "note": "dict of running totals; negatives break a window"}).json()
    assert out["insightCard"] is True
    again = client.post("/api/prep/problems/subarray-sum-equals-k/attempts", headers=h,
                        json={"minutes": 20, "result": "clean", "note": "count seen[s - k] before adding s"}).json()
    assert again["insightCard"] is False  # one card per problem
    silent = client.post("/api/prep/problems/two-sum/attempts", headers=h, json={"minutes": 10, "result": "clean"}).json()
    assert silent["insightCard"] is False

    from backend.app.routers.review import present
    from backend.app.services import review

    item = review.get_item(uid, "ki:subarray-sum-equals-k")
    card = present(item, uid)
    assert card["topicId"] == "dsa-prefix-sums" and card["userMade"] is True
    assert "Subarray Sum Equals K" in card["prompt"] and "seen[s - k]" in card["back"]  # the latest line
    assert "Prefix sums" in card["back"]


def test_drills_and_mocks_follow_the_learners_own_timeline(client: TestClient) -> None:
    """A 1-month plan reaches its patterns much sooner than the 12-week order, and leaves some out: drills and the
    mock's DSA round draw only from patterns this plan has reached, never from ones it leaves out."""
    from backend.app.services import prep as prep_service, schedule

    content = load_prep()
    h, uid = _signup(client, "monther")
    start = _this_monday() - timedelta(weeks=2)
    assert client.put("/api/prep/plan", headers=h, json={"startDate": start.isoformat(), "timelineWeeks": 4}).status_code == 200
    plan = prep_service.get_plan(uid)
    in_plan = {content.problems[i.id][0].id for i in schedule.for_plan(plan).kept if i.kind == "problem"}
    left_out = {p.id for p in content.dsa.patterns} - in_plan
    assert left_out  # a month cannot hold every pattern

    met = prep_service.patterns_met(plan, prep_service.user_today(uid))
    late_12_week = [p.id for p in content.dsa.patterns if p.id in met and p.week > 3]
    assert late_12_week  # two weeks into a month covers patterns the 12-week order reaches only after week 3

    s = client.post("/api/prep/drills/sessions", headers=h, json={}).json()
    assert s["patterns"] == len(met)
    assert {content.drills[i["itemId"]].pattern for i in s["items"]} <= set(met)

    # The mock sits on its own day in this plan: its pool is what the plan has reached by then.
    mock_day = prep_service.item_date(plan, content.mock_tasks["mock-1"])
    by_mock = set(prep_service.patterns_met(plan, max(mock_day, prep_service.user_today(uid))))
    for _ in range(5):
        run = client.post("/api/prep/mocks/mock-1/runs", headers=h).json()
        picked = [r["problem"]["id"] for r in run["rounds"] if r.get("problem")]
        assert picked and all(content.problems[p][0].id in by_mock - left_out for p in picked)


def test_a_plan_has_the_short_lesson_or_the_full_ones_never_both() -> None:
    content = load_prep()
    assert set(content.condensed) == {"s-lld-patterns", "s-hld-tour"} and not check_prep(content)
    used = set()
    for level in LEVELS:
        for weeks in (3, 4, 6, 8, 12, 20):
            for weekday, weekend in ((120, 150), (90, 30)):
                kept = {i.id for i in _level(level, weeks, weekday, weekend).kept}
                for cid, c in content.condensed.items():
                    if cid in kept:
                        used.add(cid)
                        assert not kept & set(c.condenses), (level, weeks, cid)
    assert used == set(content.condensed)


def test_finishing_today_does_not_pull_in_a_second_day_of_leftovers(client: TestClient) -> None:
    h, uid = _signup(client, "enough_for_today")
    monday = _this_monday()
    client.put("/api/prep/plan", headers=h, json={"startDate": monday.isoformat(), "timelineWeeks": 12, "weekdayMinutes": 90})
    plan = prep.get_plan(uid)
    now = _at(monday + timedelta(days=1))
    before = prep.plan_today(uid, plan, now=now)
    assert before["day"]["waiting"] and len(before["day"]["waiting"]) <= prep.WAITING_SHOWN
    shown = {i["id"] for c in before["cards"] for i in c.get("problems", []) + c.get("tasks", [])}
    assert not shown & {i["id"] for i in before["day"]["waiting"]}
    for c in before["cards"]:
        for p in c.get("problems", []):
            prep.log_attempt(uid, p["id"], 25, "clean", None, None, now=now)
        for t in c.get("tasks", []):
            prep.set_task(uid, t["id"], True, None, None, now=now)
    after = prep.plan_today(uid, plan, now=now)
    assert after["cards"] == []
    # What did not fit is still there to pick up, but not part of today.
    assert [i["id"] for i in after["day"]["waiting"]] == [i["id"] for i in before["day"]["waiting"]]
    assert all(i["why"] == "Left from Monday" for i in after["day"]["waiting"])
