"""The Build course: content/build/course.yaml and one folder per open module.

A module is a work ticket, three sprints on the same piece of code, a decision note and questions about the
learner's own system. Its folder holds:

    module.yaml               the words
    kit.py                    what the learner's code runs on (shown to the learner)
    rig.py                    the failure rig: breaks the learner's code and reports what it saw
    ticket.py                 the code from the ticket
    sprint-N.start.py         what the editor opens with
    sprint-N.answer.py        one good answer
    sprint-N.tests.py         test_* functions, run by judge_harness

No web imports, so the content lint can load it. tests/test_build.py runs every answer through the rig.
"""

from __future__ import annotations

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


class Predict(_Strict):
    question: str
    options: list[Option] = Field(min_length=3, max_length=5)

    @model_validator(mode="after")
    def _one_right(self) -> "Predict":
        if sum(o.correct for o in self.options) != 1:
            raise ValueError("the prediction needs exactly one correct option")
        return self


class Ticket(_Strict):
    title: str
    from_: str = Field(alias="from")
    body: str
    done: list[str] = Field(min_length=1)
    code_intro: str
    predict: Predict
    reveal: str
    code: str = ""  # ticket.py


class Sprint(_Strict):
    id: Literal["sprint-1", "sprint-2", "sprint-3"]
    title: str
    goal: str
    learn: str
    task: str
    hints: list[str] = Field(min_length=1)
    # What the failure run should show once the sprint is done: it loses data (and that is the lesson),
    # it loses nothing, or it loses nothing and meets the speed targets.
    expect: Literal["loses", "survives", "fast"]
    after: str
    start: str = ""
    answer: str = ""
    tests: str = ""


class Targets(_Strict):
    per_second: int = Field(gt=0)
    sale_ms: float = Field(gt=0)
    quiet_ms: float = Field(gt=0)


class TextField(_Strict):
    id: str = Field(pattern=ID)
    label: str
    hint: str


class Decide(_Strict):
    intro: str
    settings: list[tuple[int, float]] = Field(min_length=2, max_length=6)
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


class Next(_Strict):
    can_do: list[str] = Field(min_length=1)
    reading: GuideLink
    lesson: GuideLink


class Module(_Strict):
    id: str = Field(pattern=ID)
    title: str = ""  # from course.yaml
    minutes: int = Field(ge=15, le=480)
    outcome: str
    entry: str  # the class the learner writes and the rig runs
    ticket: Ticket
    sprints: list[Sprint] = Field(min_length=3, max_length=3)
    targets: Targets
    decide: Decide
    work: Work
    next: Next
    kit: str = ""
    rig: str = ""

    @model_validator(mode="after")
    def _sprints_in_order(self) -> "Module":
        if [s.id for s in self.sprints] != ["sprint-1", "sprint-2", "sprint-3"]:
            raise ValueError("a module has sprint-1, sprint-2 and sprint-3, in that order")
        return self

    @property
    def steps(self) -> list[str]:
        return ["ticket", *(s.id for s in self.sprints), "decide", "work"]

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
        def read(name: str, folder: Path = folder) -> str:
            source = (folder / name).read_text(encoding="utf-8")
            compile(source, f"{folder.name}/{name}", "exec")
            return source

        try:
            if folder.name not in titles:
                raise ValueError("this module is not in course.yaml")
            m = Module.model_validate(yaml.safe_load((folder / "module.yaml").read_text(encoding="utf-8")))
            if m.id != folder.name:
                raise ValueError(f"id {m.id} must match the folder name")
            m.title = titles[m.id]
            m.kit, m.rig, m.ticket.code = read("kit.py"), read("rig.py"), read("ticket.py")
            for s in m.sprints:
                s.start, s.answer, s.tests = read(f"{s.id}.start.py"), read(f"{s.id}.answer.py"), read(f"{s.id}.tests.py")
        except Exception as e:  # name the folder: pydantic's message doesn't
            raise ValueError(f"build/{folder.name}: {e}") from e
        modules[m.id] = m
    return Build(course=course, modules=modules)


@lru_cache(maxsize=1)
def get_build() -> Build:
    return load_build()
