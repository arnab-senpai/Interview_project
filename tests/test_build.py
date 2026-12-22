"""Build course: content loads, every sprint's answer does what the sprint promises, and work is saved per user."""

from __future__ import annotations

import re
import zlib
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.app.content.build import load_build
from backend.app.content.judge_harness import call, judge

MODULES = load_build().modules
SPRINTS = [pytest.param(m, s, id=f"{m.id}-{s.id}") for m in MODULES.values() for s in m.sprints]


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("SYSTEMCRAFT_DB_PATH", str(tmp_path / "build.db"))
    monkeypatch.setenv("SYSTEMCRAFT_JWT_SECRET", "s" * 48)
    from backend.app.main import create_app

    with TestClient(create_app()) as c:
        yield c


def _signup(client: TestClient, username: str) -> dict[str, str]:
    res = client.post("/api/auth/register", json={"username": username, "password": "strongpassword123"})
    assert res.status_code == 201, res.text
    return {"Authorization": f"Bearer {res.json()['accessToken']}"}


def _rig(m, code: str, function: str, *args):
    out = call([m.kit, m.rig], code, function, [f"@{m.entry}", *args])
    assert out["ok"], out["error"]
    return out["value"]


@pytest.mark.parametrize("m, s", SPRINTS)
def test_the_answer_passes_and_the_start_does_not(m, s) -> None:
    good = judge([m.kit], s.answer, tests=s.tests)
    assert good["ok"], [t for t in good["tests"] if not t["passed"]] or good["error"]
    assert not judge([m.kit], s.start, tests=s.tests)["ok"]


@pytest.mark.parametrize("m, s", SPRINTS)
def test_the_answer_finishes_its_sprint(m, s) -> None:
    n = int(s.id[-1])
    report = _rig(m, s.answer, "break_it", n)
    assert report["done"], report["title"]
    assert report["ok"] == (n == 3 or m.id == "never-lose-an-order" and n == 2)
    lines = len(s.answer.splitlines())
    assert report["replay"]["steps"] and all(x["line"] is None or 0 < x["line"] <= lines for x in report["replay"]["steps"])
    if n < 3:  # every sprint leaves something for the next one
        assert not _rig(m, s.answer, "break_it", 3)["done"]


def test_the_log_loses_orders_until_sprint_2() -> None:
    m = MODULES["never-lose-an-order"]
    f = _rig(m, m.sprints[0].answer, "failure_runs")
    assert f["lostRuns"] > f["runs"] / 2 and f["example"]["missing"] and len(f["grid"]) == f["runs"]
    for s in m.sprints[1:]:
        assert _rig(m, s.answer, "failure_runs")["survived"]
        assert not [x for x in _rig(m, s.answer, "timeline") if set(x["confirmed"]) - set(x["safe"])]


@pytest.mark.parametrize("m, s", SPRINTS)
def test_tasks_are_open_at_the_start(m, s) -> None:
    out = {t["name"]: t["passed"] for t in judge([m.kit], s.start, tests=s.tests)["tests"]}
    still_open = [t.id for t in s.tasks if not all(out[name] for name in t.tests)]
    # Sprint 3's starting code brings the settings along.
    assert still_open == [t.id for t in s.tasks if t.id != "settings"]


def test_a_task_is_done_without_the_ones_after_it() -> None:
    s = MODULES["never-lose-an-order"].sprints[1]
    init, place = "    def __init__", "    def place"
    first_two = s.start[: s.start.index(place)] + s.answer[s.answer.index(place):]
    out = {t["name"]: t["passed"] for t in judge([MODULES["never-lose-an-order"].kit], first_two, tests=s.tests)["tests"]}
    assert init in first_two
    assert [all(out[n] for n in t.tests) for t in s.tasks] == [True, True, False, False]


def test_the_timeline_names_the_running_line() -> None:
    m = MODULES["never-lose-an-order"]
    lines = m.ticket.code.splitlines()
    for step in _rig(m, m.ticket.code, "timeline"):
        want = {"order": "def place", "append": "self.disk.append(", "confirm": "self.confirm("}[step["kind"]]
        assert want in lines[step["line"] - 1]


def test_the_ticket_code_never_makes_an_order_safe() -> None:
    m = MODULES["never-lose-an-order"]
    steps = _rig(m, m.ticket.code, "timeline")
    assert steps[-1]["confirmed"] and not any(x["safe"] for x in steps)


@pytest.mark.parametrize("old, new", [
    ("self.disk.sync()", "pass"),                                           # never waits for the disk
    ("if check == checksum(record):", "if True:"),                          # trusts half a line
    ('disk.append("\\n")', "pass"),                                         # glues the next order to half a line
])
def test_leaving_out_one_part_of_the_log_is_caught(old: str, new: str) -> None:
    m = MODULES["never-lose-an-order"]
    code = m.sprints[1].answer
    assert old in code
    assert not _rig(m, code.replace(old, new), "failure_runs")["survived"]


@pytest.mark.parametrize("m", MODULES.values(), ids=MODULES)
def test_lesson_code_runs_and_gives_what_it_says(m) -> None:
    checked = 0
    for text in m.lessons:
        scope: dict = {}
        exec(m.kit, scope)
        for block in re.findall(r"```python\n(.*?)```", text, re.S):
            exec(block, scope)
            for expr, value in re.findall(r"^(\S.*?)\s+# gives (.+)$", block, re.M):
                assert eval(expr, scope) == eval(value), expr
                checked += 1
    assert checked


@pytest.mark.parametrize("m", MODULES.values(), ids=MODULES)
def test_checksums_in_the_pictures_are_real(m) -> None:
    lines = [x for s in m.pictures.scenes for step in s.steps for x in step.file or []]
    signed = [x for x in lines if x.state in ("ok", "new") and re.search(r",[0-9a-f]{8}$", x.text)]
    for x in signed:
        record, _, check = x.text.rpartition(",")
        assert check == format(zlib.crc32(record.encode()), "08x"), x.text


def test_settings_trade_waiting_for_speed() -> None:
    m = MODULES["never-lose-an-order"]
    rows = _rig(m, m.sprints[2].answer, "settings", m.decide.settings)["rows"]
    speeds = [int(r[1].replace(",", "")) for r in rows]
    waits = [int(r[2].split()[0]) for r in rows]
    assert speeds == sorted(speeds) and waits[-1] > 2 * waits[0]


def _history(code: str, sprint: int = 3) -> dict:
    return _rig(MODULES["find-it-fast"], code, "break_it", sprint)


def _goals(report: dict) -> list[bool]:
    return [g["ok"] for g in report["goals"]["rows"]]  # opens fast, saves fast, right answers


def test_the_history_gets_one_goal_at_a_time() -> None:
    m = MODULES["find-it-fast"]
    assert _goals(_history(m.ticket.code)) == [False, True, True]
    assert [_goals(_history(s.answer)) for s in m.sprints] == [[True, False, True], [False, True, True], [True, True, True]]


def test_the_history_needs_signs_and_merging() -> None:
    m = MODULES["find-it-fast"]
    code, slow = m.sprints[2].answer, m.sprints[1].answer
    search = slow[slow.index("        low, high"): slow.index("        return low") + len("        return low\n")]
    signs = "        return max(0, bisect_left(self.signs[name], customer) - 1)\n"
    assert signs in code and "MAX_RUNS = 8" in code
    assert _goals(_history(code.replace(signs, search))) == [False, True, True]
    assert _goals(_history(code.replace("MAX_RUNS = 8", "MAX_RUNS = 999"))) == [False, True, True]


def test_a_wrong_answer_is_reported() -> None:
    code = MODULES["find-it-fast"].sprints[2].answer.replace("for row in self.fresh:", "for row in []:")
    report = _history(code)
    assert not report["done"] and "wrong orders" in report["title"] and "customer c" in report["example"]["text"]


def test_the_decision_table_shows_the_trade() -> None:
    m = MODULES["find-it-fast"]
    often, some, never, _ = [[int(c.split()[0].replace(",", "")) for c in r[1:]] for r in _rig(m, m.sprints[2].answer, "settings", m.decide.settings)["rows"]]
    assert often[0] < some[0] < never[0] and often[1] < some[1] < never[1] and never[2] < some[2]


def _rollout(code: str, sprint: int = 3) -> dict:
    return _rig(MODULES["change-it-safely"], code, "break_it", sprint)


def test_the_rollout_gets_one_goal_at_a_time() -> None:
    # no failed requests, short waits, every row has the exact amount, no row has the old field
    m = MODULES["change-it-safely"]
    assert _goals(_rollout(m.ticket.code, 1)) == [False] * 4
    assert [_goals(_rollout(s.answer, n)) for n, s in enumerate(m.sprints, 1)] == [
        [True, False, False, False], [True, True, True, False], [True] * 4]
    all_at_once = _rollout(m.sprints[1].start, 2)
    assert _goals(all_at_once) == [False] * 4 and all_at_once["goals"]["rows"][1]["value"].startswith("10.")


@pytest.mark.parametrize("old, new, title", [
    ('row["paise"] // 100 != row["amount"]', "False", "went wrong"),    # misses a change by version 1
    ("if 1 in self.table.versions:", "if False:", "went wrong"),         # forgets the last server
    ("if row != self.with_paise(row, self.paise_in(row)):", "if False:", "Finance's report"),  # doesn't look at the rows
])
def test_leaving_out_one_part_of_the_change_is_caught(old: str, new: str, title: str) -> None:
    code = MODULES["change-it-safely"].sprints[2].answer
    assert old in code
    report = _rollout(code.replace(old, new))
    assert not report["done"] and title in report["title"], report["title"]


def test_a_rewrite_that_never_ends_is_stopped() -> None:
    m = MODULES["change-it-safely"]
    code = m.sprints[1].answer.replace("self.table.place = numbers[-1] if numbers else 0", "pass")
    out = call([m.kit, m.rig], code, "break_it", ["@Orders", 2])
    assert not out["ok"] and "didn't move" in out["error"]["message"]


def test_small_batches_wait_less_and_take_longer() -> None:
    m = MODULES["change-it-safely"]
    rows = _rig(m, m.sprints[2].answer, "settings", m.decide.settings)["rows"]
    assert [r[1] for r in rows] == ["6 ms", "15 ms", "55 ms", "505 ms", "10.0 s"]
    assert rows[0][2] == "19 minutes" and rows[2][2:] == ["21 seconds", "15 hours"]


def _dinners(code: str, sprint: int = 3) -> dict:
    return _rig(MODULES["keep-a-copy"], code, "break_it", sprint)


def test_the_copies_get_one_goal_at_a_time() -> None:
    # back in time, none lost when the leader dies, none lost when it wakes up, all machines agree, confirmed quickly
    m = MODULES["keep-a-copy"]
    assert "never came back" in _dinners(m.ticket.code, 1)["title"]
    assert [_goals(_dinners(s.answer, n)) for n, s in enumerate(m.sprints, 1)] == [
        [True, False, False, False, True], [True, True, False, False, True], [True] * 5]


@pytest.mark.parametrize("old, new, title", [
    ("return heard >= 2", "return True", "confirmed orders are lost"),                 # leads without asking anybody
    ("other.promise(self.term)", "pass", "when it wakes up"),                          # nobody hears about the new leader
    ("if len(theirs) > self.me.length():", "if False:", "confirmed orders are lost"),  # leads with a shorter list
    ("            other.cut(same, self.term)", "            pass", "lost"),              # leaves a wrong ending
])
def test_leaving_out_one_part_of_the_copies_is_caught(old: str, new: str, title: str) -> None:
    code = MODULES["keep-a-copy"].sprints[2].answer
    assert old in code
    report = _dinners(code.replace(old, new))
    assert not report["done"] and title in report["title"] + str(report["goals"]), report["title"]


def test_waiting_for_more_machines_costs_time_and_orders() -> None:
    m = MODULES["keep-a-copy"]
    rows = _rig(m, m.sprints[2].answer, "settings", m.decide.settings)["rows"]
    assert [r[2] for r in rows] == ["754", "0", "0"] and [r[3] for r in rows] == ["100 of 100", "100 of 100", "0 of 100"]
    assert [r[1] for r in rows] == ["0.2 ms", "3.6 ms", "25.4 ms"]


def _fifth_machine(code: str, sprint: int = 3) -> dict:
    return _rig(MODULES["split-it-up"], code, "break_it", sprint)


def test_the_split_gets_one_goal_at_a_time() -> None:
    # four machines share, the fifth gets its share, few orders move, none get lost, nobody waits long
    m = MODULES["split-it-up"]
    assert "100%" in _fifth_machine(m.ticket.code, 1)["title"]
    assert [_goals(_fifth_machine(s.answer, n)) for n, s in enumerate(m.sprints, 1)] == [
        [True, False, False, False, False], [True, True, True, False, False], [True] * 5]


@pytest.mark.parametrize("old, new, title", [
    ("        old.close(part)\n", "", "miss orders"),                           # an order comes in after the last look
    ("        self.copy_from(done, part, new)\n", "", "miss orders"),           # orders from the first copy stay behind
    ("return False  # the app tries again in a moment", "pass", "miss orders"),  # says yes while the part is closed
    ("BATCH = 50", "BATCH = 5000", "waited up to"),                             # one long copy
    ("        done = self.copy_from(0, part, new)\n        old.close(part)\n",
     "        old.close(part)\n        done = self.copy_from(0, part, new)\n", "waited up to"),  # closed for the whole copy
])
def test_leaving_out_one_part_of_the_move_is_caught(old: str, new: str, title: str) -> None:
    code = MODULES["split-it-up"].sprints[2].answer
    assert old in code
    report = _fifth_machine(code.replace(old, new))
    assert not report["done"] and title in report["title"], report["title"]


def test_too_few_parts_leave_the_new_machine_empty() -> None:
    m = MODULES["split-it-up"]
    rows = _rig(m, m.sprints[2].answer, "settings", m.decide.settings)["rows"]
    assert [r[1] for r in rows] == ["0%", "24%", "18%", "20%"] and [r[3] for r in rows] == ["0 ms", "2.5 s", "2.0 s", "6.1 s"]


def _coupon_evening(code: str, sprint: int = 3) -> dict:
    return _rig(MODULES["one-coupon"], code, "break_it", sprint)


def test_the_coupons_get_one_goal_at_a_time() -> None:
    # nothing half-finished, no coupon used twice, reports add up, nobody waits
    m = MODULES["one-coupon"]
    assert _goals(_coupon_evening(m.ticket.code, 1)) == [False, False, False, True]
    assert [_goals(_coupon_evening(s.answer, n)) for n, s in enumerate(m.sprints, 1)] == [
        [True, False, False, True], [True, True, True, False], [True] * 4]
    assert "343 orders were confirmed" in _coupon_evening(m.sprints[2].start)["title"]


@pytest.mark.parametrize("sprint, old, new, title", [
    (2, "        self.lock(tx, key)\n        if key in", "        if key in", "used twice"),  # looks first, locks later
    (2, "        tx.writes.clear()\n        self.unlock(tx)", "        tx.writes.clear()", "gave up"),  # a cancelled checkout keeps its locks
    (3, "if tx.writes and self.changed(tx):", "if False:", "used twice"),  # commits without a check
    (3, "if tx.writes and self.changed(tx):", "if self.changed(tx):", "reports are right"),  # refuses readers too
    (3, "if number <= tx.start:", "if True:", "reports are right"),  # reads the newest value
])
def test_leaving_out_one_part_of_the_transaction_is_caught(sprint: int, old: str, new: str, title: str) -> None:
    code = MODULES["one-coupon"].sprints[sprint - 1].answer
    assert old in code
    report = _coupon_evening(code.replace(old, new), sprint)
    assert not report["done"] and title in report["title"], report["title"]


def test_one_wanted_row_is_cheaper_with_locks() -> None:
    m = MODULES["one-coupon"]
    rows = _rig(m, m.sprints[2].answer, "settings", m.decide.settings)["rows"]
    assert [(r[1], r[3]) for r in rows] == [("3", "2"), ("52", "10"), ("705", "40")]


def _payout_nights(code: str, sprint: int = 3) -> dict:
    return _rig(MODULES["who-is-in-charge"], code, "break_it", sprint)


def test_the_payouts_get_one_goal_at_a_time() -> None:
    # the leader dies, a follower is cut off, the leader is cut off, the leader freezes, soon a new leader
    m = MODULES["who-is-in-charge"]
    assert _goals(_payout_nights(m.ticket.code, 1)) == [True, False, False, False, True]
    assert [_goals(_payout_nights(s.answer, n)) for n, s in enumerate(m.sprints, 1)] == [
        [True, True, False, False, True], [True, True, True, False, True], [True] * 5]


@pytest.mark.parametrize("sprint, old, new", [
    (1, "self.ask(number, now) >= 2", "self.ask(number, now) >= 1"),  # leads alone
    (2, " or now < self.promised", ""),  # votes for somebody else too early
    (2, " and now < self.until", ""),  # never stops
    (3, "self.name, self.leading)", "self.name)"),  # pays without its number
    (3, "book.open(self.leading)", "book.open()"),  # looks before it shows the number
])
def test_leaving_out_one_part_of_the_election_is_caught(sprint: int, old: str, new: str) -> None:
    code = MODULES["who-is-in-charge"].sprints[sprint - 1].answer
    assert old in code
    report = _payout_nights(code.replace(old, new), sprint)
    assert not report["done"] and "paid twice" in report["title"], report["title"]


def test_a_long_lease_is_slow_and_a_short_one_nervous() -> None:
    m = MODULES["who-is-in-charge"]
    rows = _rig(m, m.sprints[2].answer, "settings", m.decide.settings)["rows"]
    assert [r[1:] for r in rows] == [["4 s", "3.3 of 6"], ["5 s", "2.1 of 6"], ["20 s", "0.0 of 6"]]


def _news(code: str, sprint: int = 3) -> dict:
    return _rig(MODULES["tell-everyone-else"], code, "break_it", sprint)


def test_the_news_gets_one_goal_at_a_time() -> None:
    # announced, not lost, not cooked twice, not cooked after it was cancelled, on time
    m = MODULES["tell-everyone-else"]
    assert _goals(_news(m.ticket.code, 1)) == [False, False, True, False, True]
    assert [_goals(_news(s.answer, n)) for n, s in enumerate(m.sprints, 1)] == [
        [True, False, False, False, True], [True, True, True, False, False], [True] * 5]


@pytest.mark.parametrize("sprint, old, new, title", [
    (2, "if not self.kitchen.seen(event.number):", "if True:", "is wrong about"),  # does copies again
    (3, "number_of(event.order)", "event.number", "is wrong about"),  # one order in many lanes
    (3, "break  # nobody overtakes", "continue", "is wrong about"),  # goes on after a refused event
    (3, "< self.TRIES", "< 9999", "late"),  # tries for ever
])
def test_leaving_out_one_part_of_the_pipeline_is_caught(sprint: int, old: str, new: str, title: str) -> None:
    code = MODULES["tell-everyone-else"].sprints[sprint - 1].answer
    assert old in code
    report = _news(code.replace(old, new), sprint)
    assert not report["done"] and title in report["title"], report["title"]


def test_one_lane_is_too_slow_at_dinner_time() -> None:
    m = MODULES["tell-everyone-else"]
    rows = _rig(m, m.sprints[2].answer, "settings", m.decide.settings)["rows"]
    assert [r[1:] for r in rows] == [["43 s", "88 s", "0"], ["1.1 s", "7.6 s", "0"], ["0.2 s", "3.9 s", "0"]]


def _revenue(code: str, sprint: int = 3) -> dict:
    return _rig(MODULES["numbers-you-can-trust"], code, "break_it", sprint)


def test_the_revenue_gets_one_goal_at_a_time() -> None:
    # right day, no silent change, almost complete, ready in time, right after a new rule
    m = MODULES["numbers-you-can-trust"]
    assert _goals(_revenue(m.ticket.code, 1))[0] is False
    assert [_goals(_revenue(s.answer, n)) for n, s in enumerate(m.sprints, 1)] == [
        [True, False, False, True, False], [True, True, True, True, False], [True] * 5]


@pytest.mark.parametrize(("sprint", "old", "new", "title"), [
    (1, "min(sale.at, sale.arrived)", "sale.at", "have a wrong total"),
    (2, "self.late if self.is_final(day) else self.totals", "self.totals", "changed, and nobody was told"),
    (2, "self.newest - self.WAIT", "self.newest", "lack"),
    (2, "WAIT = 3", "WAIT = 24", "weren't ready"),
    (3, "self.changes.append((day, self.show(day), self.next.show(day)))", "pass", "nobody was told"),
    (3, "if not sales:", "if True:", "nobody was told"),
])
def test_each_part_of_the_report_is_needed(sprint: int, old: str, new: str, title: str) -> None:
    code = MODULES["numbers-you-can-trust"].sprints[sprint - 1].answer
    assert old in code
    report = _revenue(code.replace(old, new), sprint)
    assert not report["done"] and title in report["title"], report["title"]


def _evenings(code: str, sprint: int = 3) -> dict:
    return _rig(MODULES["overload"], code, "break_it", sprint)


def test_overload_gets_one_goal_at_a_time() -> None:
    # few calls, back in time, useful work, checkouts in the rush, menus in the rush
    m = MODULES["overload"]
    ticket = _evenings(m.ticket.code, 1)
    assert _goals(ticket) == [False] * 5 and "never recovers" in ticket["title"]
    assert [_goals(_evenings(s.answer, n)) for n, s in enumerate(m.sprints, 1)] == [
        [True, False, False, False, False], [True, True, True, False, False], [True] * 5]


@pytest.mark.parametrize(("sprint", "old", "new", "title"), [
    (1, " or self.tokens < 1", "", "never recovers"),
    (2, "len(line) < self.LIMIT", "True", "for customers who have left"),
    (3, '"menu": 5', '"menu": 20', "of the checkouts fail"),
    (3, "return self.menus.get(request.about)", "return None", "of the menus don't open"),
])
def test_each_part_against_overload_is_needed(sprint: int, old: str, new: str, title: str) -> None:
    code = MODULES["overload"].sprints[sprint - 1].answer
    assert old in code
    report = _evenings(code.replace(old, new), sprint)
    assert not report["done"] and title in report["title"], report["title"]


def test_no_retries_fail_on_a_quiet_evening_and_many_double_the_load() -> None:
    m = MODULES["overload"]
    rows = _rig(m, m.sprints[2].answer, "settings", m.decide.settings)["rows"]
    assert [r[1:3] for r in rows] == [["0.8%", "1.00"], ["0.0%", "1.13"], ["0.0%", "1.95"]]


def _changes(code: str, sprint: int = 3) -> dict:
    return _rig(MODULES["safe-change"], code, "break_it", sprint)


def test_safe_change_gets_one_goal_at_a_time() -> None:
    # one server first, no bad change everywhere, little harm, no false alarms, still quick
    m = MODULES["safe-change"]
    assert _goals(_changes(m.ticket.code, 1)) == [False, False, False, True, True]
    assert [_goals(_changes(s.answer, n)) for n, s in enumerate(m.sprints, 1)] == [
        [True, False, False, True, True], [True, True, True, False, True], [True] * 5]


@pytest.mark.parametrize(("sprint", "old", "new", "title"), [
    (2, "self.fleet.install(server, self.old)", "pass", "requests failed"),
    (3, "2 * old.rate + 0.01", "0.02", "good changes were stopped"),
    (3, "if new.requests < self.ENOUGH", "if False", "good changes were stopped"),
    (3, "WAIT = 10", "WAIT = 2", "on 40 servers within ten minutes"),
])
def test_each_part_of_the_rollout_is_needed(sprint: int, old: str, new: str, title: str) -> None:
    code = MODULES["safe-change"].sprints[sprint - 1].answer
    assert old in code
    report = _changes(code.replace(old, new), sprint)
    assert not report["done"] and title in report["title"], report["title"]


def _evening(code: str, sprint: int) -> dict:
    return _rig(MODULES["game-day"], code, "break_it", sprint)


def test_game_day_gets_one_goal_at_a_time() -> None:
    # faults named, nobody waits long, few orders fail, paid once, no paid order lost
    m = MODULES["game-day"]
    assert _goals(_evening(m.ticket.code, 1)) == [False, False, False, False, True]
    assert [_goals(_evening(s.answer, n)) for n, s in enumerate(m.sprints, 1)] == [
        [True, False, False, False, True], [True, True, False, False, True], [True] * 5]


@pytest.mark.parametrize(("sprint", "old", "new", "title"), [
    (1, "order, self.WAIT)", "order)", "5 of 7 faults"),
    (2, "self.parts.now < self.rests.get(part, 0)", "False", "took far too long"),
    (3, "key=order.number", "key=None", "paid twice"),
    (3, "TRIES = 6", "TRIES = 1", "of the orders failed"),
    (3, "self.later.append((part, order))", "pass", "never arrived"),
])
def test_each_part_of_the_game_day_is_needed(sprint: int, old: str, new: str, title: str) -> None:
    code = MODULES["game-day"].sprints[sprint - 1].answer
    assert old in code
    report = _evening(code.replace(old, new), sprint)
    assert not report["ok"] and title in report["title"], report["title"]


def test_call_reports_errors_in_the_learners_code() -> None:
    assert call([], "x = (", "f")["error"]["kind"] == "syntax"
    assert "no OrderStore" in call(["def f(x): return x"], "y = 1", "f", ["@OrderStore"])["error"]["message"]
    err = call(["def f(x): return x()"], "def boom():\n    return 1 / 0", "f", ["@boom"])["error"]
    assert err["line"] == 2 and "ZeroDivisionError" in err["message"]


def test_course_and_progress(client: TestClient) -> None:
    h, other = _signup(client, "builder"), _signup(client, "bystander")
    course = client.get("/api/build", headers=h).json()
    first = course["parts"][0]["modules"][0]
    assert first["open"] and not first["started"] and first["done"] == []
    assert sum(len(p["modules"]) for p in course["parts"]) == 12

    url = "/api/build/modules/never-lose-an-order"
    body = client.get(url, headers=h).json()
    assert body["progress"] == {} and "class Disk" in body["module"]["kit"]

    assert client.put(f"{url}/steps/sprint-1", json={"data": {"code": "a"}}, headers=h).json()["step"]["doneAt"] is None
    done = client.put(f"{url}/steps/sprint-1", json={"data": {"code": "b"}, "done": True}, headers=h).json()["step"]["doneAt"]
    assert done
    again = client.put(f"{url}/steps/sprint-1", json={"data": {"code": "c"}}, headers=h).json()["step"]
    assert again["doneAt"] == done and again["data"] == {"code": "c"}  # editing keeps it done
    assert client.get("/api/build", headers=h).json()["parts"][0]["modules"][0]["done"] == ["sprint-1"]

    assert client.get(url, headers=other).json()["progress"] == {}
    assert client.put(f"{url}/steps/nope", json={"data": {}}, headers=h).status_code == 404
    assert client.put(f"{url}/steps/decide", json={"data": {"text": "x" * 70_000}}, headers=h).status_code == 413
    assert client.get("/api/build/modules/no-such-module", headers=h).status_code == 404
    assert client.get("/api/build").status_code == 401
