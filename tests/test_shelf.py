"""The Engineer's shelf: content checks, the shelf API, and that highlights, cards and notes work on an entry."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.app.content.prep import SHELF_SECTIONS, check_shelf, load_prep


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("SYSTEMCRAFT_DB_PATH", str(tmp_path / "shelf.db"))
    monkeypatch.setenv("SYSTEMCRAFT_JWT_SECRET", "s" * 48)
    from backend.app.main import create_app
    from backend.app.services.guest import guest_limiter

    guest_limiter.reset()
    with TestClient(create_app()) as c:
        yield c


def _signup(client: TestClient, username: str) -> dict[str, str]:
    res = client.post("/api/auth/register", json={"username": username, "password": "strongpassword123"})
    assert res.status_code == 201, res.text
    return {"Authorization": f"Bearer {res.json()['accessToken']}"}


def test_shelf_content_is_complete() -> None:
    content = load_prep()
    shelf = [g for g in content.guides.values() if g.meta.read]
    assert len(shelf) >= 30
    assert check_shelf(content) == []
    types = {g.meta.read.type for g in shelf}
    assert {"paper", "article", "postmortem"} <= types
    # Every plan week that teaches new HLD (2 to 11) has something on the shelf.
    weeks = {w for g in shelf for w in g.meta.read.weeks}
    assert set(range(1, 12)) <= weeks
    for g in shelf:
        assert g.meta.read.url.startswith("https://")
        assert [l.strip() for l in g.body.splitlines() if l.startswith("## ")] == SHELF_SECTIONS


def test_shelf_check_catches_bad_links() -> None:
    content = load_prep()
    g = next(g for g in content.guides.values() if g.meta.read and g.meta.read.designs)
    g.meta.read.designs.append("no-such-design")
    g.meta.read.topics.append("no-such-chapter")
    errors = check_shelf(content, topic_ids={"caching-and-stampede"})
    assert any("no-such-design" in e for e in errors)
    assert any("no-such-chapter" in e for e in errors)


def test_shelf_api_read_state_counts_and_filter(client: TestClient) -> None:
    h = _signup(client, "shelfreader")
    items = client.get("/api/prep/shelf", headers=h).json()["items"]
    assert len(items) >= 30
    first = items[0]
    assert first["read"]["url"].startswith("https://") and first["readOn"] is None
    assert [min(i["read"]["weeks"]) for i in items] == sorted(min(i["read"]["weeks"]) for i in items)

    gid = "shelf-memcache-facebook"
    on = client.put(f"/api/prep/shelf/{gid}/read", headers=h, json={"read": True}).json()
    assert on["readOn"]
    # A passage pasted from the original is a highlight on the entry; it can become a review card.
    hl = client.post("/api/highlights", headers=h, json={
        "guideId": gid, "anchor": "original", "quote": "only one client may refill a key while it holds a lease"}).json()["highlight"]
    assert client.put(f"/api/highlights/{hl['id']}/card", headers=h, json={"cloze": "lease"}).status_code == 200
    client.post("/api/notes", headers=h, json={"sourceKind": "guide", "sourceId": gid, "contentMd": "Leases = one refill."})

    item = next(i for i in client.get("/api/prep/shelf", headers=h).json()["items"] if i["id"] == gid)
    assert (item["highlights"], item["cards"], item["notes"]) == (1, 1, 1)
    assert item["readOn"] == on["readOn"]

    # For one chapter: by topic id, or by the guide a path chapter is made of.
    cache = client.get("/api/prep/shelf", headers=h, params={"for": "caching-and-stampede"}).json()["items"]
    assert gid in [i["id"] for i in cache]
    cap = client.get("/api/prep/shelf", headers=h, params={"for": "hld-cap-pacelc"}).json()["items"]
    assert "shelf-abadi-pacelc" in [i["id"] for i in cap]
    design = client.get("/api/prep/shelf", headers=h, params={"for": "key-value-store"}).json()["items"]
    assert "shelf-dynamo" in [i["id"] for i in design]

    off = client.put(f"/api/prep/shelf/{gid}/read", headers=h, json={"read": False}).json()
    assert off["readOn"] is None
    assert client.put("/api/prep/shelf/dsa-sliding-window/read", headers=h, json={"read": True}).status_code == 404


def test_shelf_entry_opens_as_a_guide(client: TestClient) -> None:
    h = _signup(client, "shelfguide")
    g = client.get("/api/prep/guides/shelf-dynamo", headers=h).json()
    assert g["track"] == "shelf" and g["kind"] == "reading"
    assert g["read"]["designs"] == ["key-value-store"]
    assert "## Key ideas" in g["body"] and g["readOn"] is None
