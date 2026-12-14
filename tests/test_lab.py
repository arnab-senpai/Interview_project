"""Failure lab: drills load and are consistent, broken drills are caught, and runs are saved per user."""

from __future__ import annotations

import copy
from pathlib import Path

import pytest
import yaml
from fastapi.testclient import TestClient
from pydantic import ValidationError

from backend.app.content.lab import LAB_DIR, Drill, load_lab


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("SYSTEMCRAFT_DB_PATH", str(tmp_path / "lab.db"))
    monkeypatch.setenv("SYSTEMCRAFT_JWT_SECRET", "s" * 48)
    from backend.app.main import create_app

    with TestClient(create_app()) as c:
        yield c


def _signup(client: TestClient, username: str) -> dict[str, str]:
    res = client.post("/api/auth/register", json={"username": username, "password": "strongpassword123"})
    assert res.status_code == 201, res.text
    return {"Authorization": f"Bearer {res.json()['accessToken']}"}


def _raw(did: str) -> dict:
    return yaml.safe_load((LAB_DIR / f"{did}.yaml").read_text(encoding="utf-8"))


def test_first_drills_load_with_sources() -> None:
    lab = load_lab()
    assert {"waf-rule-cpu", "cache-feedback-loop", "lease-retry-storm"} <= set(lab)
    for d in lab.values():
        assert d.source.url.startswith("https://"), d.id
        assert sum(o.correct for o in d.diagnose.options) == 1


@pytest.mark.parametrize(
    "break_it, message",
    [
        (lambda d: d["actions"][0]["effects"].__setitem__(0, {"set": "station.nope.servers", "to": 3}), "unknown station"),
        (lambda d: d["actions"][0]["effects"].__setitem__(0, {"set": "station.edge.colour", "to": 3}), "no parameter colour"),
        (lambda d: d["diagnose"]["options"][0].__setitem__("correct", True), "exactly one correct"),
        (lambda d: d["faults"][0].__setitem__("at", 5), "30s of normal running"),
        (lambda d: d["checks"][0]["plan"].append({"at": 1, "action": "teleport"}), "unknown action"),
        (lambda d: d["charts"].append({"metric": "station.edge.vibes", "label": "x", "unit": "%"}), "not recorded"),
        (lambda d: d["system"]["flows"][0]["path"].append({"station": "ghost"}), "unknown station"),
    ],
)
def test_broken_drills_are_caught(break_it, message: str) -> None:
    raw = copy.deepcopy(_raw("waf-rule-cpu"))
    break_it(raw)
    with pytest.raises(ValidationError, match=message):
        Drill.model_validate(raw)


def test_runs_are_saved_per_user(client: TestClient) -> None:
    h = _signup(client, "oncall")
    other = _signup(client, "bystander")
    listing = client.get("/api/lab/drills", headers=h).json()["drills"]
    assert [d["id"] for d in listing][0] == "waf-rule-cpu"  # warm-up first
    assert all(d["runs"] == 0 and not d["solved"] for d in listing)

    detail = client.get("/api/lab/drills/waf-rule-cpu", headers=h).json()
    assert "checks" not in detail["drill"]  # the winning plan stays out of the client
    assert detail["drill"]["system"]["stations"][0]["serviceMs"] == 3

    run = {"resolved": True, "simSec": 160, "actions": [{"id": "kill-waf", "at": 95, "ok": True}],
           "diagnosisCorrect": True, "diagnosisTries": 1, "hintsUsed": 0}
    res = client.post("/api/lab/drills/waf-rule-cpu/runs", json=run, headers=h)
    assert res.status_code == 201, res.text
    assert res.json()["solved"] and res.json()["bestSec"] == 160
    slower = {**run, "simSec": 700}
    client.post("/api/lab/drills/waf-rule-cpu/runs", json=slower, headers=h)
    mine = {d["id"]: d for d in client.get("/api/lab/drills", headers=h).json()["drills"]}
    assert mine["waf-rule-cpu"]["runs"] == 2 and mine["waf-rule-cpu"]["bestSec"] == 160
    theirs = {d["id"]: d for d in client.get("/api/lab/drills", headers=other).json()["drills"]}
    assert theirs["waf-rule-cpu"]["runs"] == 0

    bad = {**run, "actions": [{"id": "teleport", "at": 1, "ok": True}]}
    assert client.post("/api/lab/drills/waf-rule-cpu/runs", json=bad, headers=h).status_code == 422
    assert client.get("/api/lab/drills/nope", headers=h).status_code == 404
    assert client.get("/api/lab/drills").status_code == 401
