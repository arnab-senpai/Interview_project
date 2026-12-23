"""The outside readings are gone from the app, but what a learner saved on one still opens and says where it came from."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.app.content.prep import load_prep
from backend.app.db.database import get_conn

GID = "shelf-memcache-facebook"


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("SYSTEMCRAFT_DB_PATH", str(tmp_path / "retired.db"))
    monkeypatch.setenv("SYSTEMCRAFT_JWT_SECRET", "s" * 48)
    from backend.app.main import create_app

    with TestClient(create_app()) as c:
        yield c


def test_retired_readings_are_not_guides() -> None:
    content = load_prep()
    assert len(content.retired_readings) == 41
    assert not set(content.retired_readings) & set(content.guides)


def test_saved_work_on_a_removed_reading_survives(client: TestClient) -> None:
    res = client.post("/api/auth/register", json={"username": "reader", "password": "strongpassword123"})
    h = {"Authorization": f"Bearer {res.json()['accessToken']}"}
    title = load_prep().retired_readings[GID].title

    # A highlight made on a guide, moved to the removed reading: the state of a learner who marked it before.
    hl = client.post("/api/highlights", headers=h, json={
        "guideId": "dsa-sliding-window", "anchor": "original", "quote": "only one client may refill a key"}).json()["highlight"]
    with get_conn() as conn:
        conn.execute("UPDATE user_highlights SET guide_id = ? WHERE id = ?", (GID, hl["id"]))
    assert client.put(f"/api/highlights/{hl['id']}/card", headers=h, json={"cloze": "refill"}).status_code == 200
    client.post("/api/notes", headers=h, json={"sourceKind": "guide", "sourceId": GID, "contentMd": "Leases = one refill."})

    items = client.get("/api/notes/notebook", headers=h).json()["items"]
    assert {(i["type"], i["sourceLabel"]) for i in items} == {("highlight", title), ("note", title)}
    with get_conn() as conn:  # cards come due the day after they are made
        conn.execute("UPDATE review_items SET due_at = '2020-01-01T00:00:00+00:00'")
    assert title in client.get("/api/review/queue", headers=h).text

    # The links on them open a page that points to the original; the reading takes no new marks and isn't listed.
    gone = client.get(f"/api/prep/guides/{GID}", headers=h).json()
    assert gone["retired"] and gone["title"] == title and gone["url"].startswith("https://")
    assert GID not in [g["id"] for g in client.get("/api/prep/guides", headers=h).json()["guides"]]
    assert client.post("/api/highlights", headers=h, json={"guideId": GID, "quote": "x y"}).status_code == 404
    assert client.get("/api/prep/guides/no-such-guide", headers=h).status_code == 404
