"""Interactive interview lessons: answers pass, starting code doesn't, replays tell the truth, progress is kept."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.app.content import judge_harness
from backend.app.content.interactive import INTERACTIVE_DIR, RECORDER, get_interactive, load_lesson, recorder_call, scene_ids
from backend.app.content.prep import get_prep

LESSONS = get_interactive()
CODED = [pytest.param(ls, s, id=f"{gid}/{s.id}") for gid, ls in LESSONS.items() for s in ls.steps if s.coded]
WATCHED = [p for p in CODED if p.values[1].watch]
CHOICES = [pytest.param(s, id=f"{gid}/{s.id}") for gid, ls in LESSONS.items() for s in ls.steps if s.settings]

DSA, LLD, HLD = "dsa-sliding-window", "lld-strategy-observer", "hld-gateway-rate-limiting"


def record(step, code: str, case) -> dict:
    out = judge_harness.call([step.kit, RECORDER], code, *recorder_call(step.watch.picture, case.run, step.watch.rule))
    assert out["error"] is None, out["error"]
    return out["value"]


def step_of(guide: str, step: str):
    return next(s for s in LESSONS[guide].steps if s.id == step)


def test_each_lesson_belongs_to_a_guide():
    assert {DSA, LLD, HLD} <= set(LESSONS)
    prep = get_prep()
    for gid, ls in LESSONS.items():
        assert gid in prep.guides
        assert set(scene_ids(ls)) <= set(prep.scenes)
        assert ls.steps[-1].kind in ("solo", "speak"), "a lesson ends without help"


@pytest.mark.parametrize("lesson,step", CODED)
def test_the_answer_passes_and_the_start_does_not(lesson, step):
    good = judge_harness.judge([step.kit], step.answer, tests=step.tests, checks=step.checks)
    assert good["ok"], good
    start = judge_harness.judge([step.kit], step.start, tests=step.tests, checks=step.checks)
    passed = {t["name"] for t in start["tests"] if t["passed"]}
    assert not start["ok"]
    for task in step.tasks:
        assert not set(task.tests) <= passed, f"{task.id} is already done in the starting code"


@pytest.mark.parametrize("lesson,step", CODED)
def test_code_fits_beside_the_lesson(lesson, step):
    assert max(len(ln) for ln in (step.start + step.answer).splitlines()) <= 75


@pytest.mark.parametrize("lesson,step", WATCHED)
def test_replays_of_the_answer(lesson, step):
    for case in step.watch.cases:
        out = record(step, step.answer, case)
        assert out["error"] is None
        if step.watch.picture.kind != "calls":
            assert out["value"] == case.expect
            assert out["wrong"] is None, "the rule must not blame a right answer"
            p = step.watch.picture
            seen = {k for st in out["steps"] for k in st["vars"]}
            assert set(p.names) <= seen
        else:
            assert out["events"]


def test_a_replay_shows_the_first_wrong_step():
    step = step_of(DSA, "grow-and-shrink")
    code = step.answer.replace("        best = max(best, right - left + 1)\n", "")
    code = code.replace("        in_bag[r] += 1\n", "        in_bag[r] += 1\n        best = max(best, right - left + 1)\n")
    out = record(step, code, step.watch.cases[0])
    assert out["value"] == 6
    at = out["steps"][out["wrong"]]
    assert (at["vars"]["left"], at["vars"]["right"]) == (0, 3)  # Anand, Bawarchi, Anand, Chutneys


def test_a_replay_keeps_what_ran_before_an_error():
    step = step_of(DSA, "grow-and-shrink")
    code = step.answer.replace("            if in_bag[out] == 0:\n                del in_bag[out]\n", "")
    out = record(step, code, step.watch.cases[0])
    assert out["error"].startswith("IndexError") and len(out["steps"]) > 10


def test_an_endless_loop_stops():
    code = "def f():\n    n = 0\n    while True:\n        try:\n            n += 1\n        except Exception:\n            pass\n"
    out = judge_harness.call([RECORDER], code, "record_lines", ["f()"])["value"]
    assert "never ends" in out["error"]


LIST = {"value": "val", "links": ["next"], "visit": None}
TREE = {"value": "val", "links": ["left", "right"], "visit": "node"}


def test_nodes_are_drawn_with_their_arrows():
    step = step_of("dsa-linked-list", "turn-around")
    lost = step.answer.replace("        nxt = cur.next\n        cur.next = prev", "        cur.next = prev\n        nxt = cur.next", 1)
    good, bad = (judge_harness.call([step.kit, RECORDER], code, "record_lines", ['reverse(chain("A", "B", "C"))', None, LIST])["value"]["steps"]
                 for code in (step.answer, lost))
    assert good[0]["nodes"] == [["A", 1], ["B", 2], ["C", None]]
    assert good[-1]["nodes"] == [["A", None], ["B", 0], ["C", 1]] and good[-1]["at"]["prev"] == 2
    assert bad[-1]["nodes"] == [["A", None], ["B", 2], ["C", None]], "the lost nodes stay in the picture"


def test_a_tree_shows_who_waits_and_what_came_back():
    code = "def depth(node):\n    if node is None:\n        return 0\n    return 1 + max(depth(node.left), depth(node.right))\n"
    kit = step_of("dsa-trees", "ask-the-children").kit
    steps = judge_harness.call([kit, RECORDER], code, "record_lines", ["depth(Node(1, Node(2)))", None, TREE])["value"]["steps"]
    assert max(len(s["calls"]) for s in steps) == 2
    first = next(s for s in steps if s["gave"])
    assert first["calls"] == [0, 1] and first["gave"] == {1: 1}, "the lower node answers first, while the upper one waits"
    assert steps[-1]["gave"] == {1: 1, 0: 2} and steps[-1]["line"] == 4


def test_a_crash_that_is_handled_is_drawn_as_a_crash():
    step = step_of(LLD, "tell-everyone")
    kinds = [(e["kind"], e["from"], e["to"]) for e in record(step, step.answer, step.watch.cases[1])["events"]]
    assert ("raise", "BrokenApp", "Lot") in kinds
    assert ("return", "Board", "Lot") in kinds


def test_editing_an_old_class_is_noticed():
    step, before = step_of(LLD, "night-rule"), step_of(LLD, "one-class-per-rule")
    assert step.builds_on == before.id and step.start == before.answer
    edited = step.answer.replace("return self.rule.fee(vehicle, hours)", "return int(self.rule.fee(vehicle, hours))")
    for code, severity in ((step.answer, "praise"), (edited, "advice")):
        out = judge_harness.judge([step.kit], code, change_tests=step.tests, base_code=before.answer)
        assert out["ok"] and [f["severity"] for f in out["findings"]] == [severity]


@pytest.mark.parametrize("step", CHOICES)
def test_settings_can_be_won_but_do_not_start_won(step):
    s = step.settings

    def met(r):
        values = {x["id"]: x["value"] for x in r["results"]}
        return all(values[g.result] <= g.at_most for g in s.goals)

    won = [k for k, r in s.results.items() if met(r)]
    assert 0 < len(won) < len(s.results) / 4
    assert "|".join(str(c.start) for c in s.controls) not in won


def test_the_lesson_says_what_the_model_says():
    limits = step_of(HLD, "choose-the-limits").settings.results
    value = lambda key: {r["id"]: r["value"] for r in limits[key]["results"]}  # noqa: E731
    assert value("both|3|600")["worst_phone"] < 10  # "under ten an hour" in the sample answers
    assert value("address|1|600")["refused"] > 1  # the question about sharing an address
    gateways = step_of(HLD, "many-servers").settings.results
    assert gateways["local|open|open"]["results"][0]["value"] == 39


@pytest.mark.parametrize("find,replace,says", [
    ("take-it-in\n```", "take-it\n```", "places tasks"),
    ("calm-minutes\n```", "calm\n```", "placed exactly once"),
])
def test_a_broken_lesson_is_refused(tmp_path: Path, find: str, replace: str, says: str):
    folder = shutil.copytree(INTERACTIVE_DIR / DSA, tmp_path / DSA)
    text = folder / "grow-and-shrink.md"
    assert find in text.read_text(encoding="utf-8")
    text.write_text(text.read_text(encoding="utf-8").replace(find, replace), encoding="utf-8")
    with pytest.raises(ValueError, match=says):
        load_lesson(folder)


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("SYSTEMCRAFT_DB_PATH", str(tmp_path / "interactive.db"))
    monkeypatch.setenv("SYSTEMCRAFT_JWT_SECRET", "s" * 48)
    from backend.app.main import create_app

    with TestClient(create_app()) as c:
        yield c


def _signup(client: TestClient, name: str) -> dict[str, str]:
    res = client.post("/api/auth/register", json={"username": name, "password": "strongpassword123"})
    assert res.status_code == 201, res.text
    return {"Authorization": f"Bearer {res.json()['accessToken']}"}


def test_progress_is_kept_per_person(client: TestClient):
    me, other = _signup(client, "learner_one"), _signup(client, "learner_two")
    url = f"/api/prep/interactive/{HLD}"
    first = client.get(url, headers=me).json()
    assert first["progress"] == {} and "otp-bucket" in first["scenes"] and "def record_lines" in first["lesson"]["recorder"]

    step = "/steps/write-the-bucket"
    assert client.put(url + step, headers=me, json={"data": {"code": "x = 1"}, "done": True}).status_code == 200
    client.put(url + step, headers=me, json={"data": {"code": "x = 2"}})
    mine = client.get(url, headers=me).json()["progress"]["write-the-bucket"]
    assert mine["data"] == {"code": "x = 2"} and mine["doneAt"]
    assert client.get(url, headers=other).json()["progress"] == {}
    course = client.get("/api/build", headers=me).json()  # the Build course shares the table, not the steps
    assert not any(m.get("started") for p in course["parts"] for m in p["modules"])


def test_only_converted_guides_say_they_are_interactive(client: TestClient):
    me = _signup(client, "learner_three")
    assert client.get(f"/api/prep/guides/{DSA}", headers=me).json()["interactive"] is True
    assert "interactive" not in client.get("/api/prep/guides/dsa-python-for-interviews", headers=me).json()
    assert client.get("/api/prep/interactive/dsa-python-for-interviews", headers=me).status_code == 404
    assert client.put(f"/api/prep/interactive/{DSA}/steps/nope", headers=me, json={"data": {}}).status_code == 404
    long = {"data": {"code": "x" * 60_001}}
    assert client.put(f"/api/prep/interactive/{DSA}/steps/shortest", headers=me, json=long).status_code == 413


def test_needs_a_sign_in(client: TestClient):
    assert client.get(f"/api/prep/interactive/{DSA}").status_code == 401


def test_a_trie_is_drawn_by_its_letters():
    step = step_of("dsa-trie", "one-letter-at-a-time")
    steps = record(step, step.answer, step.watch.cases[0])["steps"]
    rows = steps[-1]["nodes"]
    assert {r[0] for r in rows if r[1]} == {"dal", "dosa", "do"}
    d = next(k for k, r in enumerate(rows) if r[0] == "d")
    assert rows[0][2:] == [d] and [rows[k][0] for k in rows[d][2:]] == ["da", "do"]
    assert any(s["vars"].get("node") == "dos" for s in steps), "a node is named after its letters"


def test_an_object_can_say_how_it_is_shown():
    from backend.app.content import replay

    class Hold:
        shown = property(lambda self: "asha (paid)")

    assert replay._plain({"C1": Hold(), "C2": object()}) == {"C1": "asha (paid)", "C2": "object"}


def test_an_error_that_is_caught_and_raised_again_shows_as_raised():
    code = """
class Drawer:
    def pay(self):
        raise OSError("jam")

class Atm:
    def __init__(self, drawer):
        self.drawer = drawer

    def careful(self):
        try:
            self.drawer.pay()
        except OSError:
            self.note = "jam"
            raise

    def calm(self):
        try:
            self.drawer.pay()
        except OSError:
            return "sorry"
"""
    run = "atm = Atm(Drawer())\natm.calm()\ntry:\n    atm.careful()\nexcept OSError:\n    pass"
    out = judge_harness.call([RECORDER], code, "record_calls", [run])["value"]
    ends = [(e["kind"], e["from"], e["text"]) for e in out["events"] if e["kind"] != "call"]
    assert ends == [("raise", "Drawer", "OSError"), ("return", "Atm", "'sorry'"), ("raise", "Drawer", "OSError"), ("raise", "Atm", "OSError")]
