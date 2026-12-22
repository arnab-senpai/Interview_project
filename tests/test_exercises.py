"""Judged lesson exercises: the harness, every exercise's own proof, and the attempts API."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from backend.app.content.exercises import check_exercises, parse_exercises
from backend.app.content.judge_harness import judge, parse_check
from backend.app.content.prep import load_prep


def _judged():
    return [(gid, ex) for gid, g in sorted(load_prep().guides.items()) for ex in parse_exercises(g.body) if ex.judged]


def test_lessons_have_judged_exercises() -> None:
    judged = _judged()
    assert len(judged) >= 20
    assert sum(1 for _, ex in judged if ex.change) >= 5


@pytest.mark.parametrize("gid,ex", _judged(), ids=lambda v: v if isinstance(v, str) else v.key)
def test_exercise_reference_passes_and_starter_fails(gid: str, ex) -> None:
    """The reference answer passes every test and check; the starter as given does not pass."""
    ref = judge(ex.prelude, ex.reference, ex.examples, ex.tests, ex.checks)
    assert ref["error"] is None, f"{gid}/{ex.key}: {ref['error']}"
    failing = [t for t in ref["tests"] if not t["passed"]]
    assert not failing, f"{gid}/{ex.key}: reference fails {failing}"
    assert not [f for f in ref["findings"] if f["severity"] != "praise"], f"{gid}/{ex.key}: {ref['findings']}"
    assert ref["ok"]
    assert any(not t["visible"] for t in ref["tests"]), f"{gid}/{ex.key}: needs at least one hidden test"

    start = judge(ex.prelude, ex.starter, ex.examples, ex.tests, ex.checks)
    assert not start["ok"], f"{gid}/{ex.key}: the starter already passes"

    if ex.change:
        code = ex.reference + "\n" + ex.change_answer
        ch = judge(ex.prelude, code, ex.examples, ex.tests, ex.checks, ex.change_tests, base_code=ex.reference)
        assert ch["ok"] and ch["error"] is None, f"{gid}/{ex.key} change: {ch}"
        assert any(f["check"] == "open-closed" and f["severity"] == "praise" for f in ch["findings"])
        before = judge(ex.prelude, ex.reference, ex.examples, ex.tests, ex.checks, ex.change_tests, base_code=ex.reference)
        assert not before["ok"], f"{gid}/{ex.key}: the change tests pass without the change"


def test_every_exercise_loads_where_threads_cannot_start(monkeypatch: pytest.MonkeyPatch) -> None:
    """The browser's Python has no threads. Lessons that start some must still load there, and their exercises pass."""
    import sys
    import threading

    real = threading.Thread.start
    monkeypatch.setattr(sys, "platform", "emscripten")
    for gid, ex in _judged():
        r = judge(ex.prelude, ex.reference, ex.examples, ex.tests, ex.checks)
        assert r["ok"], f"{gid}/{ex.key}: {r['error'] or r['tests']}"
    assert threading.Thread.start is real, "the harness must put threads back"


PRELUDE = """
from abc import ABC, abstractmethod

class Rule(ABC):
    @abstractmethod
    def fee(self, hours: int) -> int: ...

class Checkout:
    def __init__(self, rule: Rule) -> None:
        self.rule = rule

    def charge(self, hours: int) -> int:
        return self.rule.fee(hours)
"""

EXAMPLES = '''
def test_flat():
    assert Checkout(Flat()).charge(3) == 50
'''

TESTS = '''
def test_zero_hours():
    """Zero hours still pays the flat fee"""
    assert Checkout(Flat()).charge(0) == 50, "zero hours should still cost 50"

def test_hidden_bare():
    assert Checkout(Flat()).charge(9) == 50
'''


def test_harness_passes_good_code_and_reports_design() -> None:
    code = "class Flat(Rule):\n    def fee(self, hours):\n        return 50\n"
    r = judge(PRELUDE, code, EXAMPLES, TESTS, ["implements Flat Rule", "unchanged Checkout", "no-if Flat", "private-state Flat"])
    assert r["ok"] and r["error"] is None
    assert [t["visible"] for t in r["tests"]] == [True, False, False]
    assert r["tests"][1]["description"] == "Zero hours still pays the flat fee"
    assert r["tests"][2]["description"] == "Hidden bare"
    assert r["findings"] == []


def test_harness_reports_failures_without_leaking_hidden_code() -> None:
    code = "class Flat(Rule):\n    def fee(self, hours):\n        if hours:\n            return 50\n        return 0\n"
    r = judge(PRELUDE, code, EXAMPLES, TESTS, ["no-if Flat", "!no-type-check"])
    assert not r["ok"]
    zero = r["tests"][1]
    assert not zero["passed"] and zero["message"] == "zero hours should still cost 50"
    assert r["findings"][0]["check"] == "no-if" and r["findings"][0]["severity"] == "advice"

    bad = judge(PRELUDE, "class Flat(Rule):\n    def fee(self, hours):\n        return 49\n", EXAMPLES, TESTS)
    assert bad["tests"][0]["message"] == "Failed: assert Checkout(Flat()).charge(3) == 50"  # visible: the line is shown
    assert bad["tests"][2]["message"] == "The result was not what this test expects"  # hidden: it is not


def test_harness_blocking_checks_and_errors() -> None:
    # A class that does not implement the interface fails a contract check even when tests pass.
    loose = "class Flat:\n    def fee(self, hours):\n        return 50\n"
    r = judge(PRELUDE, loose, EXAMPLES, TESTS, ["implements Flat Rule"])
    assert all(t["passed"] for t in r["tests"]) and not r["ok"]
    assert r["findings"][0]["severity"] == "blocking"

    edits = loose + "class Checkout:\n    pass\n"
    assert any(f["check"] == "unchanged" for f in judge(PRELUDE, edits, checks=["unchanged Checkout"])["findings"])
    patch = loose + "Checkout.charge = lambda self, h: 50\n"
    assert any(f["check"] == "unchanged" for f in judge(PRELUDE, patch, checks=["unchanged Checkout"])["findings"])

    syntax = judge(PRELUDE, "class Flat(Rule)\n    pass\n", EXAMPLES)
    assert syntax["error"]["kind"] == "syntax" and syntax["error"]["line"] == 1
    runtime = judge(PRELUDE, "x = 1\nprint('hi')\nraise ValueError('nope')\n")
    assert runtime["error"] == {"kind": "runtime", "message": "ValueError: nope", "line": 3}
    assert runtime["stdout"] == "hi\n"
    crash = judge(PRELUDE, "class Flat(Rule):\n    def fee(self, hours):\n        return hours // 0\n", EXAMPLES)
    assert crash["tests"][0]["message"] == "ZeroDivisionError: integer division or modulo by zero"
    assert crash["tests"][0]["line"] == 3


def test_harness_open_closed_probe() -> None:
    base = "class Flat(Rule):\n    def fee(self, hours):\n        return 50\n"
    change_tests = "def test_night():\n    assert Checkout(Night()).charge(5) == 20\n"
    added = base + "class Night(Rule):\n    def fee(self, hours):\n        return 20\n"
    r = judge(PRELUDE, added, change_tests=change_tests, base_code=base)
    assert r["ok"] and r["findings"][0]["severity"] == "praise"
    edited = "class Flat(Rule):\n    def fee(self, hours):\n        return 51\n" + added.split(base, 1)[1]
    r = judge(PRELUDE, edited, change_tests=change_tests, base_code=base)
    assert r["findings"][0]["check"] == "open-closed" and r["findings"][0]["severity"] == "advice"


def test_check_vocabulary() -> None:
    assert parse_check("!no-if Notifier") == ("no-if", ["Notifier"], True)
    assert parse_check("no-type-check") == ("no-type-check", [], False)
    assert parse_check("implements A") is None
    assert parse_check("max-method-lines A x") is None
    assert parse_check("teleport A") is None
    body = ":::exercise Try\nDo it.\n--- starter python\n```python\nx = 1\n```\n--- checks\nteleport A\n--- answer\nok\n:::\n"
    errs = check_exercises("g", body)
    assert any("needs '--- tests'" in e for e in errs) and any("teleport" in e for e in errs)


def test_exercise_api(tmp_path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SYSTEMCRAFT_DB_PATH", str(tmp_path / "ex.db"))
    monkeypatch.setenv("SYSTEMCRAFT_JWT_SECRET", "e" * 48)
    from backend.app.main import create_app

    gid, ex = next((g, e) for g, e in _judged() if e.change)
    with TestClient(create_app()) as client:
        r = client.post("/api/auth/register", json={"username": "coder", "password": "strongpassword123"})
        assert r.status_code == 201, r.text
        h = {"Authorization": f"Bearer {r.json()['accessToken']}"}
        harness = client.get("/api/prep/judge-harness", headers=h)
        assert harness.status_code == 200 and "def judge(" in harness.text

        guide = client.get(f"/api/prep/guides/{gid}", headers=h).json()
        data = guide["exercises"][ex.key]
        assert data["starter"] == ex.starter and data["tests"] and data["change"] and data["prelude"]
        assert "answer" not in data

        assert client.get(f"/api/prep/guides/{gid}/exercises", headers=h).json() == {"attempts": {}}
        body = {"code": "x = 1", "passed": False, "testsPassed": 1, "testsTotal": 3,
                "findings": [{"check": "no-if", "severity": "advice", "message": "m"}]}
        assert client.post(f"/api/prep/guides/{gid}/exercises/{ex.key}/attempts", headers=h, json=body).status_code == 201
        ok = client.post(f"/api/prep/guides/{gid}/exercises/{ex.key}/attempts", headers=h,
                         json={**body, "code": "x = 2", "passed": True, "testsPassed": 3, "findings": []}).json()
        base = ok["attempts"]["base"]
        assert base["attempts"] == 2 and base["everPassed"] and base["passedCode"] == "x = 2"
        assert base["latest"]["testsPassed"] == 3
        client.post(f"/api/prep/guides/{gid}/exercises/{ex.key}/attempts", headers=h,
                    json={**body, "stage": "change", "passed": True, "testsPassed": 3})
        got = client.get(f"/api/prep/guides/{gid}/exercises", headers=h).json()["attempts"][ex.key]
        assert set(got) == {"base", "change"}

        assert client.post(f"/api/prep/guides/{gid}/exercises/nope/attempts", headers=h, json=body).status_code == 404
        assert client.post(f"/api/prep/guides/{gid}/exercises/{ex.key}/attempts", headers=h,
                           json={**body, "testsPassed": 9}).status_code == 400
        assert client.get(f"/api/prep/guides/{gid}/exercises").status_code == 401


def test_the_judge_reports_each_test_as_it_runs() -> None:
    """A run that has to be stopped can still say which tests had passed and which one it was in."""
    heard: list[tuple[str, str, bool]] = []
    tests = "def test_one():\n    assert f(1) == 1\n\ndef test_two():\n    assert f(2) == 3\n"
    out = judge([], "def f(n):\n    return n\n", "", tests, [],
                on_test=lambda phase, t: heard.append((phase, t["name"], t["passed"])))
    assert heard == [("start", "test_one", False), ("end", "test_one", True),
                     ("start", "test_two", False), ("end", "test_two", False)]
    assert [t["group"] for t in out["tests"]] == ["tests", "tests"]
