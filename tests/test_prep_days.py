"""content/prep/days.yaml: the 12-week plan split into daily sessions.

Plain-YAML checks against plan.yaml and dsa.yaml, so the syllabus is validated on its own.
The day loader in backend/app/content/prep.py may enforce the same rules; keep them in step."""

from __future__ import annotations

from pathlib import Path

import yaml

PREP = Path(__file__).resolve().parents[1] / "content" / "prep"
PROBLEM_MINUTES = 25
CATCH_UP_DAY = 5
WEEKEND_DAYS = {6, 7}
LIMIT = {"weekday": 140, "weekend": 150}  # 120 / 150 designed; week 9 runs a little long by design
LEVELS = {"warmup", "core", "stretch"}
RANK = {"easy": 0, "medium": 1, "hard": 2}


def _load(name: str) -> dict:
    return yaml.safe_load((PREP / name).read_text(encoding="utf-8"))


def _content():
    plan, dsa, days = _load("plan.yaml"), _load("dsa.yaml"), _load("days.yaml")
    problems = {pr["id"]: (p, pr) for p in dsa["patterns"] for pr in p["problems"]}
    return plan, problems, days


def test_every_week_has_seven_days_and_one_friday_catch_up() -> None:
    plan, _, days = _content()
    assert days["schemaVersion"] == 1
    assert [w["week"] for w in days["weeks"]] == [w["week"] for w in plan["weeks"]] == list(range(1, 13))
    for w in days["weeks"]:
        assert [d["day"] for d in w["days"]] == list(range(1, 8)), w["week"]
        for d in w["days"]:
            assert d["title"].strip()
            assert set(d) <= {"day", "title", "level", "note", "tasks", "problems", "catchUp"}, (w["week"], d["day"])
            if "level" in d:
                assert d["level"] in LEVELS
            if d["day"] == CATCH_UP_DAY:
                assert d.get("catchUp") is True and not d.get("tasks") and not d.get("problems"), w["week"]
            else:
                assert not d.get("catchUp"), (w["week"], d["day"])


def test_every_task_lands_once_in_its_own_week() -> None:
    plan, _, days = _content()
    for pw, dw in zip(plan["weeks"], days["weeks"]):
        placed = [t for d in dw["days"] for t in d.get("tasks", [])]
        assert sorted(placed) == sorted(t["id"] for t in pw["tasks"]), pw["week"]


def test_problems_cover_the_week_and_climb_in_difficulty() -> None:
    plan, problems, days = _content()
    seen: set[str] = set()
    for pw, dw in zip(plan["weeks"], days["weeks"]):
        placed = [pid for d in dw["days"] for pid in d.get("problems", [])]
        assert all(pid in problems for pid in placed), pw["week"]
        assert len(placed) == len(set(placed)) and not seen & set(placed), pw["week"]
        seen |= set(placed)
        if pw.get("mixed"):
            # Mixed weeks: exactly the target, all stretch; a trimmed target drops from the end.
            assert len(placed) == pw["dsaTarget"], pw["week"]
            assert all(problems[pid][1]["tier"] == "stretch" for pid in placed), pw["week"]
            continue
        core = [pr["id"] for p in problems.values() for pr in [p[1]]
                if p[0]["week"] == pw["week"] and pr["tier"] == "core"]
        assert sorted(placed) == sorted(core), pw["week"]
        assert len(placed) == pw["dsaTarget"]
        by_pattern: dict[str, list[int]] = {}
        for pid in placed:
            pattern, pr = problems[pid]
            by_pattern.setdefault(pattern["id"], []).append(RANK[pr["difficulty"]])
        for pattern_id, ranks in by_pattern.items():
            assert ranks == sorted(ranks), f"week {pw['week']} {pattern_id}: easy before medium before hard"


def test_each_day_fits_a_sitting() -> None:
    plan, _, days = _content()
    minutes = {t["id"]: t["minutes"] for w in plan["weeks"] for t in w["tasks"]}
    # Nobody gets both: a cold test is for people who know the track, a first lesson for people who do not.
    either = [{t["id"] for w in plan["weeks"] for t in w["tasks"] if t.get(k)} for k in ("coldFor", "newTo")]
    only = {t["id"]: t["onlyLevels"] for w in plan["weeks"] for t in w["tasks"] if "onlyLevels" in t}
    for dw in days["weeks"]:
        for d in dw["days"]:
            tasks, probs = d.get("tasks", []), d.get("problems", [])
            load = max(sum(minutes[t] for t in tasks if t not in out | set(lv.get("notAsked", [])) and lv["id"] in only.get(t, [lv["id"]]))
                       for out in either for lv in plan["levels"]) + PROBLEM_MINUTES * len(probs)
            if len(tasks) == 1 and not probs:
                continue  # one long item (a full mock loop) cannot be split
            cap = LIMIT["weekend" if d["day"] in WEEKEND_DAYS else "weekday"]
            assert load <= cap, f"week {dw['week']} day {d['day']}: {load} min"
