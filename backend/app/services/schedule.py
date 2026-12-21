"""Fit the syllabus to the learner's timeline: which items a plan keeps, and on which day each one falls.

The spine is the hand-made 12-week order (content/prep/days.yaml, or the automatic split for a week it leaves out):
every task and problem once, each topic a day or more before the problem or design that uses it. Every item has a
priority:

- 1: in every plan, however short (essential patterns and their essential problems, the core LLD and HLD lessons,
  the designs asked most, the final mock)
- 2: joins from about 2 months
- 3: the full 3-month syllabus
- 4: longer plans only

The learner gives a timeline (weeks), a start day and the time they have on a usual weekday and weekend day. The
budget is the time of every study day in the timeline (catch-up Fridays and the last day, a rest day, carry no new
work). Priority 1 always joins; then priority 2, 3 and 4 items join in spine order until the next one does not fit.
The kept items, still in spine order, are laid on the days so each day's share of the work matches its share of the
time: an evening with an hour gets half of what a two-hour evening gets. A mock waits for the weekend. The whole
syllabus in 12 weeks starting on a Monday is the designed pace: every item stays on its hand-made day.

When priority 1 alone needs more time than the budget, nothing essential is dropped: the days carry more than the
learner said they have, ``fits`` is false, and ``weekday_minutes_needed`` says what would fit.
"""

from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass, field
from datetime import date, timedelta
from functools import lru_cache
from typing import Literal

from backend.app.content.prep import PrepContent, get_prep

TrackLevel = Literal["new", "rusty", "comfortable"]
TRACKS = ("dsa", "lld", "hld")

NEW_PROBLEM_MINUTES = 25
RESOLVE_OVERHEAD = 1.15  # re-solves add about 15% on top of each new problem
CATCH_UP_WEEKDAY = 4  # Friday (Monday = 0): catch-up only, no new work
MIN_WEEKS, MAX_WEEKS = 3, 26
LONG_TASK_MINUTES = 120  # a mock or a long redo waits for a weekend day
WEEKDAY_SHORT = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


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

    @property
    def cost(self) -> float:
        return self.minutes * RESOLVE_OVERHEAD if self.kind == "problem" else float(self.minutes)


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
    focus: str = ""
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
        return self.need_minutes <= self.budget_minutes + 1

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


def item_priority(content: PrepContent, kind: str, iid: str) -> int:
    if kind == "task":
        return content.tasks[iid][1].priority
    pattern, pr = content.problems[iid]
    if pr.essential:
        return 1
    if pr.tier == "stretch":
        return 3
    return max(2, pattern.priority)


def spine(content: PrepContent) -> list[Item]:
    """Every task and problem in the 12-week day order."""
    out: list[Item] = []
    seen: set[str] = set()
    for n in sorted(content.weeks):
        for d in content.days(n):
            for tid in d.tasks:
                if tid in content.tasks and tid not in seen:
                    t = content.tasks[tid][1]
                    out.append(Item("task", tid, t.minutes, t.priority, t.track, n, d.day,
                                    long=t.kind == "mock" or t.minutes >= LONG_TASK_MINUTES))
                    seen.add(tid)
            for pid in d.problems:
                if pid in content.problems and pid not in seen:
                    out.append(Item("problem", pid, NEW_PROBLEM_MINUTES, item_priority(content, "problem", pid),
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


def _lay_out(weeks: list[Week], items: list[Item], ratio: float) -> None:
    """Put the items, in order, on the study days. Each day's target is its time times ``ratio`` (work over time),
    taken cumulatively: an item goes on the day where the running total of work passes its midpoint."""
    days = [d for w in weeks for d in w.days if d.minutes > 0]
    if not days:
        return
    target = 0.0
    load = 0.0
    i = 0
    held: list[Item] = []  # long items waiting for a weekend day
    for d in days:
        target += d.minutes * ratio
        weekend = d.day >= 6
        if weekend and held:
            it = held.pop(0)
            d.items.append(it)
            load += it.cost
        while i < len(items):
            it = items[i]
            if it.long and not weekend:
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
    rest = held + items[i:]
    weekend_days = [d for d in days if d.day >= 6]
    for it in rest:
        (weekend_days[-1] if it.long and weekend_days else days[-1]).items.append(it)


def _designed_pace(weeks: list[Week], items: list[Item]) -> None:
    for i in items:
        weeks[i.source_week - 1].days[i.source_day - 1].items.append(i)


_WEEK_REF = re.compile(r"\bweeks? \d+", re.IGNORECASE)  # a hand-made note that names a 12-week week number
_TITLE_PREFIX = re.compile(r"^(Layer \d+|Timed design|Patterns|Behavioral|Mock \d+|Recognition drill|Baseline):\s*")


def _short(title: str) -> str:
    """A task title cut to its subject: "Layer 2: load balancing" -> "Load balancing",
    "OOP pillars: encapsulation, ..." -> "OOP pillars", "Timed design: chat, 45 minutes" -> "Chat"."""
    title = _TITLE_PREFIX.sub("", title)
    for sep in (":", ",", " ("):
        title = title.split(sep)[0]
    title = title.strip()
    return title[:1].upper() + title[1:]


def _label(content: PrepContent, weeks: list[Week], designed: bool = False) -> None:
    """Day titles and notes come from the 12-week day each day's first item belongs to (at the designed pace, from
    the same day); week phase and focus from its items (at the designed pace, from plan.yaml)."""
    titles = {(n, d.day): d for n in content.weeks for d in content.days(n)}
    started: set[tuple[int, int]] = set()
    for w in weeks:
        if designed:
            src_week = content.weeks[w.week]
            w.phase, w.focus = src_week.phase, src_week.focus
            for d in w.days:
                src = titles[(w.week, d.day)]
                d.title, d.level, d.note = src.title, src.level, src.note
            continue
        for d in w.days:
            if d.items:
                first = d.items[0]
                src = titles.get((first.source_week, first.source_day))
                d.title = src.title if src else "Study"
                d.level = src.level if src else None
                key = (first.source_week, first.source_day)
                d.note = src.note if src and key not in started and not _WEEK_REF.search(src.note or "") else None
                started.update((i.source_week, i.source_day) for i in d.items)
            elif d.off:
                d.title = "Before your start"
            elif d.catch_up:
                d.title = "Catch-up day"
            elif d.rest:
                d.title = "Rest"
            else:
                d.title = "Free: review, re-solve or get ahead"
        items = w.items
        if items:
            phases = Counter(content.weeks[i.source_week].phase for i in items)
            w.phase = phases.most_common(1)[0][0]
            patterns: list[str] = []
            for i in items:
                if i.kind == "problem":
                    title = content.problems[i.id][0].title
                    if title not in patterns:
                        patterns.append(title)
            parts = []
            if patterns:
                names = list(dict.fromkeys(p.split(":")[0].split(",")[0] for p in patterns))
                parts.append(", ".join(names[:3]) + (" and more" if len(names) > 3 else ""))
            for track, label in (("lld", "LLD"), ("hld", "HLD")):
                first = next((i for i in items if i.track == track), None)
                if first:
                    parts.append(f"{label}: {_short(content.tasks[first.id][1].title)}")
            w.focus = "; ".join(parts)
        elif w.days[-1].rest or w.week == len(weeks):
            w.phase, w.focus = "Finish", "Re-solves, review and rest"
        else:
            w.phase, w.focus = "Review", "Catch up, re-solve and review"


def _fill(pool: list[Item], priority: int, keep: set[str], used: float, budget: float) -> tuple[float, bool]:
    """Add one priority's items while the budget lasts. Each track (DSA, LLD, HLD, practice) takes its items in
    spine order, and the track furthest behind its own share goes next, so a short budget trims every track a
    little rather than cutting the end of the 12 weeks. A track stops at its first item that does not fit.
    Returns the minutes used and whether the budget ran out."""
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
        if used + it.cost > budget:
            open_lanes.discard(t)
            full = True
            continue
        keep.add(it.id)
        used += it.cost
        taken[t] += it.cost
        pos[t] += 1
        if pos[t] >= len(lanes[t]):
            open_lanes.discard(t)
    return used, full


def build(content: PrepContent, start: date, weeks: int, weekday_minutes: int, weekend_minutes: int,
          levels: dict[str, str] | None = None) -> Schedule:
    levels = levels or {}
    cal = calendar(start, weeks, weekday_minutes, weekend_minutes)
    budget = float(sum(d.minutes for w in cal for d in w.days))
    all_items = spine(content)
    skipped = [i for i in all_items if _skippable(content, i, levels)]
    skip_ids = {i.id for i in skipped}
    pool = [i for i in all_items if i.id not in skip_ids]

    # Short lessons are reserved up front, then kept only where the timeline leaves out most of what they condense.
    condensed = _condensed_items(content, all_items)
    keep = {i.id for i in pool if i.priority == 1}
    used = sum(i.cost for i in pool if i.priority == 1) + sum(i.cost for _, i in condensed)
    for p in (2, 3, 4):
        used, full = _fill(pool, p, keep, used, budget)
        if full:
            break
    minutes = {i.id: i.minutes for i in pool}
    extra: dict[int, list[Item]] = {}
    for pos, item in condensed:
        own = [t for t in content.condensed[item.id].condenses if t in minutes]
        missing = sum(minutes[t] for t in own if t not in keep)
        if own and missing * 2 >= sum(minutes[t] for t in own):
            extra.setdefault(pos, []).append(item)
            keep.add(item.id)
    if extra:
        pool = [x for n, i in enumerate(all_items) for x in (*extra.get(n, []), i) if x.id not in skip_ids]
    kept = [i for i in pool if i.id in keep]
    left_out = [i for i in pool if i.id not in keep]
    need = sum(i.cost for i in kept)
    designed = len(kept) == len(all_items) and len(cal) == len(content.weeks) and not cal[0].short
    if designed:
        _designed_pace(cal, kept)  # the whole syllabus in 12 weeks: exactly the hand-made days
    else:
        _lay_out(cal, kept, need / budget if budget else 1.0)
    _label(content, cal, designed)
    item_week = {i.id: w.week for w in cal for i in w.items}
    return Schedule(start, weeks, cal, kept, left_out, skipped, budget, need, weekday_minutes, weekend_minutes, item_week)


@lru_cache(maxsize=256)
def _cached(content_id: int, start: date, weeks: int, weekday_minutes: int, weekend_minutes: int,
            levels: tuple[tuple[str, str], ...]) -> Schedule:
    return build(get_prep(), start, weeks, weekday_minutes, weekend_minutes, dict(levels))


def for_plan(plan: dict) -> Schedule:
    """The schedule for a plan row as get_plan returns it (cached: the same answers give the same schedule)."""
    levels = tuple(sorted((plan.get("trackLevels") or {}).items()))
    return _cached(id(get_prep()), date.fromisoformat(plan["startDate"]), int(plan["timelineWeeks"]),
                   int(plan["weekdayMinutes"]), int(plan["weekendMinutes"]), levels)


def summary(content: PrepContent, items: list[Item]) -> dict[str, int]:
    """Counts a learner reads in the preview: patterns, problems, LLD lessons and problems, designs, mocks."""
    out = {"patterns": 0, "problems": 0, "lldLessons": 0, "lldProblems": 0, "hldLessons": 0, "designs": 0,
           "mocks": 0, "drills": 0, "minutes": 0}
    patterns = set()
    for i in items:
        out["minutes"] += i.minutes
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
