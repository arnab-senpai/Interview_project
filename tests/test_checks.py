"""Baselines and checkpoints have a page of their own, and mocks a place to answer."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from backend.app.content.prep import get_prep
from backend.app.db.database import get_conn
from backend.app.services import checks, prep, schedule


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("SYSTEMCRAFT_DB_PATH", str(tmp_path / "checks.db"))
    monkeypatch.setenv("SYSTEMCRAFT_JWT_SECRET", "c" * 48)
    from backend.app.main import create_app

    with TestClient(create_app()) as c:
        yield c


def _learner(client: TestClient, name: str, plan: bool = True) -> tuple[dict[str, str], str]:
    r = client.post("/api/auth/register", json={"username": name, "password": "correct-horse-1"}).json()
    h = {"Authorization": f"Bearer {r['accessToken']}"}
    if plan:
        client.put("/api/prep/plan", headers=h, json={"timelineWeeks": 4, "level": "sde1"})
    with get_conn() as conn:
        uid = conn.execute("SELECT id FROM users WHERE username = ?", (name,)).fetchone()["id"]
    return h, uid


def _start(client: TestClient, h: dict[str, str], check: str) -> dict[str, Any]:
    r = client.post(f"/api/prep/checks/{check}/runs", headers=h)
    assert r.status_code == 201, r.text
    return r.json()


def test_every_check_task_opens_a_page_with_questions() -> None:
    content = get_prep()
    tasks = [t for w in content.plan.weeks for t in w.tasks if t.kind == "check"]
    assert tasks and all(content.task_json(t.id)["checkId"] in content.checks for t in tasks)


def test_a_check_picks_unseen_problems_and_hides_their_pattern(client: TestClient) -> None:
    h, uid = _learner(client, "check-pick")
    run = _start(client, h, "assessment-1")
    problems = [i["problem"] for i in run["items"]]
    assert len({p["id"] for p in problems}) == 2 and all(p["difficulty"] == "medium" for p in problems)
    assert all(p["patternTitle"] is None and p["primerId"] is None for p in problems)
    planned = set(schedule.for_plan(prep.get_plan(uid)).item_week)
    assert not planned & {p["id"] for p in problems}, "a short plan leaves other problems to pick from"
    assert _start(client, h, "assessment-1")["id"] == run["id"], "coming back keeps the same questions"


def test_answers_are_kept_and_finishing_logs_the_attempt_and_ticks_the_task(client: TestClient) -> None:
    h, uid = _learner(client, "check-finish")
    run = _start(client, h, "checkpoint-2")
    pid = run["items"][0]["problem"]["id"]
    url = f"/api/prep/check-runs/{run['id']}"
    body = {"answers": {"problem": {"text": "def f(): ...", "seconds": 600}}}
    assert client.put(f"{url}/answers", headers=h, json=body).status_code == 200
    assert client.get(url, headers=h).json()["items"][0]["answer"] == {"text": "def f(): ...", "seconds": 600}
    assert client.post(f"{url}/finish", headers=h, json={"results": {"problem": "clean"}, "seconds": 900}).status_code == 400
    done = client.post(f"{url}/finish", headers=h, json={"results": {"problem": "clean", "templates": "hint"}, "seconds": 900}).json()
    assert done["finished"] and done["confidence"] == "ok" and done["after"]
    assert done["items"][0]["problem"]["patternTitle"], "the pattern shows once the check is over"
    assert [a["minutes"] for a in prep.problem_attempts(uid, pid)] == [10]
    assert prep._tasks_done(uid)["w7-cp2"]["confidence"] == "ok"
    assert client.put(f"{url}/answers", headers=h, json=body).status_code == 409
    assert client.post(f"{url}/finish", headers=h, json={"results": {"problem": "clean", "templates": "hint"}, "seconds": 9}).status_code == 409
    assert len(prep.problem_attempts(uid, pid)) == 1


def test_the_design_baseline_is_there_to_compare_with_and_keeps_the_reference_shut(client: TestClient) -> None:
    h, _ = _learner(client, "check-design")
    run = _start(client, h, "baseline-design")
    item = run["items"][0]
    assert [p["id"] for p in item["parts"]][0] == "requirements" and "reference" not in item["parts"][0]
    url = f"/api/prep/check-runs/{run['id']}"
    bad = client.put(f"{url}/answers", headers=h, json={"answers": {"design": {"parts": {"nope": "x"}}}})
    assert bad.status_code == 400
    client.put(f"{url}/answers", headers=h, json={"answers": {"design": {"parts": {"api": "POST /links"}, "seconds": 60}}})
    assert client.get("/api/prep/designs/url-shortener", headers=h).json()["baselines"] == []
    client.post(f"{url}/finish", headers=h, json={"results": {"design": "hint"}, "seconds": 1700})
    past = client.get("/api/prep/designs/url-shortener", headers=h).json()["baselines"]
    assert [b["id"] for b in past] == [run["id"]]


def test_another_learner_cannot_open_or_write_a_run(client: TestClient) -> None:
    h, _ = _learner(client, "check-owner")
    other, _ = _learner(client, "check-other")
    run = _start(client, h, "baseline-code")
    url = f"/api/prep/check-runs/{run['id']}"
    assert client.get(url, headers=other).status_code == 404
    assert client.put(f"{url}/answers", headers=other, json={"answers": {}}).status_code == 404
    assert client.post(f"{url}/finish", headers=other, json={"results": {"problem": "clean"}, "seconds": 1}).status_code == 404


def test_confidence_counts_what_was_solved() -> None:
    assert checks.confidence({"a": "clean", "b": "clean"}) == "solid"
    assert checks.confidence({"a": "clean", "b": "failed"}) == "ok"
    assert checks.confidence({"a": "hint", "b": "solution"}) == "shaky"


def test_mock_answers_are_saved_and_the_pattern_shows_after_scoring(client: TestClient) -> None:
    h, _ = _learner(client, "mock-answers")
    other, _ = _learner(client, "mock-other")
    run = client.post("/api/prep/mocks/mock-1/runs", headers=h).json()
    dsa, hld = run["rounds"]
    assert dsa["problem"]["patternTitle"] is None and dsa["parts"] is None
    assert [p["id"] for p in hld["parts"]] == ["requirements", "estimates", "api", "data", "design", "deep-dives"]
    base = f"/api/prep/mock-runs/{run['id']}"
    assert client.put(f"{base}/rounds/dsa/answer", headers=h, json={"text": "code", "seconds": 5}).status_code == 200
    assert client.put(f"{base}/rounds/hld/answer", headers=h, json={"parts": {"api": "GET /x"}, "seconds": 7}).status_code == 200
    assert client.put(f"{base}/rounds/dsa/answer", headers=other, json={"text": "x"}).status_code == 404
    assert client.put(f"{base}/rounds/dsa/answer", headers=h, json={"text": "x" * 20_001}).status_code == 413
    rounds = client.get(base, headers=h).json()["rounds"]
    assert rounds[0]["answer"] == {"text": "code", "seconds": 5} and rounds[1]["answer"]["parts"] == {"api": "GET /x"}
    # The interviewer reads the answer, without the pattern's name until they have scored.
    seen = client.get(f"/api/mock-review/{run['shareToken']}").json()["rounds"][0]
    assert seen["answer"]["text"] == "code" and seen["problem"]["patternTitle"] is None
    scores = {d["id"]: 3 for d in dsa["rubric"]}
    scored = client.put(f"{base}/rounds/dsa", headers=h, json={"scores": scores}).json()
    assert scored["rounds"][0]["problem"]["patternTitle"]
    assert client.get(f"/api/mock-review/{run['shareToken']}").json()["rounds"][0]["problem"]["patternTitle"] is None


def test_mixed_problems_hide_their_pattern_until_logged(client: TestClient) -> None:
    h, _ = _learner(client, "mixed-weeks", plan=False)
    client.put("/api/prep/plan", headers=h, json={"timelineWeeks": 26, "level": "sde2"})
    content = get_prep()
    found = None
    for n in range(1, 27):
        for d in client.get(f"/api/prep/week?n={n}", headers=h).json()["days"]:
            for i in d["items"]:
                if i["type"] == "problem" and content.is_mixed(i["id"]):
                    assert i["patternTitle"] is None
                    assert "mixed practice" in d["title"].lower() or "and more" in d["title"]
                    found = found or (n, i["id"])
    assert found
    logged = client.post(f"/api/prep/problems/{found[1]}/attempts", headers=h, json={"minutes": 20, "result": "clean"}).json()
    title = content.problems[found[1]][0].title
    assert logged["patternTitle"] == title
    days = client.get(f"/api/prep/week?n={found[0]}", headers=h).json()["days"]
    assert [i["patternTitle"] for d in days for i in d["items"] if i.get("id") == found[1]] == [title]


# ---------- online assessments ----------

def test_time_review_says_where_the_time_went() -> None:
    check = get_prep().checks["assessment-2"]  # 15, 35 and 35 minutes

    def review(first: int, second: int, third: int, results: str) -> str:
        names = {"c": "clean", "f": "failed"}
        answers = {k: {"seconds": m * 60} for k, m in zip(("first", "second", "third"), (first, second, third))}
        total = (first + second + third) * 60
        return " ".join(checks.time_review(check, answers, dict(zip(answers, (names[r] for r in results))), total))

    assert "Question 2 took 65 minutes, and question 3 got 10" in review(15, 65, 10, "cff")
    assert "Question 3 took 60 minutes and stayed open" in review(10, 18, 60, "ccf")
    assert "hardly opened question 3" in review(20, 45, 1, "ccf")
    assert "All solved with 25 minutes left" in review(10, 25, 30, "ccc")
    assert "5 minutes over" in review(15, 40, 40, "ccc")
    assert "about as planned" in review(15, 35, 35, "ccc")


def test_an_assessment_ends_with_a_review_and_its_note_opens_the_next(client: TestClient) -> None:
    h, uid = _learner(client, "assessed")
    assert client.get("/api/prep/checks/assessment-1", headers=h).json()["lastNote"] is None
    run = _start(client, h, "assessment-1")
    url = f"/api/prep/check-runs/{run['id']}"
    assert run["assessment"] and run["review"] is None
    assert client.put(f"{url}/note", headers=h, json={"note": "too early"}).status_code == 400
    client.put(f"{url}/answers", headers=h, json={"answers": {"first": {"text": "x", "seconds": 4800}, "second": {"text": "", "seconds": 300}}})
    done = client.post(f"{url}/finish", headers=h, json={"results": {"first": "clean", "second": "failed"}, "seconds": 5100}).json()
    assert "Question 1 took 80 minutes, and question 2 got 5" in done["review"][0]
    assert client.put(f"{url}/note", headers=h, json={"note": " Read both first. "}).status_code == 200
    assert client.get(url, headers=h).json()["note"] == "Read both first."
    assert client.get("/api/prep/checks/assessment-3", headers=h).json()["lastNote"] == "Read both first."
    assert client.get("/api/prep/checks/checkpoint-2", headers=h).json()["lastNote"] is None


def test_assessments_have_two_or_three_problems_from_week_four_on() -> None:
    content = get_prep()
    sets = [c for c in content.checks.values() if c.assessment]
    assert len(sets) == 4
    for c in sets:
        assert c.minutes == 90 and 2 <= len(c.items) <= 3 and all(i.kind == "problem" for i in c.items)
        assert content.tasks[content.check_tasks[c.id]][0] >= 4
