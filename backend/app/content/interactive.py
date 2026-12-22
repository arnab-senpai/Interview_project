"""Interactive lessons: a second way through a guide, with a small task after each idea.

One folder per guide in content/prep/interactive/<guide id>/:

    lesson.yaml            the steps: tasks, pictures, settings and questions
    <step>.md              the step's text; ```replay, ```scene and ```task blocks place the rest
    <step>.start.py        what the editor opens with          (code and solo steps)
    <step>.answer.py       one good answer
    <step>.tests.py        test_* functions, run by judge_harness
    <step>.model.py        run(**settings) -> list of results   (settings steps)
    <step>.kit.py          optional code the learner's code can use

A step is one of:

    code      a lesson beside an editor, one task per idea, and a replay of the learner's own run
    solo      one problem with no pictures and no hints, against the clock
    bucket    a token bucket to press buttons on
    settings  choices whose cost shows in numbers; the server works out every combination once
    speak     a spoken or written answer, then a checklist to mark it with

The lesson's own examples are recorded here with the same recorder (replay.py) that runs in the browser on the
learner's code. tests/test_interactive.py runs every answer, example and setting.
"""

from __future__ import annotations

import itertools
import re
from functools import lru_cache
from pathlib import Path
from typing import Any, Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator
from pydantic.alias_generators import to_camel

from . import judge_harness
from .build import ID, Task, Word

INTERACTIVE_DIR = Path(__file__).resolve().parents[3] / "content" / "prep" / "interactive"
RECORDER = (Path(__file__).parent / "replay.py").read_text(encoding="utf-8")
BLOCK = re.compile(r"^```(replay|scene|task)\n(\S+)\n```", re.M)


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True, alias_generator=to_camel)


class Row(_Strict):
    """A row of cells: a list or a string in the code. Everything is named after a variable in the code."""

    kind: Literal["row"]
    row: str
    window: tuple[str, str] | None = None  # the cells from the first index to the second
    half_open: bool = False  # the second index is one past the window
    indexes: bool = False  # number the cells, and show the empty ones of a table that is still being filled
    pointers: list[str] = Field(default_factory=list)  # more indexes to mark
    counts: str | None = None  # a dict to show as chips
    stack: str | None = None  # a list whose end is the top
    lists: list[str] = Field(default_factory=list)  # more lists or sets to show
    heaps: list[str] = Field(default_factory=list)  # heapq lists, drawn as the trees they stand for
    numbers: list[str] = Field(default_factory=list)

    @property
    def names(self) -> list[str]:
        return [self.row, *(self.window or ()), *self.pointers, *self.lists, *self.heaps, *self.numbers,
                *(n for n in (self.counts, self.stack) if n)]


class Calls(_Strict):
    """Objects side by side, with each method call between them."""

    kind: Literal["calls"]
    caller: str  # the name for whoever runs the script


class Nodes(_Strict):
    """A linked list or a tree: objects of the code and the arrows between them."""

    kind: Literal["nodes"]
    shape: Literal["list", "tree", "trie"]
    value: str = "val"  # the attribute written into a node
    links: list[str] = Field(min_length=1)  # the attributes that point to other nodes; for a tree, left and right; for a trie, the dict of children
    pointers: list[str] = Field(default_factory=list)  # variables that hold a node
    visit: str | None = None  # the parameter of a recursive function: shows open calls, and what each node gave back
    lists: list[str] = Field(default_factory=list)
    numbers: list[str] = Field(default_factory=list)

    @property
    def names(self) -> list[str]:
        return [*self.pointers, *self.lists, *self.numbers, *([self.visit] if self.visit else [])]


class Bars(_Strict):
    """Lists of [start, end] as bars over one line of time."""

    kind: Literal["bars"]
    bars: list[str] = Field(min_length=1)  # the lists, from top to bottom
    now: tuple[str, str] | None = None  # the bar being looked at, by its start and end
    at: str | None = None  # a moment to mark
    lists: list[str] = Field(default_factory=list)
    numbers: list[str] = Field(default_factory=list)

    @property
    def names(self) -> list[str]:
        return [*self.bars, *(self.now or ()), *self.lists, *self.numbers, *([self.at] if self.at else [])]


class Tries(_Strict):
    """Every choice that a backtracking function has tried, as a tree. It grows out of the values of one path variable."""

    kind: Literal["tries"]
    path: str  # the list or string that holds the choices made so far
    found: str | None = None  # the list of answers: a path in it is marked
    lists: list[str] = Field(default_factory=list)
    numbers: list[str] = Field(default_factory=list)

    @property
    def names(self) -> list[str]:
        return [self.path, *([self.found] if self.found else []), *self.lists, *self.numbers]


class Grid(_Strict):
    """A map of cells: a list of strings or a list of lists. "#" is a wall and "." is open."""

    kind: Literal["grid"]
    grid: str
    at: tuple[str, str] | None = None  # the row and the column of the cell being looked at
    seen: str | None = None  # a set of cells, or a dict from a cell to a number
    waiting: str | None = None  # the queue or stack of cells
    heads: tuple[str, str] | None = None  # what stands beside the rows and above the columns: a string, a list or a number
    corner: str | None = None  # a second grid of the same size, written small into the corners
    lists: list[str] = Field(default_factory=list)
    numbers: list[str] = Field(default_factory=list)

    @property
    def names(self) -> list[str]:
        return [self.grid, *(self.at or ()), *(n for n in (self.seen, self.waiting, self.corner, *(self.heads or ())) if n), *self.lists, *self.numbers]


class Graph(_Strict):
    """Named nodes and the edges between them, each at a fixed place."""

    kind: Literal["graph"]
    edges: str  # a list of [a, b] or [a, b, weight], or a dict from a node to its neighbours
    spots: dict[str, tuple[float, float]] = Field(min_length=2)  # where each node stands, in columns and rows
    directed: bool = False
    at: str | None = None  # the node being looked at
    seen: str | None = None  # a set or list of nodes that are done, or a dict with nodes as keys
    values: str | None = None  # a dict from a node to a number to write beside it
    chosen: str | None = None  # a list of edges to draw thick
    lists: list[str] = Field(default_factory=list)
    numbers: list[str] = Field(default_factory=list)

    @property
    def names(self) -> list[str]:
        return [self.edges, *(n for n in (self.at, self.seen, self.values, self.chosen) if n), *self.lists, *self.numbers]


class Forest(_Strict):
    """Union-find: a list or a dict in which everybody has a parent, as trees."""

    kind: Literal["forest"]
    parent: str
    pointers: list[str] = Field(default_factory=list)  # variables that hold a member
    lists: list[str] = Field(default_factory=list)
    numbers: list[str] = Field(default_factory=list)

    @property
    def names(self) -> list[str]:
        return [self.parent, *self.pointers, *self.lists, *self.numbers]


class Bits(_Strict):
    """Whole numbers as rows of switches, one under the other."""

    kind: Literal["bits"]
    bits: list[str] = Field(min_length=1)
    width: int = Field(ge=3, le=8)
    labels: list[str] = Field(default_factory=list)  # a name for each switch, from left to right
    lists: list[str] = Field(default_factory=list)
    numbers: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def _one_label_each(self) -> "Bits":
        if self.labels and len(self.labels) != self.width:
            raise ValueError("there must be one label for each switch")
        return self

    @property
    def names(self) -> list[str]:
        return [*self.bits, *self.lists, *self.numbers]


class Ring(_Strict):
    """Named places on a circle, as in consistent hashing. `points` holds [position, name] pairs."""

    kind: Literal["ring"]
    points: str
    size: int = Field(ge=10, le=1000)  # once round
    at: str | None = None  # a position from which you go clockwise
    pointers: list[str] = Field(default_factory=list)  # indexes into points
    chosen: str | None = None  # a list of names already taken
    lists: list[str] = Field(default_factory=list)
    numbers: list[str] = Field(default_factory=list)

    @property
    def names(self) -> list[str]:
        return [n for n in (self.points, self.at, *self.pointers, self.chosen, *self.lists, *self.numbers) if n]


class Shaft(_Strict):
    """A lift in its shaft: the floors on top of each other, the car, and where it still has to stop."""

    kind: Literal["shaft"]
    floors: int = Field(ge=3, le=12)  # from floor 0 up
    at: str  # the floor of the car
    up: str | None = None  # True while the car goes up
    stops: str  # a set or list of floors that wait for the car
    visited: str | None = None  # a list of the floors where it stopped, in order
    lists: list[str] = Field(default_factory=list)
    numbers: list[str] = Field(default_factory=list)

    @property
    def names(self) -> list[str]:
        return [n for n in (self.at, self.up, self.stops, self.visited, *self.lists, *self.numbers) if n]


Picture = Row | Nodes | Bars | Tries | Grid | Graph | Forest | Bits | Ring | Shaft | Calls


class Option(_Strict):
    text: str
    correct: bool = False
    why: str


class Question(_Strict):
    question: str
    options: list[Option] = Field(min_length=2, max_length=4)

    @model_validator(mode="after")
    def _one_right(self) -> "Question":
        if sum(o.correct for o in self.options) != 1:
            raise ValueError("a question needs exactly one correct option")
        return self


class Ask(Question):
    """A question that waits at one step of a replay."""

    line: str  # text in the line that has just run
    when: str = "True"  # over the variables after that line


class Example(_Strict):
    """A recorded run of the lesson's own code, on a different problem from the task beside it."""

    id: str = Field(pattern=ID)
    title: str
    code: str
    run: str  # a script for calls, one call for every other picture
    picture: Picture = Field(discriminator="kind")
    says: dict[str, str] = Field(default_factory=dict)  # text in a line -> what that line is for
    ask: Ask | None = None
    ask_at: int | None = None  # worked out from ask
    recording: dict[str, Any] = Field(default_factory=dict)  # worked out from code and run


class Case(_Strict):
    label: str
    run: str
    expect: Any = None  # what the call should return (every picture but calls)


class Rule(_Strict):
    """Finds the step where a run goes wrong: `var` changed while `valid` was false."""

    var: str
    valid: str
    say: str


class Watch(_Strict):
    """How to replay the learner's own code."""

    picture: Picture = Field(discriminator="kind")
    cases: list[Case] = Field(min_length=1)
    rule: Rule | None = None


class Control(_Strict):
    id: str = Field(pattern=r"^[a-z_]+$")
    label: str
    hint: str = ""
    options: list[tuple[Any, str]] = Field(min_length=2, max_length=7)  # value, label
    start: Any


class Goal(_Strict):
    result: str
    at_most: float
    text: str  # the same limit in words


class Settings(_Strict):
    controls: list[Control] = Field(min_length=1, max_length=4)
    predict: Question | None = None
    goals: list[Goal] = Field(default_factory=list)
    done: str  # said when every goal is met
    field: str  # the question to answer in words
    example: str
    results: dict[str, Any] = Field(default_factory=dict)  # every combination, worked out from the model


class Speak(_Strict):
    question: str
    minutes: int = Field(ge=1, le=30)
    points: list[str] = Field(min_length=3)
    example: str


class Step(_Strict):
    id: str = Field(pattern=ID)
    kind: Literal["code", "solo", "bucket", "settings", "speak"]
    title: str
    goal: str
    text: str = ""  # <step>.md
    tasks: list[Task] = Field(default_factory=list)
    words: list[Word] = Field(default_factory=list)
    checks: list[str] = Field(default_factory=list)
    builds_on: str | None = None  # opens with the learner's code from this step, and notes which classes they edit
    watch: Watch | None = None
    after: str = ""
    minutes: int | None = None  # solo: a fair time limit
    plan: str = ""  # solo: what to say before coding
    settings: Settings | None = None
    speak: Speak | None = None
    start: str = ""
    answer: str = ""
    tests: str = ""
    kit: str = ""

    @model_validator(mode="after")
    def _has_its_parts(self) -> "Step":
        need = {"code": self.tasks and self.after, "solo": self.minutes and self.plan, "settings": self.settings,
                "speak": self.speak, "bucket": True}[self.kind]
        if not need:
            raise ValueError(f"step {self.id}: a {self.kind} step is missing a part")
        return self

    @property
    def coded(self) -> bool:
        return self.kind in ("code", "solo")


class Lesson(_Strict):
    guide: str
    minutes: int = Field(ge=10, le=120)
    skip: str  # the invitation for someone who knows the topic
    steps: list[Step] = Field(min_length=2)
    examples: list[Example] = Field(default_factory=list)

    def json(self) -> dict:
        return {**self.model_dump(by_alias=True, mode="json"), "recorder": RECORDER}


def recorder_call(picture: Picture, run: str, rule: Rule | None = None) -> tuple[str, list]:
    """The function of replay.py that fits a picture, and what to give it."""
    if picture.kind == "calls":
        return "record_calls", [run]
    return "record_lines", [run, rule.model_dump() if rule else None, picture.model_dump() if picture.kind == "nodes" else None]


def _record(ex: Example) -> None:
    fn, args = recorder_call(ex.picture, ex.run)
    out = judge_harness.call([RECORDER], ex.code, fn, args)
    if out["error"] or out["value"]["error"]:
        raise ValueError(f"example {ex.id} does not run: {out['error'] or out['value']['error']}")
    ex.recording = out["value"]
    lines = ex.code.splitlines()
    for piece in [*ex.says, *([ex.ask.line] if ex.ask else [])]:
        if sum(piece in ln for ln in lines) != 1:
            raise ValueError(f"example {ex.id}: {piece!r} must be in exactly one line of the code")
    if ex.ask:
        ex.ask_at = next((i for i, s in enumerate(ex.recording["steps"])
                          if ex.ask.line in lines[s["line"] - 1] and eval(ex.ask.when, {}, dict(s["vars"]))), None)  # noqa: S307
        if ex.ask_at is None:
            raise ValueError(f"example {ex.id}: the question's moment never comes")


def setting_key(values: list[Any]) -> str:
    return "|".join(str(v) for v in values)


def _work_out(step: Step, model: str) -> None:
    s = step.settings
    scope: dict[str, Any] = {}
    exec(compile(model, f"{step.id}.model.py", "exec"), scope)  # noqa: S102 - our own content
    for combo in itertools.product(*([o[0] for o in c.options] for c in s.controls)):
        s.results[setting_key(list(combo))] = scope["run"](**dict(zip([c.id for c in s.controls], combo)))
    for c in s.controls:
        if c.start not in [o[0] for o in c.options]:
            raise ValueError(f"step {step.id}: {c.id} starts at {c.start}, which is not an option")
    known = {r["id"] for r in next(iter(s.results.values()))["results"]}
    if {g.result for g in s.goals} - known:
        raise ValueError(f"step {step.id}: a goal names a result the model doesn't give")


def load_lesson(folder: Path) -> Lesson:
    def text(name: str) -> str:
        return (folder / name).read_text(encoding="utf-8")

    lesson = Lesson.model_validate(yaml.safe_load(text("lesson.yaml")))
    if lesson.guide != folder.name:
        raise ValueError(f"guide {lesson.guide} must match the folder name")
    ids = [s.id for s in lesson.steps]
    if len(set(ids)) != len(ids):
        raise ValueError("step ids must be unique")
    placed: list[str] = []
    for i, s in enumerate(lesson.steps):
        s.text = text(f"{s.id}.md")
        blocks = BLOCK.findall(s.text)
        placed += [name for kind, name in blocks if kind == "replay"]
        tasks = [name for kind, name in blocks if kind == "task"]
        if tasks != [t.id for t in s.tasks]:
            raise ValueError(f"step {s.id}: the text places tasks {tasks}, lesson.yaml has {[t.id for t in s.tasks]}")
        if s.coded:
            s.start, s.answer, s.tests = (text(f"{s.id}.{part}.py") for part in ("start", "answer", "tests"))
            if (folder / f"{s.id}.kit.py").exists():
                s.kit = text(f"{s.id}.kit.py")
        if s.kind == "code":
            names = sorted(re.findall(r"^def (test_\w+)", s.tests, re.M))
            if sorted(t for task in s.tasks for t in task.tests) != names:
                raise ValueError(f"step {s.id}: every test belongs to exactly one task")
        if s.builds_on and s.builds_on not in ids[:i]:
            raise ValueError(f"step {s.id}: builds on {s.builds_on}, which doesn't come before it")
        if s.settings:
            _work_out(s, text(f"{s.id}.model.py"))
    if sorted(placed) != sorted(e.id for e in lesson.examples):
        raise ValueError(f"each example is placed exactly once; placed {placed}")
    for ex in lesson.examples:
        _record(ex)
    return lesson


def load_interactive(root: Path = INTERACTIVE_DIR) -> dict[str, Lesson]:
    out: dict[str, Lesson] = {}
    for folder in sorted(p for p in root.iterdir() if p.is_dir()) if root.exists() else []:
        try:
            out[folder.name] = load_lesson(folder)
        except Exception as e:  # name the folder: pydantic's message doesn't
            raise ValueError(f"interactive/{folder.name}: {e}") from e
    return out


@lru_cache(maxsize=1)
def get_interactive() -> dict[str, Lesson]:
    return load_interactive()


def scene_ids(lesson: Lesson) -> list[str]:
    return [name for s in lesson.steps for kind, name in BLOCK.findall(s.text) if kind == "scene"]
