"""The sample answers of the mock interviews: their code runs, and nothing shows before the learner has scored."""

from __future__ import annotations

import sys
import threading
import types
from datetime import datetime, timedelta
from typing import Any

import pytest

from backend.app.content.prep import get_prep


def _run(guide_id: str) -> dict[str, Any]:
    module = types.ModuleType(guide_id.replace("-", "_"))
    sys.modules[module.__name__] = module  # dataclasses look their module up
    exec(compile(get_prep().mock_guides[guide_id].sample.code, guide_id, "exec"), module.__dict__)
    return module.__dict__


def _at(hour: int, minute: int = 0, day: int = 4) -> datetime:
    return datetime(2027, 1, day, hour, minute)


# ---------- meeting rooms ----------

@pytest.fixture()
def rooms() -> dict[str, Any]:
    return _run("mock-2-lld")


def _office(ns: dict[str, Any]) -> Any:
    return ns["Office"]([ns["Room"]("small", 4), ns["Room"]("big", 12, frozenset({"screen"}))])


def test_rooms_touching_meetings_are_fine_and_overlaps_are_refused(rooms: dict[str, Any]) -> None:
    office = _office(rooms)
    office.book("small", _at(9), _at(10), "asha")
    office.book("small", _at(10), _at(11), "ravi")
    for start, end in [(_at(9, 30), _at(9, 45)), (_at(8), _at(12)), (_at(9, 59), _at(10, 1)), (_at(9), _at(10))]:
        with pytest.raises(rooms["RoomTaken"]):
            office.book("small", start, end, "dev")
    assert [r.name for r in office.find_free(_at(9), _at(10), 2)] == ["big"]
    assert [r.name for r in office.find_free(_at(11), _at(12), 2)] == ["small", "big"]
    assert [r.name for r in office.find_free(_at(11), _at(12), 2, {"screen"})] == ["big"]
    with pytest.raises(ValueError):
        office.book("small", _at(10), _at(10), "dev")


def test_rooms_a_series_is_all_or_nothing_and_cancels_together(rooms: dict[str, Any]) -> None:
    office = _office(rooms)
    office.book("small", _at(9, day=18), _at(10, day=18), "asha")  # the third week
    with pytest.raises(rooms["RoomTaken"]):
        office.book("small", _at(9), _at(10), "ravi", weeks=4)
    assert "small" in [r.name for r in office.find_free(_at(9), _at(10), 1)], "nothing is left half booked"
    made = office.book("big", _at(9), _at(10), "ravi", weeks=4)
    assert office.cancel(made[1].id) == 1
    assert office.cancel(made[0].id, whole_series=True) == 3
    assert len(office.find_free(_at(9) + timedelta(weeks=3), _at(10) + timedelta(weeks=3), 1)) == 2


def test_rooms_only_one_of_many_people_gets_the_room(rooms: dict[str, Any]) -> None:
    office, won = _office(rooms), []

    def grab(who: int) -> None:
        try:
            won.append(office.book("small", _at(9), _at(10), str(who)))
        except rooms["RoomTaken"]:
            pass

    threads = [threading.Thread(target=grab, args=(n,)) for n in range(20)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert len(won) == 1


# ---------- chess ----------

@pytest.fixture()
def chess() -> dict[str, Any]:
    return _run("mock-3-lld")


def _board(ns: dict[str, Any], **pieces: str) -> Any:
    return ns["Board"]({ns["square"](k): v for k, v in pieces.items()})


def _count(board: Any, color: str, depth: int) -> int:
    if depth == 0:
        return 1
    other = "b" if color == "w" else "w"
    return sum(_count(board.after(at, to), other, depth - 1) for at, p in board.pieces.items() if p[0] == color
               for to in board.reach(at) if board.is_legal(at, to))


def test_chess_move_counts_match_the_published_ones(chess: dict[str, Any]) -> None:
    # Perft from the starting position: 20, 400, 8,902. No castling or en passant is possible this early.
    assert [_count(chess["Board"].start(), "w", d) for d in (1, 2, 3)] == [20, 400, 8902]


def test_chess_checkmate_stalemate_pins_and_promotion(chess: dict[str, Any]) -> None:
    game = chess["Game"]()
    assert [game.move(*m) for m in (("f2", "f3"), ("e7", "e5"), ("g2", "g4"), ("d8", "h4"))] == [None, None, None, "b"]
    with pytest.raises(chess["IllegalMove"]):
        game.move("a2", "a3")
    sq = chess["square"]
    pinned = _board(chess, e1="wK", e2="wR", e8="bR", a8="bK")
    assert not pinned.is_legal(sq("e2"), sq("d2")) and pinned.is_legal(sq("e2"), sq("e8"))
    stale = _board(chess, a8="bK", b6="wQ", c6="wK")
    assert not stale.in_check("b") and not stale.has_legal_move("b")
    assert _board(chess, a7="wP", e1="wK", e8="bK").after(sq("a7"), sq("a8"), "N").pieces[sq("a8")] == "wN"


def test_chess_refuses_bad_moves_and_replays(chess: dict[str, Any]) -> None:
    game = chess["Game"]()
    for bad in (("e7", "e5"), ("e2", "e5"), ("e4", "e5"), ("e2", "z9"), ("a1", "a3")):
        with pytest.raises(chess["IllegalMove"]):
            game.move(*bad)
    game.move("e2", "e4")
    game.move("e7", "e5")
    sq = chess["square"]
    assert game.board_after(0).pieces == chess["Board"].start().pieces
    assert sq("e4") in game.board_after(1).pieces and sq("e7") in game.board_after(1).pieces
    assert game.board_after(2).pieces == game.board.pieces


def test_chess_clock_runs_only_for_the_player_to_move(chess: dict[str, Any]) -> None:
    now = [0.0]
    game = chess["Game"](seconds=60, now=lambda: now[0])
    now[0] = 20
    game.move("e2", "e4")
    now[0] = 50
    assert game.time_left("w") == 40 and game.time_left("b") == 30
    now[0] = 90
    assert game.move("e7", "e5") == "w" and game.result == "w"


# ---------- key-value store ----------

@pytest.fixture()
def kv() -> dict[str, Any]:
    return _run("mock-4-lld")


def test_store_nested_transactions_and_deletes(kv: dict[str, Any]) -> None:
    s = kv["Store"]()
    s.set("a", 1)
    s.begin()
    s.set("a", 2)
    s.begin()
    assert s.delete("a") and s.get("a") is None and not s.delete("a")
    s.rollback()
    assert s.get("a") == 2
    s.begin()
    s.delete("a")
    s.commit()
    assert s.get("a") is None, "the outer transaction sees the inner delete"
    s.commit()
    assert s.get("a", "gone") == "gone"
    for call in (s.commit, s.rollback):
        with pytest.raises(kv["NoTransaction"]):
            call()


def test_store_time_to_live(kv: dict[str, Any]) -> None:
    now = [0.0]
    s = kv["Store"](now=lambda: now[0])
    s.set("a", "old")
    s.begin()
    s.set("a", "new", ttl=10)
    now[0] = 9
    assert s.get("a") == "new"
    now[0] = 10
    assert s.get("a") is None, "an expired write does not bring the old value back"
    s.commit()
    assert s.remove_expired() == 1 and s.get("a") is None
    s.set("n", None)
    assert s.get("n", "default") is None


# ---------- when it shows ----------

def test_the_learner_sees_the_sample_after_scoring_and_the_interviewer_from_the_start() -> None:
    from backend.app.services.prep import _mock_json

    row = {"id": "r", "mock_id": "mock-1", "picks": "{}", "self_scores": None, "peer_scores": None, "answers": None,
           "started_on": "2027-01-01", "finished_at": None, "share_token": "t"}
    assert [r["guide"] for r in _mock_json(row, owner=True)["rounds"]] == [None, None]
    assert all(r["guide"]["hints"] for r in _mock_json(row, owner=False)["rounds"])
    row["self_scores"] = '{"hld": {"scores": {"scope": 3}, "note": null}}'
    dsa, hld = _mock_json(row, owner=True)["rounds"]
    assert dsa["guide"] is None and hld["guide"]["sample"]["parts"]["api"]


def test_follow_ups_stay_shut_until_the_write_up_is_in() -> None:
    for d in get_prep().designs.values():
        assert d.json(with_reference=False)["followUps"] == []
        assert len(d.json(with_reference=True)["followUps"]) >= 3
