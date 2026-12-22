"""The 12-week prep plan and the DSA catalog: content/prep/plan.yaml and content/prep/dsa.yaml.

Loaded and checked here, with no web imports, so the content lint can run it too.
"""

from __future__ import annotations

import re
from datetime import date
from functools import lru_cache
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator

from .scenes import Scene, scene_ids_in
from .exercises import check_exercises, parse_exercises
from .machine import MachineBuild, check_build, load_builds
from .repair import RepairProject, check_project, load_projects

PREP_DIR = Path(__file__).resolve().parents[3] / "content" / "prep"

Difficulty = Literal["easy", "medium", "hard"]
Tier = Literal["core", "stretch"]
Track = Literal["lld", "hld", "practice"]
TaskKind = Literal["study", "problem", "design", "mock", "check", "drill"]
Language = Literal["python", "java"]
LEETCODE = "https://leetcode.com/problems/{id}/"
WRITTEN_THROUGH_WEEK = 11  # guides for weeks up to this one must exist; raise it as each week is written


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)


class Problem(_Strict):
    id: str = Field(pattern=r"^[a-z0-9]+(-[a-z0-9]+)*$")
    title: str
    difficulty: Difficulty
    tier: Tier
    # In every plan, however short: the few problems per essential pattern that a 1-month plan keeps.
    essential: bool = False


class Pattern(_Strict):
    id: str
    title: str
    week: int = Field(ge=1, le=12)
    # 1: in every plan; 2: from about 2 months; 3: the full syllabus (see backend/app/services/schedule.py).
    priority: int = Field(ge=1, le=3)
    signal: str
    problems: list[Problem] = Field(min_length=1)

    @model_validator(mode="after")
    def _essentials(self) -> "Pattern":
        for pr in self.problems:
            if pr.essential and (pr.tier != "core" or self.priority != 1):
                raise ValueError(f"problem {pr.id}: only core problems of a priority-1 pattern can be essential")
        if self.priority == 1 and not any(pr.essential for pr in self.problems):
            raise ValueError(f"pattern {self.id}: a priority-1 pattern needs at least one essential problem")
        return self


class DsaCatalog(_Strict):
    schema_version: int = Field(alias="schemaVersion")
    patterns: list[Pattern]

    @model_validator(mode="after")
    def _unique(self) -> "DsaCatalog":
        seen: set[str] = set()
        for p in self.patterns:
            for pr in p.problems:
                if pr.id in seen:
                    raise ValueError(f"problem {pr.id} is listed twice")
                seen.add(pr.id)
        if len({p.id for p in self.patterns}) != len(self.patterns):
            raise ValueError("pattern ids must be unique")
        return self


class Task(_Strict):
    id: str
    track: Track
    kind: TaskKind
    title: str
    minutes: int = Field(ge=5, le=300)
    # Which plans include it: 1 every plan, 2 from about 2 months, 3 the full 3-month syllabus, 4 longer plans only.
    priority: int = Field(ge=1, le=4)
    # A basic a learner who says they are comfortable with the track can skip.
    basics: bool = False
    # A test taken before any teaching: a learner who is new to this track does not get it.
    cold_for: Literal["dsa", "lld", "hld"] | None = Field(default=None, alias="coldFor")
    # The opposite: a first lesson that only a learner who is new to this track gets.
    new_to: Literal["dsa", "lld", "hld"] | None = Field(default=None, alias="newTo")
    # The target levels whose plans have this task; empty means all of them. Its page stays in the Library for everyone.
    only_levels: list[str] = Field(default=[], alias="onlyLevels")
    topic_id: str | None = Field(default=None, alias="topicId")
    guide_id: str | None = Field(default=None, alias="guideId")
    design_id: str | None = Field(default=None, alias="designId")
    drill_up_to_week: int | None = Field(default=None, alias="drillUpToWeek", ge=1, le=12)
    mock_id: str | None = Field(default=None, alias="mockId")
    check_id: str | None = Field(default=None, alias="checkId")
    machine_id: str | None = Field(default=None, alias="machineId")
    repair_id: str | None = Field(default=None, alias="repairId")
    # For a task with no page of its own: the screen where it is done.
    link: Literal["practice", "notes", "stories", "library-dsa", "library-lld"] | None = None
    language: Language | None = None
    java_reason: str | None = Field(default=None, alias="javaReason")

    @model_validator(mode="after")
    def _java_needs_reason(self) -> "Task":
        if self.language == "java" and not self.java_reason:
            raise ValueError(f"task {self.id} uses Java without saying why (javaReason)")
        return self


class CondensedTask(Task):
    """A short lesson that stands in for several longer ones when a plan leaves them out. It is not on any day of the
    12-week order: the schedule puts it where the first of the lessons it condenses would go, and a plan never has
    both the short lesson and one it condenses."""
    week: int = Field(ge=1, le=12)  # the week of the first lesson it condenses
    condenses: list[str] = Field(min_length=2)


class Week(_Strict):
    week: int = Field(ge=1, le=12)
    phase: str
    focus: str
    dsa_target: int = Field(alias="dsaTarget", ge=0)
    mixed: bool = False
    tasks: list[Task]


class MistakeTag(_Strict):
    id: str
    label: str


class PlanDefaults(_Strict):
    hours_per_week: float = Field(alias="hoursPerWeek")
    level: str
    language: Language
    buffer_weekday: int = Field(alias="bufferWeekday", ge=0, le=6)
    weekend_share: float = Field(alias="weekendShare", gt=0)


class TargetLevel(_Strict):
    """What a plan for one target level always holds, and what it leaves for last or leaves out."""

    id: str
    label: str
    line: str
    problems_per_pattern: int = Field(alias="problemsPerPattern", ge=1)
    patterns: list[str]
    tasks: list[str]
    later: list[str] = []
    not_asked: list[str] = Field(default=[], alias="notAsked")


class PrepPlan(_Strict):
    schema_version: int = Field(alias="schemaVersion")
    id: str
    title: str
    defaults: PlanDefaults
    mistake_tags: list[MistakeTag] = Field(alias="mistakeTags")
    weeks: list[Week]
    # Short lessons for short timelines; see CondensedTask.
    condensed: list[CondensedTask] = []
    levels: list[TargetLevel]

    @model_validator(mode="after")
    def _weeks_in_order(self) -> "PrepPlan":
        if [w.week for w in self.weeks] != list(range(1, len(self.weeks) + 1)):
            raise ValueError("weeks must run 1, 2, 3, ... with none missing")
        ids = [t.id for w in self.weeks for t in w.tasks]
        if len(ids) != len(set(ids)):
            raise ValueError("task ids must be unique")
        if self.defaults.level not in {lv.id for lv in self.levels}:
            raise ValueError(f"defaults.level {self.defaults.level} is not one of levels")
        return self


DayLevel = Literal["warmup", "core", "stretch"]
DAYS_PER_WEEK = 7
DAY_PROBLEM_MINUTES = 25  # a new problem in a day's load (matches the planner's NEW_PROBLEM_MINUTES)


class DayPlan(_Strict):
    """One day of a week in content/prep/days.yaml: what to read and solve that day."""

    day: int = Field(ge=1, le=DAYS_PER_WEEK)  # 1..7 = Monday..Sunday at the designed pace
    title: str
    level: DayLevel | None = None
    note: str | None = None
    catch_up: bool = Field(default=False, alias="catchUp")
    tasks: list[str] = Field(default_factory=list)
    problems: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def _catch_up_is_empty(self) -> "DayPlan":
        if self.catch_up and (self.tasks or self.problems):
            raise ValueError(f"day {self.day}: a catch-up day carries no new tasks or problems")
        return self


class WeekDays(_Strict):
    week: int = Field(ge=1, le=12)
    days: list[DayPlan]

    @model_validator(mode="after")
    def _seven_days(self) -> "WeekDays":
        if [d.day for d in self.days] != list(range(1, DAYS_PER_WEEK + 1)):
            raise ValueError(f"week {self.week}: days must run 1..7 with none missing")
        if sum(1 for d in self.days if d.catch_up) != 1:
            raise ValueError(f"week {self.week}: exactly one day must be the catch-up day")
        return self


class DaySet(_Strict):
    """content/prep/days.yaml: the curated day-by-day split of each week. Weeks left out are split automatically."""

    schema_version: int = Field(alias="schemaVersion")
    weeks: list[WeekDays]

    @model_validator(mode="after")
    def _unique(self) -> "DaySet":
        ns = [w.week for w in self.weeks]
        if len(ns) != len(set(ns)):
            raise ValueError("days.yaml: a week is listed twice")
        return self


class Source(_Strict):
    title: str
    url: str | None = None


ReadType = Literal["paper", "article", "postmortem", "reference"]


class ReadMeta(_Strict):
    """Where an Engineer's shelf entry points: the original, outside the app, and where it fits in the plan."""

    url: str = Field(pattern=r"^https://")
    type: ReadType
    publisher: str
    authors: str | None = None
    year: int | None = Field(default=None, ge=1970, le=2100)  # None for a living reference page
    minutes: int = Field(ge=5, le=600)  # time to read the original, not our brief
    topics: list[str] = Field(default_factory=list)  # path chapters (topic ids) it deepens
    designs: list[str] = Field(default_factory=list)  # timed designs it feeds
    weeks: list[int] = Field(min_length=1)  # plan weeks where it is suggested

    @model_validator(mode="after")
    def _weeks(self) -> "ReadMeta":
        if any(w < 1 or w > 12 for w in self.weeks):
            raise ValueError("weeks run 1..12")
        if not self.topics and not self.designs:
            raise ValueError("a shelf entry must name at least one chapter (topics) or timed design (designs)")
        return self


class GuideMeta(_Strict):
    """Front matter of content/prep/guides/<id>.md: a pattern primer, an LLD chapter or an LLD problem.
    Also content/prep/shelf/<id>.md: an Engineer's shelf entry (track shelf, kind reading), our brief on
    one outside paper, article or postmortem, with ``read`` saying where the original is."""

    id: str = Field(pattern=r"^[a-z0-9]+(-[a-z0-9]+)*$")
    title: str
    track: Literal["dsa", "lld", "hld", "behavioral", "cs", "shelf"]
    kind: Literal["primer", "chapter", "problem", "template", "reading"]
    minutes: int = Field(ge=5, le=240)
    summary: str
    language: Language = "python"
    java_reason: str | None = Field(default=None, alias="javaReason")
    pattern_id: str | None = Field(default=None, alias="patternId")
    # "lesson": a beginner lesson (Learn layer with lesson blocks, then "## Interview notes"); see check_lesson.
    format: Literal["notes", "lesson"] = "notes"
    sources: list[Source] = Field(min_length=1)
    last_verified: date = Field(alias="lastVerified")
    read: ReadMeta | None = None

    @model_validator(mode="after")
    def _java_needs_reason(self) -> "GuideMeta":
        if self.language == "java" and not self.java_reason:
            raise ValueError(f"guide {self.id} uses Java without saying why (javaReason)")
        shelf = (self.track == "shelf", self.kind == "reading", self.read is not None)
        if any(shelf) and not all(shelf):
            raise ValueError(f"guide {self.id}: a shelf entry has track shelf, kind reading and a read block, all three")
        if self.read and self.read.url not in [s.url for s in self.sources]:
            raise ValueError(f"guide {self.id}: the original ({self.read.url}) must be listed in sources")
        return self


WRITEUP_PARTS: list[tuple[str, str, int, str]] = [
    # (id, title, suggested minutes, what to write)
    ("requirements", "Requirements", 5, "Functional scope, what you leave out, and the non-functional goals that drive the design."),
    ("estimates", "Estimates", 5, "Reads and writes a second at peak, storage over the system's life, and what those numbers force."),
    ("api", "API", 5, "The calls clients make, with inputs, outputs and the errors that matter."),
    ("data", "Data model", 5, "The records, their keys, the access patterns, and which store fits them."),
    ("design", "High-level design", 10, "The boxes and arrows for the write path and the read path, and how the core problem is solved."),
    ("deep-dives", "Deep dives and trade-offs", 15, "The two or three hardest parts: what breaks at scale, what you chose and what you gave up."),
]
PART_IDS = [p[0] for p in WRITEUP_PARTS]


class FollowUp(_Strict):
    """A question the interviewer asks after the main answer, and what a strong reply says."""
    ask: str
    strong: str


class RubricItem(_Strict):
    id: str = Field(pattern=r"^[a-z0-9]+(-[a-z0-9]+)*$")
    part: Literal["requirements", "estimates", "api", "data", "design", "deep-dives"]
    text: str


class DesignPart(_Strict):
    id: Literal["requirements", "estimates", "api", "data", "design", "deep-dives"]
    hint: str | None = None  # a nudge shown while writing, design-specific
    reference: str  # markdown, shown only after submit


class Design(_Strict):
    """content/prep/designs/<id>.yaml: one timed HLD write-up."""

    schema_version: int = Field(alias="schemaVersion")
    id: str = Field(pattern=r"^[a-z0-9]+(-[a-z0-9]+)*$")
    title: str
    minutes: int = Field(default=45, ge=15, le=90)
    level: str
    prompt: str
    parts: list[DesignPart]
    rubric: list[RubricItem]
    sources: list[Source] = Field(min_length=1)
    last_verified: date = Field(alias="lastVerified")
    follow_ups: list[FollowUp] = Field(alias="followUps", min_length=3, max_length=4)

    @model_validator(mode="after")
    def _shape(self) -> "Design":
        if [p.id for p in self.parts] != PART_IDS:
            raise ValueError(f"design {self.id}: parts must be {', '.join(PART_IDS)} in that order")
        if len(self.rubric) != 12:
            raise ValueError(f"design {self.id}: the rubric has {len(self.rubric)} items, it must have 12")
        for part in PART_IDS:
            if sum(1 for r in self.rubric if r.part == part) != 2:
                raise ValueError(f"design {self.id}: part {part} needs exactly 2 rubric items")
        if len({r.id for r in self.rubric}) != 12:
            raise ValueError(f"design {self.id}: rubric ids must be unique")
        return self

    def json(self, with_reference: bool) -> dict:
        meta = {p[0]: p for p in WRITEUP_PARTS}
        parts = []
        for p in self.parts:
            _, title, minutes, ask = meta[p.id]
            item = {"id": p.id, "title": title, "minutes": minutes, "ask": ask, "hint": p.hint}
            if with_reference:
                item["reference"] = p.reference
            parts.append(item)
        return {"id": self.id, "title": self.title, "minutes": self.minutes, "level": self.level, "prompt": self.prompt,
                "parts": parts, "rubric": [r.model_dump() for r in self.rubric],
                "followUps": [f.model_dump() for f in self.follow_ups] if with_reference else [],
                "sources": [s.model_dump() for s in self.sources], "lastVerified": self.last_verified.isoformat()}


class DrillItem(_Strict):
    id: str = Field(pattern=r"^[a-z0-9]+(-[a-z0-9]+)*$")
    pattern: str
    prompt: str
    why: str
    problem: str | None = None  # a LeetCode slug from dsa.yaml


class DrillSet(_Strict):
    schema_version: int = Field(alias="schemaVersion")
    items: list[DrillItem]

    @model_validator(mode="after")
    def _unique(self) -> "DrillSet":
        if len({i.id for i in self.items}) != len(self.items):
            raise ValueError("drill item ids must be unique")
        return self


RoundKind = Literal["dsa", "lld", "hld", "behavioral"]


class RubricDimension(_Strict):
    id: str
    label: str
    look: str  # what a strong answer shows


class MockRound(_Strict):
    id: str
    kind: RoundKind
    minutes: int = Field(ge=10, le=120)
    prompt: str
    problems_up_to_week: int | None = Field(default=None, alias="problemsUpToWeek", ge=1, le=12)

    @model_validator(mode="after")
    def _dsa_needs_pool(self) -> "MockRound":
        if self.kind == "dsa" and not self.problems_up_to_week:
            raise ValueError(f"round {self.id}: a DSA round needs problemsUpToWeek")
        return self


class Mock(_Strict):
    id: str
    week: int = Field(ge=1, le=12)
    title: str
    summary: str
    rounds: list[MockRound] = Field(min_length=1)


class SampleAnswer(_Strict):
    """One good answer to a mock's question: a design in the six parts, a class design with code that runs, or a
    behavioural answer as text."""
    parts: dict[str, str] | None = None
    overview: str | None = None
    code: str | None = None
    notes: str | None = None

    @model_validator(mode="after")
    def _shape(self) -> "SampleAnswer":
        if self.parts is not None:
            if list(self.parts) != PART_IDS:
                raise ValueError(f"a sample design needs the parts {', '.join(PART_IDS)} in that order")
        elif not self.overview or bool(self.code) != bool(self.notes):
            raise ValueError("a sample needs an overview, and code comes with notes")
        return self


class MockGuide(_Strict):
    """content/prep/mock-guides/<id>.yaml: what the interviewer of a round needs, and a sample answer. The id is
    <mock id>-<round id>, or the round kind for rounds whose question is picked when the mock starts."""
    id: str
    strong: list[str] = Field(min_length=2)
    hints: list[str] = Field(min_length=2)
    follow_ups: list[FollowUp] = Field(alias="followUps", min_length=3, max_length=4)
    sample: SampleAnswer | None = None

    def json(self) -> dict:
        return {"strong": self.strong, "hints": self.hints, "followUps": [f.model_dump() for f in self.follow_ups],
                "sample": self.sample.model_dump() if self.sample else None}


class CheckItem(_Strict):
    """One question of a timed check: a LeetCode problem picked for the learner, something to write from memory, or a
    design answered cold in the six parts (its reference stays in the timed design)."""
    id: str = Field(pattern=r"^[a-z0-9]+(-[a-z0-9]+)*$")
    kind: Literal["problem", "memory", "design"]
    minutes: int = Field(ge=5, le=90)
    title: str | None = None  # memory and design items
    prompt: str | None = None
    difficulty: Literal["easy", "medium", "hard"] | None = None
    patterns: list[str] | None = None  # the pool; without it, the patterns the learner's plan has reached
    design_id: str | None = Field(default=None, alias="designId")

    @model_validator(mode="after")
    def _shape(self) -> "CheckItem":
        if self.kind == "problem" and not self.difficulty:
            raise ValueError(f"check item {self.id}: a problem needs a difficulty")
        if self.kind == "memory" and not (self.title and self.prompt):
            raise ValueError(f"check item {self.id}: needs a title and a prompt")
        if self.kind == "design" and not (self.title and self.design_id):
            raise ValueError(f"check item {self.id}: needs a title and a designId")
        return self


class Check(_Strict):
    """A baseline or checkpoint: one clock over all its items."""
    id: str
    title: str
    summary: str
    minutes: int = Field(ge=10, le=180)
    assessment: bool = False  # a full online assessment: ends with a review of where the time went
    after: str  # what to do with the result, shown at the end
    items: list[CheckItem] = Field(min_length=1)


class MockSet(_Strict):
    schema_version: int = Field(alias="schemaVersion")
    rubrics: dict[RoundKind, list[RubricDimension]]
    mocks: list[Mock]
    checks: list[Check] = []

    @model_validator(mode="after")
    def _complete(self) -> "MockSet":
        for kind in ("dsa", "lld", "hld", "behavioral"):
            if not self.rubrics.get(kind):  # type: ignore[call-overload]
                raise ValueError(f"mocks.yaml: no rubric for {kind} rounds")
        if len({m.id for m in self.mocks}) != len(self.mocks):
            raise ValueError("mock ids must be unique")
        if len({c.id for c in self.checks}) != len(self.checks):
            raise ValueError("check ids must be unique")
        return self


class StoryPrompt(_Strict):
    id: str
    label: str  # the heading in the saved note
    ask: str


class Story(_Strict):
    id: str = Field(pattern=r"^[a-z0-9]+(-[a-z0-9]+)*$")
    title: str
    asked: list[str] = Field(min_length=1)
    find: str  # where to look for this story in everyday work
    values: dict[Literal["amazon", "atlassian"], list[str]]


class StorySet(_Strict):
    """content/prep/stories.yaml: the story bank for behavioural rounds."""
    schema_version: int = Field(alias="schemaVersion")
    target: int = Field(ge=1)
    prompts: list[StoryPrompt] = Field(min_length=3)
    stories: list[Story]

    @model_validator(mode="after")
    def _unique(self) -> "StorySet":
        if len({s.id for s in self.stories}) != len(self.stories) or len({p.label for p in self.prompts}) != len(self.prompts):
            raise ValueError("story ids and prompt labels must be unique")
        if self.target > len(self.stories):
            raise ValueError("target is more than the number of stories")
        return self


class Guide:
    def __init__(self, meta: GuideMeta, body: str) -> None:
        self.meta = meta
        self.body = body

    def json(self, with_body: bool = True) -> dict:
        out = self.meta.model_dump(by_alias=True, mode="json")
        if with_body:
            out["body"] = self.body
            out["exercises"] = {ex.key: ex.json() for ex in parse_exercises(self.body) if ex.judged}
        return out

    @property
    def scene_ids(self) -> list[str]:
        return scene_ids_in(self.body)


def parse_guide(path: Path) -> Guide:
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        raise ValueError(f"{path.name}: must start with --- front matter")
    head, _, body = text[4:].partition("\n---\n")
    meta = GuideMeta.model_validate(yaml.safe_load(head))
    if meta.id != path.stem:
        raise ValueError(f"{path.name}: id {meta.id} must match the file name")
    return Guide(meta, body.strip() + "\n")


class PrepContent:
    def __init__(self, plan: PrepPlan, dsa: DsaCatalog, guides: dict[str, Guide] | None = None,
                 designs: dict[str, Design] | None = None, drills: DrillSet | None = None,
                 mocks: MockSet | None = None, days: DaySet | None = None,
                 scenes: dict[str, Scene] | None = None, mock_guides: dict[str, MockGuide] | None = None,
                 stories: StorySet | None = None, machine: dict[str, MachineBuild] | None = None,
                 repair: dict[str, RepairProject] | None = None) -> None:
        self.plan = plan
        self.machine = machine or {}
        self.machine_tasks = {t.machine_id: t.id for w in plan.weeks for t in w.tasks if t.machine_id}
        self.repair = repair or {}
        self.repair_tasks = {t.repair_id: t.id for w in plan.weeks for t in w.tasks if t.repair_id}
        self.stories = stories
        self.mock_guides = mock_guides or {}
        self.scenes = scenes or {}
        self.dsa = dsa
        self.guides = guides or {}
        self.designs = designs or {}
        self.design_tasks = {t.design_id: t.id for w in plan.weeks for t in w.tasks if t.design_id}
        self.drills = {i.id: i for i in drills.items} if drills else {}
        self.mock_set = mocks
        self.mocks = {m.id: m for m in mocks.mocks} if mocks else {}
        self.mock_tasks = {t.mock_id: t.id for w in plan.weeks for t in w.tasks if t.mock_id}
        self.checks = {c.id: c for c in mocks.checks} if mocks else {}
        self.check_tasks = {t.check_id: t.id for w in plan.weeks for t in w.tasks if t.check_id}
        self.primers = {g.meta.pattern_id: gid for gid, g in self.guides.items() if g.meta.pattern_id}
        self.problems = {pr.id: (p, pr) for p in dsa.patterns for pr in p.problems}
        self.tasks: dict[str, tuple[int, Task]] = {t.id: (w.week, t) for w in plan.weeks for t in w.tasks}
        self.tasks.update({c.id: (c.week, c) for c in plan.condensed})
        self.condensed = {c.id: c for c in plan.condensed}
        self.levels = {lv.id: lv for lv in plan.levels}
        self.weeks = {w.week: w for w in plan.weeks}
        self.curated_days = {w.week: w.days for w in days.weeks} if days else {}

    def mock_guide(self, mock_id: str, round_: MockRound) -> MockGuide | None:
        return self.mock_guides.get(f"{mock_id}-{round_.id}") or self.mock_guides.get(round_.kind)

    def week_pool(self, n: int) -> list[str]:
        """Problems that count toward week n's target, in the order to do them."""
        w = self.weeks[n]
        if not w.mixed:
            return [pr.id for p in self.dsa.patterns if p.week == n for pr in p.problems if pr.tier == "core"]
        # Mixed weeks: stretch problems, one pattern after another so a sitting mixes patterns.
        lanes = [[pr.id for pr in p.problems if pr.tier == "stretch"] for p in self.dsa.patterns]
        pool: list[str] = []
        for i in range(max(len(l) for l in lanes)):
            pool += [l[i] for l in lanes if i < len(l)]
        return pool

    def days(self, n: int) -> list[DayPlan]:
        """Week n split into 7 days: the curated split from days.yaml, or an automatic one."""
        return self.curated_days.get(n) or auto_days(self, n)

    def is_curated(self, n: int) -> bool:
        return n in self.curated_days

    def is_mixed(self, problem_id: str) -> bool:
        """A problem for the mixed weeks: naming its pattern is part of the exercise."""
        return self.problems[problem_id][1].tier == "stretch"

    def problem_json(self, problem_id: str, hide_pattern: bool = False) -> dict:
        pattern, pr = self.problems[problem_id]
        if hide_pattern:
            return {"id": pr.id, "title": pr.title, "difficulty": pr.difficulty, "tier": pr.tier, "patternId": None,
                    "patternTitle": None, "url": LEETCODE.format(id=pr.id), "primerId": None}
        return {"id": pr.id, "title": pr.title, "difficulty": pr.difficulty, "tier": pr.tier,
                "patternId": pattern.id, "patternTitle": pattern.title, "url": LEETCODE.format(id=pr.id),
                "primerId": self.primers.get(pattern.id)}

    def task_json(self, task_id: str) -> dict:
        week, t = self.tasks[task_id]
        return {"id": t.id, "week": week, "track": t.track, "kind": t.kind, "title": t.title, "minutes": t.minutes,
                "topicId": t.topic_id, "guideId": t.guide_id if t.guide_id in self.guides else None,
                "designId": t.design_id if t.design_id in self.designs else None,
                "drillUpToWeek": t.drill_up_to_week if self.drills else None,
                "mockId": t.mock_id if t.mock_id in self.mocks else None,
                "checkId": t.check_id if t.check_id in self.checks else None,
                "machineId": t.machine_id if t.machine_id in self.machine else None,
                "repairId": t.repair_id if t.repair_id in self.repair else None, "link": t.link,
                "language": t.language or self.plan.defaults.language, "javaReason": t.java_reason,
                "short": t.id in self.condensed}


def auto_days(content: "PrepContent", n: int) -> list[DayPlan]:
    """Split week n into days when days.yaml has no curated split for it.

    Six study days and one catch-up day (the plan's buffer weekday). Tasks keep their order in plan.yaml and
    the week's problems keep the pool's order (easy first within a pattern). Each day gets a share of the week's
    work in proportion to its hours (weekend days count weekendShare against 2 for a weekday), so a day lands
    near 2 hours at 15 h a week."""
    d = content.plan.defaults
    w = content.weeks[n]
    buffer = d.buffer_weekday + 1
    study = [k for k in range(1, DAYS_PER_WEEK + 1) if k != buffer]
    weight = {k: (d.weekend_share if k >= 6 else 2.0) for k in study}
    total_w = sum(weight.values())
    problems = content.week_pool(n)[: w.dsa_target]
    # Lay every item on one line of minutes, tasks and problems interleaved so each day mixes reading and solving,
    # then cut the line where each day's share of the minutes ends.
    items: list[tuple[str, str, int]] = []
    tasks = list(w.tasks)
    ti = pi = 0
    task_total = sum(t.minutes for t in tasks) or 1
    prob_total = len(problems) * DAY_PROBLEM_MINUTES or 1
    while ti < len(tasks) or pi < len(problems):
        # Take whichever stream is further behind its own share, so both spread evenly over the week.
        t_progress = sum(t.minutes for t in tasks[:ti]) / task_total
        p_progress = pi * DAY_PROBLEM_MINUTES / prob_total
        if pi >= len(problems) or (ti < len(tasks) and t_progress <= p_progress):
            items.append(("task", tasks[ti].id, tasks[ti].minutes))
            ti += 1
        else:
            items.append(("problem", problems[pi], DAY_PROBLEM_MINUTES))
            pi += 1
    total = sum(m for _, _, m in items) or 1
    bounds: list[tuple[int, float]] = []
    acc = 0.0
    for k in study:
        acc += weight[k] / total_w * total
        bounds.append((k, acc))
    buckets: dict[int, list[tuple[str, str]]] = {k: [] for k in study}
    run = 0.0
    for kind, iid, m in items:
        mid = run + m / 2
        run += m
        day = next((k for k, b in bounds if mid <= b + 1e-9), study[-1])
        buckets[day].append((kind, iid))
    titles = {p.id: p.title for p in content.dsa.patterns}
    out: list[DayPlan] = []
    for k in range(1, DAYS_PER_WEEK + 1):
        if k == buffer:
            out.append(DayPlan(day=k, title="Catch up", catchUp=True,
                               note="Nothing new today: finish what slipped earlier in the week, or rest."))
            continue
        b = buckets[k]
        pids = [iid for kind, iid in b if kind == "problem"]
        tids = [iid for kind, iid in b if kind == "task"]
        pats = list(dict.fromkeys(titles[content.problems[p][0].id] for p in pids))
        first_task = content.tasks[tids[0]][1].title if tids else None
        title = " · ".join(pats[:2]) if pats else (first_task or "Light day")
        out.append(DayPlan(day=k, title=title, tasks=tids, problems=pids))
    return out


def load_prep(prep_dir: Path = PREP_DIR) -> PrepContent:
    plan = PrepPlan.model_validate(yaml.safe_load((prep_dir / "plan.yaml").read_text(encoding="utf-8")))
    dsa = DsaCatalog.model_validate(yaml.safe_load((prep_dir / "dsa.yaml").read_text(encoding="utf-8")))
    guides = {}
    for sub in ("guides", "shelf"):
        for f in sorted((prep_dir / sub).glob("*.md")) if (prep_dir / sub).exists() else []:
            g = parse_guide(f)
            if (sub == "shelf") != (g.meta.kind == "reading"):
                raise ValueError(f"{f.name}: shelf entries (kind reading) live in content/prep/shelf, and only they do")
            if g.meta.id in guides:
                raise ValueError(f"{f.name}: id {g.meta.id} is used twice")
            guides[g.meta.id] = g
    designs = {}
    for f in sorted((prep_dir / "designs").glob("*.yaml")) if (prep_dir / "designs").exists() else []:
        d = Design.model_validate(yaml.safe_load(f.read_text(encoding="utf-8")))
        if d.id != f.stem:
            raise ValueError(f"{f.name}: id {d.id} must match the file name")
        designs[d.id] = d
    drills = mocks = None
    if (prep_dir / "drills.yaml").exists():
        drills = DrillSet.model_validate(yaml.safe_load((prep_dir / "drills.yaml").read_text(encoding="utf-8")))
    if (prep_dir / "mocks.yaml").exists():
        mocks = MockSet.model_validate(yaml.safe_load((prep_dir / "mocks.yaml").read_text(encoding="utf-8")))
    days = None
    if (prep_dir / "days.yaml").exists():
        days = DaySet.model_validate(yaml.safe_load((prep_dir / "days.yaml").read_text(encoding="utf-8")))
    scenes = {}
    for f in sorted((prep_dir / "scenes").glob("*.yaml")) if (prep_dir / "scenes").exists() else []:
        sc = Scene.model_validate(yaml.safe_load(f.read_text(encoding="utf-8")))
        if sc.id != f.stem:
            raise ValueError(f"{f.name}: id {sc.id} must match the file name")
        scenes[sc.id] = sc
    mock_guides = {}
    for f in sorted((prep_dir / "mock-guides").glob("*.yaml")) if (prep_dir / "mock-guides").exists() else []:
        mg = MockGuide.model_validate(yaml.safe_load(f.read_text(encoding="utf-8")))
        if mg.id != f.stem:
            raise ValueError(f"{f.name}: id {mg.id} must match the file name")
        mock_guides[mg.id] = mg
    stories = None
    if (prep_dir / "stories.yaml").exists():
        stories = StorySet.model_validate(yaml.safe_load((prep_dir / "stories.yaml").read_text(encoding="utf-8")))
    return PrepContent(plan, dsa, guides, designs, drills, mocks, days, scenes, mock_guides, stories,
                       load_builds(prep_dir / "machine"), load_projects(prep_dir / "repair"))



LESSON_OPEN = re.compile(r"^:::(\w+)\b")
LESSON_KINDS = {"think", "qa", "exercise"}
NOTES_HEADING = "## Interview notes"


def check_lesson(gid: str, body: str, is_lesson: bool) -> list[str]:
    """Lesson blocks (:::think, :::qa, :::exercise Title ... :::) must close and be well formed. A guide whose
    format is "lesson" must use each kind and end with the Interview notes layer."""
    errors: list[str] = []
    kinds: list[str] = []
    open_kind: str | None = None
    block: list[str] = []
    in_fence = False
    seen_notes = False
    for line in body.splitlines():
        t = line.strip()
        if t.startswith("```"):
            in_fence = not in_fence
        if in_fence and not t.startswith("```"):
            if open_kind:
                block.append(line)
            continue
        m = LESSON_OPEN.match(t)
        if m and t != ":::":
            if open_kind:
                errors.append(f"guide {gid}: :::{m.group(1)} opens inside :::{open_kind}")
            if m.group(1) not in LESSON_KINDS:
                errors.append(f"guide {gid}: unknown lesson block :::{m.group(1)}")
            open_kind, block = m.group(1), []
            continue
        if t == ":::":
            if not open_kind:
                errors.append(f"guide {gid}: a ::: closes no lesson block")
                continue
            text = "\n".join(block)
            if open_kind == "qa" and not any(b.startswith("? ") for b in block):
                errors.append(f"guide {gid}: a :::qa block has no '? ' question")
            if open_kind == "exercise" and "--- answer" not in text:
                errors.append(f"guide {gid}: an exercise has no '--- answer'")
            if open_kind == "think" and not text.strip():
                errors.append(f"guide {gid}: a :::think block is empty")
            kinds.append(open_kind)
            open_kind = None
            continue
        if open_kind:
            block.append(line)
        elif t == NOTES_HEADING:
            seen_notes = True
        elif t.startswith("## ") and seen_notes:
            errors.append(f"guide {gid}: section '{t[3:]}' comes after Interview notes, which must be last")
    if open_kind:
        errors.append(f"guide {gid}: :::{open_kind} is not closed")
    if is_lesson:
        for k in sorted(LESSON_KINDS - set(kinds)):
            errors.append(f"guide {gid}: a lesson needs at least one :::{k} block")
        if sum(1 for line in body.splitlines() if line.strip() == NOTES_HEADING) != 1:
            errors.append(f"guide {gid}: a lesson needs exactly one '{NOTES_HEADING}' section, at the end")
        learn = body.split(NOTES_HEADING, 1)[0]
        if any(sid not in learn for sid in scene_ids_in(body)):
            errors.append(f"guide {gid}: scenes belong in the Learn layer, before Interview notes")
    return errors


def check_prep(content: PrepContent, topic_ids: set[str] | None = None) -> list[str]:
    """Cross-checks the models cannot make alone. Returns error strings (empty when fine)."""
    errors: list[str] = []
    for w in content.plan.weeks:
        if w.mixed:
            continue
        core = sum(1 for p in content.dsa.patterns if p.week == w.week for pr in p.problems if pr.tier == "core")
        if core != w.dsa_target:
            errors.append(f"week {w.week}: dsaTarget {w.dsa_target} but its patterns have {core} core problems")
    stretch = sum(1 for p in content.dsa.patterns for pr in p.problems if pr.tier == "stretch")
    mixed_target = sum(w.dsa_target for w in content.plan.weeks if w.mixed)
    if mixed_target > stretch:
        errors.append(f"mixed weeks ask for {mixed_target} problems but only {stretch} stretch problems exist")
    week_tasks = {t.id: (w.week, t) for w in content.plan.weeks for t in w.tasks}
    for c in content.plan.condensed:
        if c.id in week_tasks:
            errors.append(f"condensed {c.id}: id is also a week task")
        if c.priority != 1:
            errors.append(f"condensed {c.id}: must be priority 1 (it is what short plans keep)")
        if c.guide_id and content.guides and c.guide_id not in content.guides:
            errors.append(f"condensed {c.id}: guide {c.guide_id} does not exist")
        for tid in c.condenses:
            if tid not in week_tasks:
                errors.append(f"condensed {c.id}: condenses unknown task {tid}")
            elif week_tasks[tid][1].track != c.track:
                errors.append(f"condensed {c.id}: condenses {tid} from another track")
        if all(tid in week_tasks for tid in c.condenses) and c.week != min(week_tasks[t][0] for t in c.condenses):
            errors.append(f"condensed {c.id}: week should be {min(week_tasks[t][0] for t in c.condenses)}")
    patterns = {p.id for p in content.dsa.patterns}
    for lv in content.plan.levels:
        errors += [f"level {lv.id}: unknown pattern {p}" for p in lv.patterns if p not in patterns]
        listed = [*lv.tasks, *lv.later, *lv.not_asked]
        errors += [f"level {lv.id}: unknown task {t}" for t in listed if t not in week_tasks]
        errors += [f"level {lv.id}: task {t} is listed twice" for t in sorted({t for t in listed if listed.count(t) > 1})]
    for gid, g in content.guides.items():
        if g.meta.pattern_id and g.meta.pattern_id not in patterns:
            errors.append(f"guide {gid}: patternId {g.meta.pattern_id} is not a pattern in dsa.yaml")
        if g.body.count("```") % 2:
            errors.append(f"guide {gid}: a code fence is not closed")
        errors += check_lesson(gid, g.body, g.meta.format == "lesson")
        errors += check_exercises(gid, g.body)
        for sid in scene_ids_in(g.body):
            sc = content.scenes.get(sid)
            if not sc:
                errors.append(f"guide {gid}: scene {sid} has no file in content/prep/scenes")
            elif sc.guide != gid:
                errors.append(f"guide {gid}: places scene {sid}, which belongs to guide {sc.guide}")
    for sid, sc in content.scenes.items():
        placed = scene_ids_in(content.guides[sc.guide].body).count(sid) if sc.guide in content.guides else 0
        if placed != 1:
            errors.append(f"scene {sid}: guide {sc.guide} must place it exactly once (found {placed})")
    # A task may name a guide that is still being written (content runs a week ahead),
    # but weeks up to WRITTEN_THROUGH_WEEK must be complete.
    for w in content.plan.weeks:
        for t in w.tasks:
            if t.guide_id and t.guide_id not in content.guides and w.week <= WRITTEN_THROUGH_WEEK:
                errors.append(f"task {t.id}: guideId {t.guide_id} has no file in content/prep/guides")
    seen_designs: set[str] = set()
    for w in content.plan.weeks:
        for t in w.tasks:
            if not t.design_id:
                continue
            if t.design_id in seen_designs:
                errors.append(f"task {t.id}: designId {t.design_id} is used by another task")
            seen_designs.add(t.design_id)
            if t.kind != "design":
                errors.append(f"task {t.id}: only design tasks may have a designId")
            if t.design_id not in content.designs and w.week <= WRITTEN_THROUGH_WEEK:
                errors.append(f"task {t.id}: designId {t.design_id} has no file in content/prep/designs")
    for did, d in content.designs.items():
        if did not in content.design_tasks:
            errors.append(f"design {did}: no task in plan.yaml points to it")
        for p in d.parts:
            if p.reference.count("```") % 2:
                errors.append(f"design {did}: a code fence in part {p.id} is not closed")
    for item in content.drills.values():
        if item.pattern not in patterns:
            errors.append(f"drill {item.id}: pattern {item.pattern} is not in dsa.yaml")
        if item.problem:
            if item.problem not in content.problems:
                errors.append(f"drill {item.id}: problem {item.problem} is not in dsa.yaml")
            elif content.problems[item.problem][0].id != item.pattern:
                errors.append(f"drill {item.id}: problem {item.problem} belongs to another pattern")
    drilled = {i.pattern for i in content.drills.values()}
    if content.drills and patterns - drilled:
        errors.append(f"drills: no item for patterns {sorted(patterns - drilled)}")
    for w in content.plan.weeks:
        for t in w.tasks:
            if t.mock_id and t.mock_id not in content.mocks:
                errors.append(f"task {t.id}: mockId {t.mock_id} is not in mocks.yaml")
            if t.mock_id and t.kind != "mock":
                errors.append(f"task {t.id}: only mock tasks may have a mockId")
            if t.check_id and t.check_id not in content.checks:
                errors.append(f"task {t.id}: checkId {t.check_id} is not in mocks.yaml")
            if t.check_id and t.kind != "check":
                errors.append(f"task {t.id}: only check tasks may have a checkId")
            if t.kind == "check" and not t.check_id:
                errors.append(f"task {t.id}: a check needs a checkId, so it has a page of its own")
            if t.machine_id and t.machine_id not in content.machine:
                errors.append(f"task {t.id}: machineId {t.machine_id} has no folder in content/prep/machine")
            if t.repair_id and t.repair_id not in content.repair:
                errors.append(f"task {t.id}: repairId {t.repair_id} has no folder in content/prep/repair")
            if t.drill_up_to_week and t.kind != "drill":
                errors.append(f"task {t.id}: only drill tasks may have drillUpToWeek")
            errors += [f"task {t.id}: onlyLevels names unknown level {x}" for x in t.only_levels if x not in content.levels]
    for bid, b in content.machine.items():
        errors += check_build(b)
        if bid in content.machine_tasks and content.tasks[content.machine_tasks[bid]][1].minutes < b.meta.minutes:
            errors.append(f"machine/{bid}: its task has fewer minutes than the build")
    for rid, project in content.repair.items():
        errors += check_project(project)
        if rid in content.repair_tasks and content.tasks[content.repair_tasks[rid]][1].minutes < project.meta.minutes:
            errors.append(f"repair/{rid}: its task has fewer minutes than the project")
    for cid, c in content.checks.items():
        if cid not in content.check_tasks:
            errors.append(f"check {cid}: no task in plan.yaml points to it")
        elif content.tasks[content.check_tasks[cid]][1].minutes != c.minutes:
            errors.append(f"check {cid}: its minutes differ from its task's")
        if sum(i.minutes for i in c.items) > c.minutes:
            errors.append(f"check {cid}: its items need more than its {c.minutes} minutes")
        for i in c.items:
            for p in i.patterns or []:
                if p not in patterns:
                    errors.append(f"check {cid}: item {i.id} names unknown pattern {p}")
            if i.design_id and i.design_id not in content.designs:
                errors.append(f"check {cid}: design {i.design_id} has no file in content/prep/designs")
    for mid, m in content.mocks.items():
        if mid not in content.mock_tasks:
            errors.append(f"mock {mid}: no task in plan.yaml points to it")
        elif content.tasks[content.mock_tasks[mid]][0] != m.week:
            errors.append(f"mock {mid}: week {m.week} differs from its task's week")
        for r in m.rounds:
            mg = content.mock_guide(mid, r)
            if not mg:
                errors.append(f"mock {mid}: round {r.id} has no file in content/prep/mock-guides")
            elif r.kind != "dsa" and (not mg.sample or bool(mg.sample.parts) != (r.kind == "hld")
                                      or bool(mg.sample.code) != (r.kind == "lld")):
                errors.append(f"mock {mid}: round {r.id} needs a sample answer for a {r.kind} round")
    used = {k for mid, m in content.mocks.items() for r in m.rounds for k in (f"{mid}-{r.id}", r.kind)}
    errors += [f"mock guide {k}: no mock round uses it" for k in content.mock_guides if k not in used]
    for w in content.plan.weeks:
        for t in w.tasks:
            if not any((t.topic_id, t.guide_id, t.design_id, t.drill_up_to_week, t.mock_id, t.check_id, t.machine_id,
                        t.repair_id, t.link)):
                errors.append(f"task {t.id}: nothing to open; give it a guideId, topicId, designId or link")
    errors += check_days(content)
    errors += check_shelf(content, topic_ids)
    if topic_ids is not None:
        for w in content.plan.weeks:
            for t in w.tasks:
                if t.topic_id and t.topic_id not in topic_ids:
                    errors.append(f"task {t.id}: topicId {t.topic_id} is not a chapter or design in this app")
    return errors


SHELF_SECTIONS = ["## Why read it", "## What to look for", "## Key ideas", "## Use it in an interview"]


def check_shelf(content: PrepContent, topic_ids: set[str] | None = None) -> list[str]:
    """Engineer's shelf entries: the brief has its four sections in order, and every link into the plan resolves."""
    errors: list[str] = []
    urls: dict[str, str] = {}
    for gid, g in content.guides.items():
        r = g.meta.read
        if not r:
            continue
        heads = [line.strip() for line in g.body.splitlines() if line.startswith("## ")]
        if heads != SHELF_SECTIONS:
            errors.append(f"shelf {gid}: sections must be {', '.join(h[3:] for h in SHELF_SECTIONS)} in that order")
        if r.url in urls:
            errors.append(f"shelf {gid}: same original as {urls[r.url]}")
        urls[r.url] = gid
        for d in r.designs:
            if d not in content.designs:
                errors.append(f"shelf {gid}: design {d} is not in content/prep/designs")
        if topic_ids is not None:
            for t in r.topics:
                if t not in topic_ids:
                    errors.append(f"shelf {gid}: topic {t} is not a chapter in this app")
    return errors


DAY_LOAD_LIMIT = {False: 150, True: 190}  # minutes of new work a weekday / weekend day may carry at 15 h a week


def check_days(content: PrepContent) -> list[str]:
    """days.yaml against plan.yaml and dsa.yaml: each task once, problems from the week's pool, the target met."""
    errors: list[str] = []
    for n, days in content.curated_days.items():
        if n not in content.weeks:
            errors.append(f"days.yaml week {n}: no such week in plan.yaml")
            continue
        w = content.weeks[n]
        pool = set(content.week_pool(n))
        listed_tasks = [t for d in days for t in d.tasks]
        listed_problems = [p for d in days for p in d.problems]
        own = [t.id for t in w.tasks]
        for t in sorted(set(own) - set(listed_tasks)):
            errors.append(f"days.yaml week {n}: task {t} is on no day")
        for t in sorted(set(listed_tasks) - set(own)):
            errors.append(f"days.yaml week {n}: task {t} is not a week {n} task in plan.yaml")
        for t in sorted({t for t in listed_tasks if listed_tasks.count(t) > 1}):
            errors.append(f"days.yaml week {n}: task {t} is on more than one day")
        for p in listed_problems:
            if p not in pool:
                errors.append(f"days.yaml week {n}: problem {p} is not in week {n}'s pool")
        for p in sorted({p for p in listed_problems if listed_problems.count(p) > 1}):
            errors.append(f"days.yaml week {n}: problem {p} is on more than one day")
        if len(set(listed_problems)) < w.dsa_target:
            errors.append(f"days.yaml week {n}: {len(set(listed_problems))} problems, fewer than dsaTarget {w.dsa_target}")
        for d in days:
            tasks = [content.tasks[t][1] for t in d.tasks if t in content.tasks]
            # Nobody gets both: a cold test is for people who know the track, a first lesson for people who do not.
            load = max(sum(t.minutes for t in tasks if not getattr(t, never) and t.id not in lv.not_asked
                           and lv.id in (t.only_levels or [lv.id]))
                       for lv in content.levels.values() for never in ("new_to", "cold_for")) \
                + DAY_PROBLEM_MINUTES * len(d.problems)
            if load > DAY_LOAD_LIMIT[d.day >= 6]:
                errors.append(f"days.yaml week {n} day {d.day}: {load} minutes of new work is too much for one day")
    return errors


@lru_cache(maxsize=1)
def get_prep() -> PrepContent:
    return load_prep()
