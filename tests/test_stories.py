"""The story bank for behavioural rounds: each story is a note, and the plan and the mock use it."""

from __future__ import annotations

from datetime import date
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.app.content.prep import get_prep
from backend.app.services import schedule, stories


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("SYSTEMCRAFT_DB_PATH", str(tmp_path / "stories.db"))
    monkeypatch.setenv("SYSTEMCRAFT_JWT_SECRET", "s" * 48)
    from backend.app.main import create_app

    with TestClient(create_app()) as c:
        yield c


def _login(client: TestClient, name: str) -> dict[str, str]:
    r = client.post("/api/auth/register", json={"username": name, "password": "correct-horse-1"}).json()
    return {"Authorization": f"Bearer {r['accessToken']}"}


def _story(client: TestClient, h: dict[str, str], story_id: str) -> dict:
    return next(s for s in client.get("/api/prep/stories", headers=h).json()["stories"] if s["id"] == story_id)


FULL = {"situation": "Night batch for 40 banks.", "task": "Mine to fix.", "action": "1. Measured\n2. Cut the scan",
        "result": "4 h to 25 min.", "lesson": "I measure first."}


def test_every_story_names_values_of_both_companies() -> None:
    bank = get_prep().stories
    assert bank and bank.target == 6
    assert all(s.values.get("amazon") and s.values.get("atlassian") for s in bank.stories)


def test_a_story_is_saved_as_a_note_and_read_back(client: TestClient) -> None:
    h = _login(client, "asha")
    assert client.get("/api/prep/stories").status_code == 401
    assert client.get("/api/prep/stories", headers=h).json()["ready"] == 0
    part = {"situation": FULL["situation"]}
    assert client.put("/api/prep/stories/failure", headers=h, json={"answers": part}).json() == {"saved": True}
    s = _story(client, h, "failure")
    assert s["answers"] == part and s["started"] and not s["ready"]
    client.put("/api/prep/stories/failure", headers=h, json={"answers": FULL})
    s = _story(client, h, "failure")
    assert s["answers"] == FULL and s["ready"]
    assert client.get("/api/prep/stories", headers=h).json()["ready"] == 1
    note = client.get("/api/notes/story-failure", headers=h).json()["note"]
    assert "## Situation\n\nNight batch" in note["contentMd"] and note["tags"] == ["story"]
    # Nobody else sees it.
    assert client.get("/api/prep/stories", headers=_login(client, "ravi")).json()["ready"] == 0


def test_saving_keeps_what_was_added_in_notes(client: TestClient) -> None:
    h = _login(client, "asha")
    client.put("/api/prep/stories/failure", headers=h, json={"answers": FULL})
    note = client.get("/api/notes/story-failure", headers=h).json()["note"]
    client.put("/api/notes/story-failure", headers=h, json={
        "title": "The night batch", "contentMd": "Ask Meera for the numbers.\n\n" + note["contentMd"], "tags": ["story", "amazon"], "pinned": True})
    client.put("/api/prep/stories/failure", headers=h, json={"answers": {**FULL, "result": "4 h to 20 min."}})
    after = client.get("/api/notes/story-failure", headers=h).json()["note"]
    assert after["contentMd"].startswith("Ask Meera") and "20 min" in after["contentMd"] and "25 min" not in after["contentMd"]
    assert (after["title"], after["tags"], after["pinned"]) == ("The night batch", ["amazon", "story"], True)


def test_a_heading_inside_an_answer_does_not_move_text(client: TestClient) -> None:
    h = _login(client, "asha")
    client.put("/api/prep/stories/failure", headers=h, json={"answers": {"situation": "One\n## What changed\nTwo"}})
    assert _story(client, h, "failure")["answers"] == {"situation": "One\nWhat changed\nTwo"}


def test_bad_saves_are_refused(client: TestClient) -> None:
    h = _login(client, "asha")
    assert client.put("/api/prep/stories/nope", headers=h, json={"answers": FULL}).status_code == 404
    long = {"situation": "x" * (stories.MAX_CHARS + 1)}
    assert client.put("/api/prep/stories/failure", headers=h, json={"answers": long}).status_code == 413


@pytest.mark.parametrize("level", ["sde1", "sde2", "senior"])
def test_stories_are_spread_over_the_plan(level: str) -> None:
    content = get_prep()

    def days(weeks: int) -> dict[str, date]:
        s = schedule.build(content, date(2027, 1, 4), weeks, 120, 150, {}, level)
        return {i.id: d.date for w in s.weeks for d in w.days for i in d.items}

    assert {"w2-behavioral", "w4-stories"} <= set(days(4))
    full = days(12)
    on = [full[t] for t in ("w2-behavioral", "w4-stories", "w7-project", "w8-behavioral", "w9-behavioral", "w11-mock-behavioral")]
    assert on == sorted(on) and (on[0] - date(2027, 1, 4)).days <= 14
    assert all((b - a).days >= 5 for a, b in zip(on, on[1:]))


def test_the_behavioural_mock_takes_notes_as_text(client: TestClient) -> None:
    h = _login(client, "asha")
    run = client.post("/api/prep/mocks/mock-behavioral/runs", headers=h).json()
    r = run["rounds"][0]
    assert r["kind"] == "behavioral" and not r["parts"] and len(r["rubric"]) == 4
