"""Fit the syllabus to the learner's timeline: which items a plan keeps, and on which day each one falls.

The spine is the hand-made 12-week order (content/prep/days.yaml, or the automatic split for a week it leaves out):
every task and problem once, each topic a day or more before the problem or design that uses it. Every item has a
priority, which depends on the learner's target level (levels in plan.yaml):

- 1: in every plan for that level, however short: the level's must list, with two problems for each of its patterns
- 2: joins from about 2 months
- 3: the full 3-month syllabus
- 4: longer plans only

The learner gives a timeline (weeks), a start day and the time they have on a usual weekday and weekend day. The
budget is the time of every study day in the timeline (catch-up Fridays and the last day, a rest day, carry no new
work). The first problem of each pattern also carries the time of that pattern's lesson. Priority 1 always joins; then
priority 2, 3 and 4 items join in spine order until the next one does not fit.
The kept items, still in spine order, are laid on the days so each day's share of the work matches its share of the
time: an evening with an hour gets half of what a two-hour evening gets.

Mocks are placed first: on the days with the most time, never two on one day, and the last one finished at least a
week before the plan ends, so there is time to fix what it shows. A mock longer than the day is split into rounds
over the next study days.

When priority 1 alone needs more time than the budget, nothing essential is dropped: the days carry more than the
learner said they have, ``fits`` is false, and ``weekday_minutes_needed`` says what would fit.
"""

from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass, field, replace
from datetime import date, timedelta
from functools import lru_cache
from typing import Literal

from backend.app.content.prep import PrepContent, TargetLevel, get_prep

TrackLevel = Literal["new", "rusty", "comfortable"]
TRACKS = ("dsa", "lld", "hld")

NEW_PROBLEM_MINUTES = 25
RESOLVE_OVERHEAD = 1.15  # re-solves add about 15% on top of each new problem
CATCH_UP_WEEKDAY = 4  # Friday (Monday = 0): catch-up only, no new work
MIN_WEEKS, MAX_WEEKS = 3, 26
SLACK = 1.02  # a plan may run 2% over the stated time (about 2 minutes on a 2-hour day)
SKIM_MINUTES = 15  # a pattern lesson for a learner comfortable with DSA
LONG_TASK_MINUTES = 120  # a long redo waits for a weekend day, when weekends have the time
FINAL_MOCK_GAP_DAYS = 7  # days between the end of the last mock and the plan's last day
MOCK_GAP_DAYS = 3  # days between two mocks, when the plan has room
MAX_MOCK_DAYS = 3  # a mock has at most three rounds, so it spreads over at most three days


@dataclass(frozen=True)
class Item:
    kind: Literal["task", "problem"]
    id: str
    minutes: int
    priority: int
    track: str  # dsa | lld | hld | practice
    source_week: int  # where the 12-week order puts it
    source_day: int
    long: bool = False
    lesson: int = 0  # minutes to read the pattern's lesson, on the first problem of the pattern in the plan

    @property
    def cost(self) -> float:
        return self.minutes * RESOLVE_OVERHEAD + self.lesson if self.kind == "problem" else float(self.minutes)


@dataclass
class Day:
    date: date
    day: int  # 1..7 = Monday..Sunday
    minutes: int  # time for new work that day (0 on catch-up, rest and before-start days)
    catch_up: bool
    off: bool  # before the plan starts
    rest: bool  # the plan's last day
    items: list[Item] = field(default_factory=list)
    title: str = ""
    level: str | None = None
    note: str | None = None
    mock: str | None = None  # a mock with a round on this day
    mock_minutes: int = 0  # the part of this day's time that mock takes
    mock_part: int = 0  # 1 on the mock's first day, 2 and 3 on the days it carries on
    mock_parts: int = 0

    @property
    def free(self) -> int:
        """Time left for everything that is not a mock."""
        return self.minutes - self.mock_minutes

    @property
    def tasks(self) -> list[str]:
        return [i.id for i in self.items if i.kind == "task"]

    @property
    def problems(self) -> list[str]:
        return [i.id for i in self.items if i.kind == "problem"]


@dataclass
class Week:
    week: int
    days: list[Day]
    phase: str = ""
    focus: str = ""  # the week's DSA patterns, or its first tasks when it has no new problems
    also: str = ""  # the first LLD and system design subjects, when focus names the patterns
    short: bool = False  # the first week when the plan starts after a Monday

    @property
    def start(self) -> date:
        return self.days[0].date

    @property
    def end(self) -> date:
        return self.days[-1].date

    @property
    def items(self) -> list[Item]:
        return [i for d in self.days for i in d.items]

    @property
    def tasks(self) -> list[str]:
        return [i.id for i in self.items if i.kind == "task"]

    @property
    def problems(self) -> list[str]:
        return [i.id for i in self.items if i.kind == "problem"]


@dataclass
class Schedule:
    start: date
    timeline_weeks: int
    weeks: list[Week]
    kept: list[Item]
    left_out: list[Item]  # not in this timeline; still in the Library
    skipped: list[Item]  # basics of a track the learner is comfortable with
    budget_minutes: float
    need_minutes: float
    weekday_minutes: int
    weekend_minutes: int
    item_week: dict[str, int] = field(default_factory=dict)

    @property
    def n_weeks(self) -> int:
        return len(self.weeks)

    @property
    def end(self) -> date:
        return self.weeks[-1].end

    @property
    def fits(self) -> bool:
        return self.need_minutes <= self.budget_minutes * SLACK

    @property
    def weekday_minutes_needed(self) -> int:
        """Weekday time (weekends scaled the same way) that would carry the kept work, in 15-minute steps."""
        if self.fits or not self.budget_minutes:
            return self.weekday_minutes
        return int(math.ceil(self.weekday_minutes * self.need_minutes / self.budget_minutes / 15) * 15)

    def week(self, n: int) -> Week:
        return self.weeks[n - 1]

    def has_week(self, n: int) -> bool:
        return 1 <= n <= len(self.weeks)


OLD_LEVELS = {"sde2-senior": "sde2", "staff": "senior"}  # level ids saved before the three levels


def target_level(content: PrepContent, level: str | None) -> TargetLevel:
    level = OLD_LEVELS.get(level or "", level or "")
    return content.levels.get(level) or content.levels[content.plan.defaults.level]


@lru_cache(maxsize=16)
def _must_problems(content: PrepContent, level_id: str) -> frozenset[str]:
    """The level's must problems: each of its patterns' first few, the essential ones first, then the core ones."""
    lv = content.levels[level_id]
    out: set[str] = set()
    for p in content.dsa.patterns:
        if p.id in lv.patterns:
            ranked = sorted(p.problems, key=lambda pr: (not pr.essential, pr.tier == "stretch"))
            out.update(pr.id for pr in ranked[:lv.problems_per_pattern])
    return frozenset(out)


def item_priority(content: PrepContent, kind: str, iid: str, level: str | None = None) -> int:
    lv = target_level(content, level)
    if kind == "task":
        if iid in lv.tasks:
            return 1
        return 4 if iid in lv.later else max(2, content.tasks[iid][1].priority)
    if iid in _must_problems(content, lv.id):
        return 1
    pattern, pr = content.problems[iid]
    if pr.essential:
        return 2
    if pr.tier == "stretch":
        return 3
    return max(2, pattern.priority)


def spine(content: PrepContent, level: str | None = None) -> list[Item]:
    """Every task and problem in the 12-week day order, with its priority for the target level."""
    out: list[Item] = []
    seen: set[str] = set()
    for n in sorted(content.weeks):
        for d in content.days(n):
            for tid in d.tasks:
                if tid in content.tasks and tid not in seen:
                    t = content.tasks[tid][1]
                    out.append(Item("task", tid, t.minutes, item_priority(content, "task", tid, level), t.track, n, d.day,
                                    long=t.minutes >= LONG_TASK_MINUTES))
                    seen.add(tid)
            for pid in d.problems:
                if pid in content.problems and pid not in seen:
                    out.append(Item("problem", pid, NEW_PROBLEM_MINUTES, item_priority(content, "problem", pid, level),
                                    "dsa", n, d.day))
                    seen.add(pid)
    return out


def _condensed_items(content: PrepContent, order: list[Item]) -> list[tuple[int, Item]]:
    """Each short lesson with the spine position of the first lesson it condenses (it goes just before it)."""
    at = {i.id: n for n, i in enumerate(order)}
    out = []
    for c in content.condensed.values():
        first = min((at[t] for t in c.condenses if t in at), default=None)
        if first is None:
            continue
        ref = order[first]
        out.append((first, Item("task", c.id, c.minutes, c.priority, c.track, ref.source_week, ref.source_day)))
    return out


def _meant_for(content: PrepContent, task_id: str, levels: dict[str, str], level: str) -> bool:
    """A first lesson for people new to a track, or a lesson for one target level, is in nobody else's plan, and not
    listed as left out either."""
    t = content.tasks[task_id][1]
    return (t.new_to is None or levels.get(t.new_to) == "new") and level in (t.only_levels or [level])


def _skippable(content: PrepContent, item: Item, levels: dict[str, str]) -> bool:
    """Basics a learner comfortable with the track can skip. Essentials are never skipped."""
    if item.priority == 1 and item.kind == "problem":
        return False
    if item.kind == "task":
        t = content.tasks[item.id][1]
        # DSA foundations (Python, recursion) live on the practice track but follow the DSA level.
        track = "dsa" if t.track == "practice" and (t.guide_id or "").startswith("dsa-") else t.track
        return t.basics and levels.get(track) == "comfortable"
    _, pr = content.problems[item.id]
    return levels.get("dsa") == "comfortable" and pr.difficulty == "easy" and not pr.essential


def calendar(start: date, weeks: int, weekday_minutes: int, weekend_minutes: int) -> list[Week]:
    """Monday-to-Sunday weeks. A start after Monday adds a short first week, so the timeline's weeks stay whole."""
    monday = start - timedelta(days=start.weekday())
    short = start.weekday() != 0
    total = weeks + (1 if short else 0)
    last = monday + timedelta(days=7 * total - 1)
    out = []
    for n in range(total):
        days = []
        for k in range(7):
            d = monday + timedelta(days=7 * n + k)
            off = d < start
            catch_up = k == CATCH_UP_WEEKDAY
            rest = d == last
            minutes = 0 if off or catch_up or rest else (weekend_minutes if k >= 5 else weekday_minutes)
            days.append(Day(d, k + 1, minutes, catch_up, off, rest))
        out.append(Week(n + 1, days, short=short and n == 0))
    return out


def _is_mock(content: PrepContent, item: Item) -> bool:
    """A mock that needs a day of its own. A single short round fits beside other work."""
    return item.kind == "task" and content.tasks[item.id][1].kind == "mock" and item.long


def _mock_span(days: list[Day], at: int, minutes: int) -> list[tuple[Day, int]]:
    """The study days a mock takes when it starts on days[at], with its minutes on each."""
    out: list[tuple[Day, int]] = []
    for d in days[at:at + MAX_MOCK_DAYS]:
        take = min(d.minutes, minutes)
        out.append((d, take))
        minutes -= take
        if minutes <= 0:
            break
    return out


def _place_mocks(content: PrepContent, weeks: list[Week], items: list[Item]) -> None:
    """Give each mock its day (or days), working back from the last one. Each goes as near as it can to its place in
    the order, on a day with the most time."""
    days = [d for w in weeks for d in w.days if d.minutes > 0]
    mocks = [i for i in items if _is_mock(content, i)]
    if not days or not mocks:
        return
    weekend = max((d.minutes for d in days if d.day >= 6), default=0)
    weekday = max((d.minutes for d in days if d.day < 6), default=0)
    total = sum(d.minutes for d in days)
    work = sum(i.cost for i in items if i not in mocks) or 1.0
    end = weeks[-1].end
    after: date | None = None  # the first day of the mock that comes next
    for k in range(len(mocks) - 1, -1, -1):
        mock = mocks[k]
        before = sum(i.cost for i in items[:items.index(mock)] if i not in mocks) / work * total
        running, ideal = 0.0, days[-1].date
        for d in days:
            running += d.minutes
            if running >= before:
                ideal = d.date
                break
        roomy_weekend = weekend >= min(mock.minutes, weekday)
        choices = []
        for at, d in enumerate(days):
            span = _mock_span(days, at, mock.minutes)
            last = span[-1][0].date
            if any(x.mock for x, _ in span) or (after and last >= after):
                continue
            choices.append(((end - last).days < FINAL_MOCK_GAP_DAYS,
                            sum(m for _, m in span) < mock.minutes,
                            after is not None and (after - last).days < MOCK_GAP_DAYS,
                            at < k,  # leave a day for each mock before this one
                            (d.day >= 6) != roomy_weekend, abs((d.date - ideal).days), at, span))
        if not choices:
            continue
        span = min(choices, key=lambda c: c[:-1])[-1]
        for part, (d, minutes) in enumerate(span, 1):
            d.mock, d.mock_minutes, d.mock_part, d.mock_parts = mock.id, minutes, part, len(span)
        span[0][0].items.append(mock)
        after = span[0][0].date


def _lay_out(content: PrepContent, weeks: list[Week], items: list[Item]) -> None:
    """Mocks first, then the other items, in order, on the study days. Each day's target is its free time times the
    ratio of work to time, taken cumulatively: an item goes on the day where the running total of work passes its
    midpoint."""
    _place_mocks(content, weeks, items)
    placed = {i.id for w in weeks for i in w.items}
    items = [i for i in items if i.id not in placed]
    days = [d for w in weeks for d in w.days if d.free > 0]
    if not days:
        return
    ratio = sum(i.cost for i in items) / sum(d.free for d in days)
    weekends = [d.minutes for d in days if d.day >= 6]
    wait = bool(weekends) and max(weekends) >= max((d.minutes for d in days if d.day < 6), default=0)
    target = 0.0
    load = 0.0
    i = 0
    held: list[Item] = []  # long items waiting for a weekend day
    for d in days:
        target += d.free * ratio
        weekend = d.day >= 6
        if weekend and held and not d.mock:
            it = held.pop(0)
            d.items.append(it)
            load += it.cost
        while i < len(items):
            it = items[i]
            if it.long and wait and not (weekend and not d.mock):
                held.append(it)
                i += 1
                continue
            if load + it.cost / 2 <= target:
                d.items.append(it)
                load += it.cost
                i += 1
            else:
                break
    # Rounding can leave the last few items: they go on the last study days, long ones on the last weekend day.
    weekend_days = [d for d in days if d.day >= 6]
    for it in held + items[i:]:
        (weekend_days[-1] if it.long and wait else days[-1]).items.append(it)


# A hand-made note that names a week number or a neighbouring day is only true in the 12-week order.
_WEEK_REF = re.compile(r"\b(weeks? \d+|this week|tomorrow|yesterday|\w+day)\b", re.IGNORECASE)
TITLE_PARTS = 3
MIXED_NAME = "Mixed practice"
_TITLE_PREFIX = re.compile(r"^(Layer \d+|Timed design|Patterns|Behavioral|Mock \d+|Recognition drill|Baseline):\s*")


def _short(title: str) -> str:
    """A task title cut to its subject: "Layer 2: load balancing" -> "Load balancing",
    "OOP pillars: encapsulation, ..." -> "OOP pillars", "Timed design: chat, 45 minutes" -> "Chat"."""
    title = _TITLE_PREFIX.sub("", title)
    for sep in (":", ",", " ("):
        title = title.split(sep)[0]
    title = title.strip()
    return title[:1].upper() + title[1:]


def item_label(content: PrepContent, tid: str) -> str:
    """A task's name where space is short, such as a row of the week: checks, mocks and drills keep their first
    clause, everything else is cut to its subject."""
    t = content.tasks[tid][1]
    return t.title.split(",")[0] if t.kind in ("mock", "check", "drill") else _short(t.title)


_KEEPS_CAPITAL = {"Python", "Java", "Thali", "Tiffin", "Splitwise", "Strategy"}


def _list_names(names: list[str], most: int = TITLE_PARTS) -> str:
    """"Two pointers", "Trees" -> "Two pointers, trees": one capital at the start, as a sentence has."""
    if not names:
        return ""
    rest = [n if n[:2].isupper() or n.split(" ")[0] in _KEEPS_CAPITAL else n[:1].lower() + n[1:] for n in names[1:most]]
    return ", ".join([names[0], *rest]) + (" and more" if len(names) > most else "")


def _pattern_name(content: PrepContent, pid: str) -> str:
    return content.problems[pid][0].title.split(":")[0].split(",")[0]


def _item_name(content: PrepContent, item: Item) -> str:
    if item.kind == "problem":
        if content.is_mixed(item.id):
            return MIXED_NAME  # the pattern's name would give the first step of the problem away
        return _pattern_name(content, item.id)
    t = content.tasks[item.id][1]
    if t.kind in ("mock", "check", "drill"):
        name = t.title.split(":")[0]
        return "Baseline checks" if name == "Baseline" else name
    name = _short(t.title)
    return f"Design: {name[:1].lower() + name[1:] if not name[:2].isupper() else name}" if t.kind == "design" else name


def _day_title(content: PrepContent, d: Day) -> str:
    """What the day holds, in its own words: the subjects of its items, lessons first."""
    names = list(dict.fromkeys(_item_name(content, i) for i in sorted(d.items, key=lambda i: i.kind == "problem")))
    if d.mock and d.mock_part > 1:
        names.insert(0, _item_name(content, _mock_item(content, d.mock)) + " continued")
    return _list_names(names)


def _mock_item(content: PrepContent, tid: str) -> Item:
    t = content.tasks[tid][1]
    return Item("task", tid, t.minutes, t.priority, t.track, content.tasks[tid][0], 1)


def _day_level(content: PrepContent, d: Day) -> str | None:
    problems = [content.problems[i.id][1] for i in d.items if i.kind == "problem"]
    if not problems:
        return None
    if all(p.tier == "stretch" for p in problems):
        return "stretch"
    return "warmup" if all(p.difficulty == "easy" for p in problems) else "core"


def _label(content: PrepContent, weeks: list[Week]) -> None:
    """Titles, levels and focus from what each day and week holds. A hand-made note stays with its day's work: it
    shows only where all of that 12-week day's items are together."""
    sources = {(n, d.day): d for n in content.weeks for d in content.days(n)}
    for w in weeks:
        for d in w.days:
            if d.items or d.mock:
                d.title = _day_title(content, d)
                d.level = _day_level(content, d)
                ids = {i.id for i in d.items}
                for key in dict.fromkeys((i.source_week, i.source_day) for i in d.items):
                    src = sources.get(key)
                    own = {t for t in src.tasks if t not in content.tasks or not (content.tasks[t][1].new_to or content.tasks[t][1].only_levels)} if src else set()
                    if src and src.note and not _WEEK_REF.search(src.note) and {*own, *src.problems} <= ids:
                        d.note = src.note
                        break
                if d.mock and d.mock_parts > 1:
                    d.note = (f"This mock is split over {d.mock_parts} study days. Do its first round today."
                              if d.mock_part == 1 else "Do the next round of the mock you started.")
            elif d.off:
                d.title = "Before your start"
            elif d.catch_up:
                d.title = "Catch-up day"
            elif d.rest:
                d.title = "Rest"
            elif not d.minutes:
                d.title = "Day off"
            else:
                d.title = "Free to review or get ahead"
        items = w.items
        if items:
            w.phase = Counter(content.weeks[i.source_week].phase for i in items).most_common(1)[0][0]
            names = list(dict.fromkeys(_item_name(content, i) for i in items if i.kind == "problem"))
            firsts = (next((i for i in items if i.track == track), None) for track in ("lld", "hld"))
            others = [_short(content.tasks[i.id][1].title) for i in firsts if i]
            w.focus = _list_names(names or others) or _day_title(content, next(d for d in w.days if d.items))
            w.also = _list_names(others).replace(", ", " and ") if names else ""
        elif w.days[-1].rest or w.week == len(weeks):
            w.phase, w.focus = "Finish", "Re-solves, review and rest"
        else:
            w.phase, w.focus = "Review", "Catch up, re-solve and review"


class _Pick:
    """The items chosen so far and the time they take, with each pattern's lesson counted once."""

    def __init__(self, content: PrepContent, lessons: dict[str, int], items: list[Item]) -> None:
        self.content, self.lessons = content, lessons
        self.keep: set[str] = set()
        self.opened: set[str] = set()
        self.used = 0.0
        for i in items:
            self.add(i)

    def cost(self, i: Item) -> float:
        if i.kind != "problem":
            return i.cost
        pattern = self.content.problems[i.id][0].id
        return i.cost + (0 if pattern in self.opened else self.lessons.get(pattern, 0))

    def add(self, i: Item) -> None:
        self.used += self.cost(i)
        self.keep.add(i.id)
        if i.kind == "problem":
            self.opened.add(self.content.problems[i.id][0].id)


def _fill(pool: list[Item], priority: int, pick: _Pick, budget: float) -> bool:
    """Add one priority's items while the budget lasts. Each track (DSA, LLD, HLD, practice) takes its items in
    spine order, and the track furthest behind its own share goes next, so a short budget trims every track a
    little rather than cutting the end of the 12 weeks. A track stops at its first item that does not fit.
    Returns whether the budget ran out."""
    lanes: dict[str, list[Item]] = {}
    for i in pool:
        if i.priority == priority:
            lanes.setdefault(i.track, []).append(i)
    totals = {t: sum(i.cost for i in items) for t, items in lanes.items()}
    taken = {t: 0.0 for t in lanes}
    pos = {t: 0 for t in lanes}
    open_lanes = set(lanes)
    full = False
    while open_lanes:
        t = min(sorted(open_lanes), key=lambda t: taken[t] / totals[t] if totals[t] else 1.0)
        it = lanes[t][pos[t]]
        if pick.used + pick.cost(it) > budget:
            open_lanes.discard(t)
            full = True
            continue
        pick.add(it)
        taken[t] += it.cost
        pos[t] += 1
        if pos[t] >= len(lanes[t]):
            open_lanes.discard(t)
    return full


def _choose(content: PrepContent, pool: list[Item], shorts: list[Item], lessons: dict[str, int],
            budget: float) -> _Pick:
    pick = _Pick(content, lessons, [i for i in pool if i.priority == 1] + shorts)
    for p in (2, 3, 4):
        if _fill(pool, p, pick, budget):
            break
    return pick


def build(content: PrepContent, start: date, weeks: int, weekday_minutes: int, weekend_minutes: int,
          levels: dict[str, str] | None = None, level: str | None = None) -> Schedule:
    levels = levels or {}
    lv = target_level(content, level)
    cal = calendar(start, weeks, weekday_minutes, weekend_minutes)
    budget = float(sum(d.minutes for w in cal for d in w.days))
    all_items = [i for i in spine(content, lv.id) if i.kind == "problem" or _meant_for(content, i.id, levels, lv.id)]
    skipped = [i for i in all_items if _skippable(content, i, levels)]
    skip_ids = {i.id for i in skipped}
    # A test before any teaching is no use to someone new to the track.
    cold = {i.id for i in all_items if i.kind == "task" and levels.get(content.tasks[i.id][1].cold_for or "") == "new"}
    out_ids = set(lv.not_asked) | cold
    pool = [i for i in all_items if i.id not in skip_ids and i.id not in out_ids]
    skim = levels.get("dsa") == "comfortable"
    lessons = {pid: SKIM_MINUTES if skim else content.guides[gid].meta.minutes for pid, gid in content.primers.items()}

    # A short lesson or the full lessons it condenses, never both. The full ones win when the plan has room for all
    # of them that come before the 3-month extras; otherwise they step aside for the short one.
    whole = _Pick(content, lessons, pool).used
    room = budget * SLACK if whole <= budget * SLACK else budget  # the slack is for finishing the list, not filling it
    pick = _choose(content, pool, [], lessons, room)
    shorts: list[tuple[int, Item]] = []
    for pos, item in _condensed_items(content, all_items):
        group = set(content.condensed[item.id].condenses)
        own = [i for i in pool if i.id in group]
        if any(i.priority == 1 for i in own) or not group & ({i.id for i in own} | set(lv.not_asked)):
            continue
        if own and not group & set(lv.not_asked) and all(i.id in pick.keep for i in own if i.priority <= 2):
            continue
        smaller = [i for i in pool if i.id not in group]
        chosen = _choose(content, smaller, [i for _, i in shorts] + [item], lessons, room)
        if chosen.used <= budget * SLACK:
            pool, pick = smaller, chosen
            shorts.append((pos, item))
    extra: dict[int, list[Item]] = {}
    for pos, item in shorts:
        extra.setdefault(pos, []).append(item)
    kept: list[Item] = []
    opened: set[str] = set()
    for n, i in enumerate(all_items):
        kept += extra.get(n, [])
        if i.id not in pick.keep:
            continue
        if i.kind == "problem":
            pattern = content.problems[i.id][0].id
            if pattern not in opened:
                opened.add(pattern)
                i = replace(i, lesson=lessons.get(pattern, 0))
        kept.append(i)
    left_out = [i for i in all_items if i.id not in pick.keep and i.id not in skip_ids]
    need = sum(i.cost for i in kept)
    _lay_out(content, cal, kept)
    _label(content, cal)
    item_week = {i.id: w.week for w in cal for i in w.items}
    return Schedule(start, weeks, cal, kept, left_out, skipped, budget, need, weekday_minutes, weekend_minutes, item_week)


@lru_cache(maxsize=256)
def _cached(content_id: int, start: date, weeks: int, weekday_minutes: int, weekend_minutes: int,
            levels: tuple[tuple[str, str], ...], level: str | None) -> Schedule:
    return build(get_prep(), start, weeks, weekday_minutes, weekend_minutes, dict(levels), level)


def for_plan(plan: dict) -> Schedule:
    """The schedule for a plan row as get_plan returns it (cached: the same answers give the same schedule)."""
    levels = tuple(sorted((plan.get("trackLevels") or {}).items()))
    return _cached(id(get_prep()), date.fromisoformat(plan["startDate"]), int(plan["timelineWeeks"]),
                   int(plan["weekdayMinutes"]), int(plan["weekendMinutes"]), levels, plan.get("level"))


def summary(content: PrepContent, items: list[Item]) -> dict[str, int]:
    """Counts a learner reads in the preview: patterns, problems, LLD lessons and problems, designs, mocks."""
    out = {"patterns": 0, "problems": 0, "lldLessons": 0, "lldProblems": 0, "hldLessons": 0, "designs": 0,
           "mocks": 0, "drills": 0, "minutes": 0}
    patterns = set()
    for i in items:
        out["minutes"] += i.minutes + i.lesson
        if i.kind == "problem":
            out["problems"] += 1
            patterns.add(content.problems[i.id][0].id)
            continue
        t = content.tasks[i.id][1]
        if t.kind == "mock":
            out["mocks"] += 1
        elif t.kind == "drill":
            out["drills"] += 1
        elif t.track == "lld":
            out["lldProblems" if t.kind == "problem" else "lldLessons"] += 1
        elif t.track == "hld":
            out["designs" if t.kind == "design" else "hldLessons"] += 1
    out["patterns"] = len(patterns)
    return out


def left_out_json(content: PrepContent, left_out: list[Item], kept: list[Item]) -> list[dict]:
    """What a timeline leaves out, for the preview: problems grouped by pattern (marked when the whole pattern is
    out), then tasks in plan order."""
    kept_patterns = {content.problems[i.id][0].id for i in kept if i.kind == "problem"}
    by_pattern: dict[str, int] = {}
    tasks: list[dict] = []
    for i in left_out:
        if i.kind == "problem":
            pid = content.problems[i.id][0].id
            by_pattern[pid] = by_pattern.get(pid, 0) + 1
        else:
            t = content.tasks[i.id][1]
            tasks.append({"kind": "task", "id": t.id, "track": t.track, "title": t.title, "taskKind": t.kind})
    patterns = [{"kind": "problems", "id": p.id, "track": "dsa", "title": p.title, "count": by_pattern[p.id],
                 "wholePattern": p.id not in kept_patterns}
                for p in content.dsa.patterns if p.id in by_pattern]
    return patterns + tasks
