"""Machine coding: the sample answers pass everything, and half-finished or wrong builds fail for a clear reason."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from backend.app.content.judge_harness import judge
from backend.app.content.machine import MachineBuild
from backend.app.content.prep import get_prep
from backend.app.services import machine

BUILDS = sorted(get_prep().machine)


def _judge(b: MachineBuild, code: str) -> dict[str, Any]:
    return judge([b.files["helpers.py"]], code, b.files["must.py"], b.files["hidden.py"], b.meta.checks, b.files["surprise.py"])


def _swap(code: str, old: str, new: str) -> str:
    assert code.count(old) == 1, f"{code.count(old)} matches for {old!r}"
    return code.replace(old, new)


def _fails(build_id: str, *swaps: tuple[str, str]) -> dict[str, str]:
    b = get_prep().machine[build_id]
    code = b.files["sample.py"]
    for old, new in swaps:
        code = _swap(code, old, new)
    r = _judge(b, code)
    assert r["error"] is None, r["error"]
    return {t["name"]: t["message"] for t in r["tests"] if not t["passed"]}


@pytest.mark.parametrize("build_id", BUILDS)
def test_the_sample_passes_everything(build_id: str) -> None:
    b = get_prep().machine[build_id]
    r = _judge(b, b.files["sample.py"])
    assert r["error"] is None and r["ok"], [t for t in r["tests"] if not t["passed"]]
    assert not r["findings"]
    assert len(r["tests"]) == sum(b.count(s) for s in machine.STAGES)


@pytest.mark.parametrize("build_id", BUILDS)
def test_an_unfinished_file_says_what_is_missing(build_id: str) -> None:
    b = get_prep().machine[build_id]
    for code, words in (("", f"no class named {b.meta.entry} yet"),
                        (f"class {b.meta.entry}:\n    def __init__(self, *a, **k): pass\n", "has no method ")):
        r = _judge(b, code)
        assert r["error"] is None and not r["ok"]
        assert not any(t["passed"] for t in r["tests"])
        assert all(words in t["message"] or "no class named" in t["message"] for t in r["tests"]), [t["message"] for t in r["tests"]]


def test_bnpl_wrong_builds_fail_for_their_own_reason() -> None:
    check_pay_take = _fails("bnpl", ("        amount = self._inventory.take(items)  # before the payment, so nobody else can buy these\n",
                                     "        amount = self._inventory.take(items)\n        self._inventory.give_back(items)\n"),
                            ("            self._inventory.give_back(items)\n            raise\n",
                             "            raise\n        for n, q in items.items():\n            self._inventory._count[n] -= q\n"))
    assert set(check_pay_take) == {"test_two_buyers_last_unit"}
    assert "both asha and ravi" in check_pay_take["test_two_buyers_last_unit"]

    keeps_stock = _fails("bnpl", ("            self._inventory.give_back(items)\n            raise\n", "            raise\n"))
    assert set(keeps_stock) == {"test_over_the_limit_keeps_stock", "test_failed_payment_gives_stock_back",
                                "test_three_late_orders_block_bnpl"}
    assert keeps_stock["test_failed_payment_gives_stock_back"] == "pens left: got 3, expected 5"

    early = _fails("bnpl", ('"DELAYED" if on > self', '"DELAYED" if on >= self'))
    assert early["test_day_30_is_on_time"] == "status on day 30: got 'DELAYED', expected 'PENDING'"

    no_surprise = _fails("bnpl", ("        if customer.is_blocked(on):\n            raise ShopError(\"Too many delayed orders\")\n", ""))
    assert set(no_surprise) == {"test_three_late_orders_block_bnpl"}


def test_twitter_wrong_builds_fail_for_their_own_reason() -> None:
    sorts_all = _fails("twitter", ("heapq.merge(*(p.newest_first() for p in self._people), key=lambda post: -post.number)",
                                   "iter(sorted((q for p in self._people for q in p.newest_first()), key=lambda q: -q.number))"))
    assert set(sorts_all) == {"test_many_busy_people"} and "you need 10" in sorts_all["test_many_busy_people"]

    by_time = _fails("twitter", ("key=lambda post: -post.number", "key=lambda post: -post.at"))
    assert "test_same_second" in by_time and "third" in by_time["test_same_second"]

    counts_likes = _fails("twitter", ("liked_by: set[str] = field(default_factory=set)", "liked_by: list[str] = field(default_factory=list)"),
                          ("liked_by.add(", "liked_by.append("), ("liked_by.discard(", "liked_by.remove("))
    assert counts_likes["test_twice_counts_once"] == "likes: got 2, expected 1"


def test_locker_wrong_builds_fail_for_their_own_reason() -> None:
    late = _fails("locker", ("        locker.parcel = Parcel(parcel_id, self._unused_code(), self._now())  # taken before the slow message\n", "        parcel = Parcel(parcel_id, self._unused_code(), self._now())\n"),
                  ("self._send_code(parcel_id, locker.parcel.code)", "self._send_code(parcel_id, parcel.code)"),
                  ("            locker.parcel = None\n            raise LockerError(\"The code could not be sent\") from error\n",
                   "            raise LockerError(\"The code could not be sent\") from error\n        locker.parcel = parcel\n"))
    assert set(late) == {"test_two_couriers_last_locker"} and "two parcels went into it" in late["test_two_couriers_last_locker"]

    any_size = _fails("locker", ("return min(free, key=lambda k: SIZES.index(k.size))", "return free[0]"))
    assert "test_smallest_that_fits" in any_size and "expected" in any_size["test_smallest_that_fits"]

    same_code = _fails("locker", ("        while (code := self._new_code()) in used:\n            pass\n        return code\n", "        return self._new_code()\n"))
    assert set(same_code) == {"test_new_code_may_repeat", "test_an_expired_code_is_still_in_use"}


# ---------- runs ----------

@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("SYSTEMCRAFT_DB_PATH", str(tmp_path / "machine.db"))
    monkeypatch.setenv("SYSTEMCRAFT_JWT_SECRET", "m" * 48)
    from backend.app.main import create_app

    with TestClient(create_app()) as c:
        yield c


def _login(client: TestClient, name: str) -> dict[str, str]:
    r = client.post("/api/auth/register", json={"username": name, "password": "correct-horse-1"}).json()
    h = {"Authorization": f"Bearer {r['accessToken']}"}
    client.put("/api/prep/plan", headers=h, json={"timelineWeeks": 13, "level": "sde2"})
    return h


def test_a_run_from_empty_file_to_review(client: TestClient) -> None:
    h = _login(client, "asha")
    b = get_prep().machine["bnpl"]
    run = client.post("/api/prep/machine/bnpl/runs", headers=h).json()
    url = f"/api/prep/machine-runs/{run['id']}"
    assert run["code"] == "" and run["surprise"] is None and run["sample"] is None and run["review"] is None
    assert client.post("/api/prep/machine/bnpl/runs", headers=h).json()["id"] == run["id"]  # still open
    client.put(url, headers=h, json={"code": "class Shop: ..."})
    assert client.get(url, headers=h).json()["code"] == "class Shop: ..."
    assert client.get(url, headers=_login(client, "ravi")).status_code == 404

    def result(passed: dict[str, int], seconds: int):
        return client.post(f"{url}/results", headers=h, json={"passed": passed, "code": "v2", "seconds": seconds})

    must, hidden, late = (b.count(s) for s in machine.STAGES)
    assert result({"must": must + 1}, 5).status_code == 400 and result({"extra": 1}, 5).status_code == 400
    assert result({"must": must - 1}, 1800).json()["surprise"] is None
    opened = result({"must": must, "hidden": 2}, 3000).json()
    assert "blocked_users" in opened["surprise"]["brief"] and opened["results"]["mustSeconds"] == 3000
    assert result({"must": must, "hidden": hidden, "surprise": late}, 5000).json()["results"]["mustSeconds"] == 3000

    done = client.post(f"{url}/finish", headers=h, json={"seconds": 5100}).json()
    assert done["finished"] and done["confidence"] == "solid" and done["code"] == "v2"
    assert "class Shop" in done["sample"]["code"] and len(done["review"]) == 4
    assert client.post(f"{url}/finish", headers=h, json={"seconds": 1}).status_code == 409
    assert client.put(url, headers=h, json={"code": "late edit"}).status_code == 409
    assert client.put(url, headers=h, json={"answers": {"extend": "One new class."}}).status_code == 200
    assert client.put(url, headers=h, json={"answers": {"nope": "x"}}).status_code == 400
    assert client.get(url, headers=h).json()["answers"] == {"extend": "One new class."}
    seen = client.get("/api/prep/machine/bnpl", headers=h).json()
    assert seen["runs"][0]["finished"] and seen["task"]["machineId"] == "bnpl"
    assert client.post("/api/prep/machine/bnpl/runs", headers=h).json()["id"] != run["id"]


def test_confidence_follows_the_results() -> None:
    full = {"must": {"passed": 5, "total": 5}, "hidden": {"passed": 4, "total": 4}, "surprise": {"passed": 2, "total": 2}}
    assert machine.confidence(full, 5400, 90) == "solid"
    assert machine.confidence(full, 5401, 90) == "ok"
    assert machine.confidence({**full, "hidden": {"passed": 1, "total": 4}}, 100, 90) == "shaky"
    assert machine.confidence({}, 100, 90) == "shaky"
