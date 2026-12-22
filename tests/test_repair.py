"""Broken projects: each starts with exactly the planned failures, and the reference fix passes everything."""

from __future__ import annotations

import io
import re
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.app.content.prep import get_prep
from backend.app.services import repair

PROJECTS = sorted(get_prep().repair)


def _failing(folder: Path) -> set[str]:
    """Run the project's tests as the learner does. Returns the names of the tests that fail."""
    r = subprocess.run([sys.executable, "-B", "-m", "unittest"], cwd=folder, capture_output=True, text=True, timeout=60)
    ran = re.search(r"^Ran (\d+) tests", r.stderr, re.M)
    assert ran and int(ran.group(1)) > 0, r.stderr
    return set(re.findall(r"^(?:FAIL|ERROR): (test_\w+)", r.stderr, re.M))


def _unpack(project_id: str, tmp_path: Path) -> Path:
    zipfile.ZipFile(io.BytesIO(get_prep().repair[project_id].zip())).extractall(tmp_path)
    return tmp_path / project_id


@pytest.mark.parametrize("project_id", PROJECTS)
def test_it_starts_with_the_planned_failures(project_id: str, tmp_path: Path) -> None:
    p = get_prep().repair[project_id]
    folder = _unpack(project_id, tmp_path)
    assert _failing(folder) == set(p.meta.failing)
    (folder / "tests" / "test_hidden.py").write_text(p.hidden, encoding="utf-8")
    failing = _failing(folder)
    explained = {t for b in p.meta.bugs for t in b.tests}
    assert explained == failing, "every bug's tests fail at the start, and every failure belongs to a bug"


@pytest.mark.parametrize("project_id", PROJECTS)
def test_the_reference_fix_passes_everything(project_id: str, tmp_path: Path) -> None:
    p = get_prep().repair[project_id]
    folder = _unpack(project_id, tmp_path)
    (folder / "tests" / "test_hidden.py").write_text(p.hidden, encoding="utf-8")
    for name, text in p.fix.items():
        (folder / name).write_text(text, encoding="utf-8")
    assert _failing(folder) == set()
    assert all(d["diff"] for d in p.diff())


TRAPS = [  # a fix that looks right: the visible test passes, and a hidden one says no
    ("tiffin", "tiffin/orders.py", "* PAGE_SIZE\n", "* (PAGE_SIZE - 1) + (number == 2)\n", "test_every_order_is_on_exactly_one_page"),
    ("clinic", "clinic/service.py", "add_minutes(midnight, 24 * 60)", 'f"{day} 24:00"', "test_a_late_appointment_stays_on_its_own_day"),
    ("notifier", "notifier/quiet.py", "return end if end > at else end + timedelta(days=1)", "return end + timedelta(days=1)", "test_quiet_hours_after_midnight"),
]


@pytest.mark.parametrize("project_id,file,right,wrong,caught_by", TRAPS)
def test_a_half_right_fix_is_caught(project_id: str, file: str, right: str, wrong: str, caught_by: str, tmp_path: Path) -> None:
    p = get_prep().repair[project_id]
    folder = _unpack(project_id, tmp_path)
    for name, text in p.fix.items():
        (folder / name).write_text(text, encoding="utf-8")
    assert p.fix[file].count(right) == 1
    (folder / file).write_text(p.fix[file].replace(right, wrong), encoding="utf-8")
    assert _failing(folder) == set()
    (folder / "tests" / "test_hidden.py").write_text(p.hidden, encoding="utf-8")
    assert caught_by in _failing(folder)


# ---------- runs ----------

@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("SYSTEMCRAFT_DB_PATH", str(tmp_path / "repair.db"))
    monkeypatch.setenv("SYSTEMCRAFT_JWT_SECRET", "r" * 48)
    from backend.app.main import create_app

    with TestClient(create_app()) as c:
        yield c


def _login(client: TestClient, name: str) -> dict[str, str]:
    r = client.post("/api/auth/register", json={"username": name, "password": "correct-horse-1"}).json()
    h = {"Authorization": f"Bearer {r['accessToken']}"}
    client.put("/api/prep/plan", headers=h, json={"timelineWeeks": 13, "level": "sde2"})
    return h


def test_a_run_from_download_to_walkthrough(client: TestClient) -> None:
    h = _login(client, "asha")
    zipped = client.get("/api/prep/repair/tiffin/download", headers=h)
    names = zipfile.ZipFile(io.BytesIO(zipped.content)).namelist()
    assert "tiffin/README.md" in names and "tiffin/tests/test_cart.py" in names
    assert not any("hidden" in n or "project.yaml" in n for n in names), "the download gives nothing away"

    run = client.post("/api/prep/repair/tiffin/runs", headers=h).json()
    assert client.post("/api/prep/repair/tiffin/runs", headers=h).json()["id"] == run["id"]  # still open
    assert "Cancelling is not finished" in run["tickets"]
    assert run["hidden"] is run["bugs"] is run["diffs"] is None
    url = f"/api/prep/repair-runs/{run['id']}"
    assert client.post(f"{url}/finish", headers=h, json={"fixed": [], "brokeOther": False}).status_code == 409

    stopped = client.post(f"{url}/stop", headers=h, json={"seconds": 3000}).json()
    assert client.post(f"{url}/stop", headers=h, json={"seconds": 9}).json()["seconds"] == 3000
    ids = [b["id"] for b in stopped["bugs"]]
    assert "class" in stopped["hidden"] and len(ids) == 4 and stopped["diffs"]
    assert client.post(f"{url}/finish", headers=h, json={"fixed": ["nope"], "brokeOther": False}).status_code == 400

    done = client.post(f"{url}/finish", headers=h, json={"fixed": ids[:2], "brokeOther": False, "note": " Read first "}).json()
    assert done["confidence"] == "ok" and done["result"]["note"] == "Read first"
    assert client.post(f"{url}/finish", headers=h, json={"fixed": ids, "brokeOther": False}).status_code == 409
    seen = client.get("/api/prep/repair/tiffin", headers=h).json()
    assert seen["task"]["repairId"] == "tiffin" and seen["runs"][0]["finished"]
    assert client.get(url, headers=_login(client, "ravi")).status_code == 404


def test_confidence() -> None:
    assert repair.confidence(4, 4, False, 3600, 60) == "solid"
    assert repair.confidence(4, 4, False, 3601, 60) == repair.confidence(4, 4, True, 60, 60) == "ok"
    assert repair.confidence(1, 4, False, 60, 60) == "shaky"
