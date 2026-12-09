"""Concept scenes in LLD guides: the files load, each is placed by its guide, and broken scenes are caught."""

from __future__ import annotations

import copy
from pathlib import Path

import pytest
import yaml
from fastapi.testclient import TestClient
from pydantic import ValidationError

from backend.app.content.prep import PREP_DIR, check_prep, load_prep
from backend.app.content.scenes import Scene



@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("SYSTEMCRAFT_DB_PATH", str(tmp_path / "scenes.db"))
    monkeypatch.setenv("SYSTEMCRAFT_JWT_SECRET", "s" * 48)
    from backend.app.main import create_app

    with TestClient(create_app()) as c:
        yield c


def _signup(client: TestClient, username: str) -> dict[str, str]:
    res = client.post("/api/auth/register", json={"username": username, "password": "strongpassword123"})
    assert res.status_code == 201, res.text
    return {"Authorization": f"Bearer {res.json()['accessToken']}"}


def _scene(sid: str) -> dict:
    return yaml.safe_load((PREP_DIR / "scenes" / f"{sid}.yaml").read_text(encoding="utf-8"))


def test_week_one_scenes_load_and_are_placed_once() -> None:
    content = load_prep()
    assert {"oop-polymorphism", "oop-encapsulation", "composition-notifier"} <= set(content.scenes)
    assert content.guides["lld-oop-pillars"].scene_ids == ["oop-encapsulation", "oop-polymorphism"]
    assert not [e for e in check_prep(content) if "scene" in e]
    for sc in content.scenes.values():
        assert any(s.predict for s in sc.steps), f"{sc.id}: every scene asks the reader to predict once"


def test_guide_api_sends_the_scenes_it_places(client: TestClient) -> None:
    h = _signup(client, "scenereader")
    g = client.get("/api/prep/guides/lld-oop-pillars", headers=h).json()
    assert set(g["scenes"]) == {"oop-polymorphism", "oop-encapsulation"}
    poly = g["scenes"]["oop-polymorphism"]
    assert poly["narrowGrid"] == [3, 3] and poly["steps"][2]["send"][0]["from"] == "fn"
    assert client.get("/api/prep/guides/dsa-arrays-hashing", headers=h).json()["scenes"] == {}


@pytest.mark.parametrize(
    "break_it, message",
    [
        (lambda d: d["steps"][2]["send"].__setitem__(0, {"from": "fn", "to": "truck", "label": "x"}), "needs a link"),
        (lambda d: d["steps"][0].__setitem__("code", [99]), "outside the code"),
        (lambda d: d["steps"][0]["show"].append("ghost"), "unknown actor"),
        (lambda d: d["cast"][2].__setitem__("at", [1, 0]), "share a cell"),
        (lambda d: d["steps"][1]["predict"].__setitem__("answer", 5), "predict answer"),
        (lambda d: d["cast"][0].__setitem__("at", [7, 0]), "outside the wide grid"),
    ],
)
def test_scene_validation_catches_mistakes(break_it, message: str) -> None:
    data = copy.deepcopy(_scene("oop-polymorphism"))
    Scene.model_validate(data)
    break_it(data)
    with pytest.raises(ValidationError, match=message):
        Scene.model_validate(data)


def test_lint_catches_a_scene_its_guide_does_not_place() -> None:
    content = load_prep()
    content.scenes["oop-polymorphism"].guide = "lld-solid"
    errors = check_prep(content)
    assert any("places scene oop-polymorphism, which belongs to guide lld-solid" in e for e in errors)
    assert any("scene oop-polymorphism: guide lld-solid must place it exactly once" in e for e in errors)
