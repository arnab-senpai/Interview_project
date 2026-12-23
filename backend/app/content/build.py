"""The Build course: content/build/course.yaml and one folder per open module.

A module teaches before it asks: a work ticket told as a story, a lesson on why it happened, three sprints on
the same piece of code (each a lesson, then the learner's own code), a decision note and questions about the
learner's own system. Its folder holds:

    module.yaml               the words
    learn.md                  why it happened
    sprint-N.learn.md         the sprint's lesson; a ```task block places each small thing to build
    scenes.yaml               the pictures; a lesson places each one with a ```scene or ```bars block
    kit.py                    what the learner's code runs on (shown to the learner)
    rig.py                    the failure rig. The page calls three functions, each with the learner's class:
                              break_it(cls, sprint) -> the report, replay(cls) -> a short run step by step,
                              settings(cls, choices) -> the decision table (shapes: frontend/src/api/build.ts)
    ticket.py                 the code from the ticket
    sprint-N.start.py         what the editor opens with
    sprint-N.answer.py        one good answer
    sprint-N.tests.py         test_* functions, run by judge_harness

No web imports, so the content lint can load it. tests/test_build.py runs every answer through the rig.
"""

from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator
from pydantic.alias_generators import to_camel

BUILD_DIR = Path(__file__).resolve().parents[3] / "content" / "build"
ID = r"^[a-z0-9]+(-[a-z0-9]+)*$"


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True, alias_generator=to_camel)


class ModuleRef(_Strict):
    id: str = Field(pattern=ID)
    title: str
    ticket: str


class Part(_Strict):
    title: str
    modules: list[ModuleRef] = Field(min_length=1)


class Course(_Strict):
    title: str
    summary: str
    parts: list[Part] = Field(min_length=1)

    @model_validator(mode="after")
    def _unique(self) -> "Course":
        ids = [m.id for p in self.parts for m in p.modules]
        if len(set(ids)) != len(ids):
            raise ValueError("module ids must be unique")
        return self


class Option(_Strict):
    text: str
    correct: bool = False
    why: str


class Check(_Strict):
    question: str
    options: list[Option] = Field(min_length=3, max_length=5)

    @model_validator(mode="after")
    def _one_right(self) -> "Check":
        if sum(o.correct for o in self.options) != 1:
            raise ValueError("the check needs exactly one correct option")
        return self


class Ticket(_Strict):
    title: str
    from_: str = Field(alias="from")
    body: str
    story: str
    done: list[str] = Field(min_length=1)
    code: str = ""  # ticket.py


class Word(_Strict):
    term: str
    meaning: str


class PlanStep(_Strict):
    sprint: Literal["sprint-1", "sprint-2", "sprint-3"]
    text: str


class Plan(_Strict):
    intro: str
    steps: list[PlanStep] = Field(min_length=3, max_length=3)


class Learn(_Strict):
    title: str
    goal: str
    body: str = ""  # learn.md
    run_intro: str
    check: Check
    plan: Plan
    words: list[Word] = Field(min_length=1)


class Task(_Strict):
    """One small thing to build, placed in the lesson right after what it needs."""

    id: str = Field(pattern=ID)
    title: str
    body: str
    hints: list[str] = Field(min_length=1)
    tests: list[str] = Field(min_length=1)  # it is done when these pass


class Sprint(_Strict):
    id: Literal["sprint-1", "sprint-2", "sprint-3"]
    title: str
    goal: str
    learn: str = ""  # sprint-N.learn.md
    tasks: list[Task] = Field(min_length=1)
    words: list[Word] = Field(min_length=1)
    carry_on: bool = False  # opens with the learner's own code from the sprint before, when there is one
    after: str
    start: str = ""
    answer: str = ""
    tests: str = ""


class Run(_Strict):
    """The button that puts the learner's code through the failure rig."""

    button: str
    unlock: str  # "The power cuts unlock", before "after all 4 steps"
    ready: str   # said once every step works


class TextField(_Strict):
    id: str = Field(pattern=ID)
    label: str
    hint: str


class Decide(_Strict):
    intro: str
    settings: list[list[float]] = Field(min_length=2, max_length=6)  # what the rig's settings() compares
    fields: list[TextField] = Field(min_length=1)
    example: str


class Look(_Strict):
    system: str
    setting: str
    text: str
    url: str = Field(pattern=r"^https://")


class Work(_Strict):
    intro: str
    warning: str
    questions: list[TextField] = Field(min_length=1)
    look: list[Look] = Field(default_factory=list)


class GuideLink(_Strict):
    guide: str
    why: str


class ReadingLink(_Strict):
    """A real case to read, outside the app."""

    title: str
    url: str = Field(pattern=r"^https://")
    why: str


class Next(_Strict):
    can_do: list[str] = Field(min_length=1)
    reading: ReadingLink
    lesson: GuideLink


class Actor(_Strict):
    id: str = Field(pattern=ID)
    kind: Literal["phone", "server", "memory", "disk", "person", "board", "ledger", "shop"]
    name: str
    sub: str = ""
    keeps: bool = False  # still has its orders after a cut


class FileLine(_Strict):
    text: str
    state: Literal["ok", "new", "bad", "skip"] = "ok"


class LaneItem(_Strict):
    lines: list[str] = Field(min_length=1)
    state: Literal["plain", "hot", "good", "bad", "wrong", "risk", "gone"] = "plain"  # bad is crossed out: it was lost


class Lane(_Strict):
    """A row of small cards, such as the pages of a file. The rig's replay draws the same thing."""

    title: str
    sub: str = ""
    items: list[LaneItem] = Field(default_factory=list)


class SceneStep(_Strict):
    """What changes in this step. Everything else stays as the step before left it."""

    say: str
    clock: str = ""
    put: dict[str, list[str]] = Field(default_factory=dict)  # order -> every actor that has it from now on
    screen: dict[str, str] = Field(default_factory=dict)     # actor -> what it says ("" clears it)
    file: list[FileLine] | None = None
    lanes: list[Lane] | None = None
    focus: list[str] = Field(default_factory=list)
    lit: list[str] = Field(default_factory=list)  # pieces of text, each in exactly one line of the scene's code
    cut: Literal["power", "wipe"] | None = None  # empties every actor that doesn't keep things


class Scene(_Strict):
    id: str = Field(pattern=ID)
    title: str
    cast: list[Actor] = Field(default_factory=list, max_length=4)  # none when the lanes are the picture
    code: str = ""  # shown under the picture
    steps: list[SceneStep] = Field(min_length=2)

    @model_validator(mode="after")
    def _known_actors(self) -> "Scene":
        ids = {a.id for a in self.cast}
        if len(ids) < 2 and not self.steps[0].lanes:
            raise ValueError(f"scene {self.id} needs a cast of two or more, or lanes in its first step")
        for n, s in enumerate(self.steps, 1):
            used = {a for places in s.put.values() for a in places} | set(s.screen) | set(s.focus)
            if used - ids:
                raise ValueError(f"scene {self.id}, step {n}: not in the cast: {', '.join(sorted(used - ids))}")
            for piece in s.lit:
                if sum(piece in line for line in self.code.splitlines()) != 1:
                    raise ValueError(f"scene {self.id}, step {n}: {piece!r} must be in exactly one line of the code")
        compile(self.code, f"scene {self.id}", "exec")
        return self


class BarPart(_Strict):
    text: str
    size: float = Field(gt=0)


class BarRow(_Strict):
    label: str
    parts: list[BarPart] = Field(min_length=1)


class Bars(_Strict):
    id: str = Field(pattern=ID)
    title: str
    unit: str
    rows: list[BarRow] = Field(min_length=2)
    note: str


class Pictures(_Strict):
    scenes: list[Scene] = Field(default_factory=list)
    bars: list[Bars] = Field(default_factory=list)


TASK = re.compile(r"^```task\n(\S+)\n```", re.M)
PICTURE = re.compile(r"^\s*```(scene|bars)\n\s*(\S+)\s*\n\s*```", re.M)


class Module(_Strict):
    id: str = Field(pattern=ID)
    title: str = ""  # from course.yaml
    minutes: int = Field(ge=15, le=480)
    outcome: str
    entry: str  # the class the learner writes and the rig runs
    run: Run
    ticket: Ticket
    learn: Learn
    sprints: list[Sprint] = Field(min_length=3, max_length=3)
    decide: Decide
    work: Work
    next: Next
    pictures: Pictures = Field(default_factory=Pictures)  # scenes.yaml
    kit: str = ""
    rig: str = ""

    @model_validator(mode="after")
    def _sprints_in_order(self) -> "Module":
        if [s.id for s in self.sprints] != ["sprint-1", "sprint-2", "sprint-3"]:
            raise ValueError("a module has sprint-1, sprint-2 and sprint-3, in that order")
        return self

    @property
    def steps(self) -> list[str]:
        return ["ticket", "learn", *(s.id for s in self.sprints), "decide", "work"]

    @property
    def lessons(self) -> list[str]:
        """Every text that can place a picture."""
        return [self.ticket.story, self.learn.body, *(s.learn for s in self.sprints)]

    def check_pictures(self) -> None:
        placed = sorted(PICTURE.findall("\n".join(self.lessons)))
        drawn = sorted([("scene", s.id) for s in self.pictures.scenes] + [("bars", b.id) for b in self.pictures.bars])
        if placed != drawn:
            raise ValueError(f"each picture is placed exactly once; placed {placed}, drawn {drawn}")

    def check_tasks(self) -> None:
        for s in self.sprints:
            placed = TASK.findall(s.learn)
            if placed != [t.id for t in s.tasks]:
                raise ValueError(f"{s.id}: the lesson places tasks {placed}, module.yaml has {[t.id for t in s.tasks]}")
            tests = set(re.findall(r"^def (test_\w+)", s.tests, re.M))
            used = [t for task in s.tasks for t in task.tests]
            if sorted(used) != sorted(tests):
                raise ValueError(f"{s.id}: every test belongs to exactly one task; tasks use {used}")

    def json(self) -> dict:
        return {**self.model_dump(by_alias=True, mode="json"), "steps": self.steps}


class Build(BaseModel):
    course: Course
    modules: dict[str, Module]


def load_build(build_dir: Path = BUILD_DIR) -> Build:
    course = Course.model_validate(yaml.safe_load((build_dir / "course.yaml").read_text(encoding="utf-8")))
    titles = {m.id: m.title for p in course.parts for m in p.modules}
    modules: dict[str, Module] = {}
    for folder in sorted(p for p in build_dir.iterdir() if p.is_dir()):
        def text(name: str, folder: Path = folder) -> str:
            return (folder / name).read_text(encoding="utf-8")

        def read(name: str, folder: Path = folder) -> str:
            source = text(name, folder)
            compile(source, f"{folder.name}/{name}", "exec")
            return source

        try:
            if folder.name not in titles:
                raise ValueError("this module is not in course.yaml")
            m = Module.model_validate(yaml.safe_load(text("module.yaml")))
            if m.id != folder.name:
                raise ValueError(f"id {m.id} must match the folder name")
            m.title = titles[m.id]
            m.kit, m.rig, m.ticket.code = read("kit.py"), read("rig.py"), read("ticket.py")
            m.learn.body, m.pictures = text("learn.md"), Pictures.model_validate(yaml.safe_load(text("scenes.yaml")))
            for s in m.sprints:
                s.start, s.answer, s.tests = read(f"{s.id}.start.py"), read(f"{s.id}.answer.py"), read(f"{s.id}.tests.py")
                s.learn = text(f"{s.id}.learn.md")
            m.check_pictures()
            m.check_tasks()
        except Exception as e:  # name the folder: pydantic's message doesn't
            raise ValueError(f"build/{folder.name}: {e}") from e
        modules[m.id] = m
    return Build(course=course, modules=modules)


@lru_cache(maxsize=1)
def get_build() -> Build:
    return load_build()
