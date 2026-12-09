"""Concept scenes: small step-through animations of objects messaging each other, placed in LLD guides.

A scene lives in content/prep/scenes/<id>.yaml. A guide places it with a fenced block whose language is
`scene` and whose only line is the scene id. Each step says one sentence, lights some lines of the scene's
own code, and changes the picture: actors appear, references are drawn or removed, a message travels
between two actors, a field changes. The frontend folds steps 0..n to draw step n, so Back is exact.
"""

from __future__ import annotations

import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

SCENE_FENCE = re.compile(r"^```scene[ \t]*\n(.*?)\n```", re.M | re.S)


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)


class SceneActor(_Strict):
    id: str
    name: str
    note: str = ""  # the small second line on the card; a step's `set` replaces it
    kind: Literal["object", "abstract", "caller"] = "object"
    at: tuple[int, int]  # [column, row] on the wide grid
    narrow_at: tuple[int, int] | None = Field(default=None, alias="narrowAt")  # default: at, transposed


class SceneLink(_Strict):
    from_: str = Field(alias="from")
    to: str
    style: Literal["ref", "inherits"] = "ref"  # ref: "holds a" arrow; inherits: dotted line to the parent type


class SceneSend(_Strict):
    from_: str = Field(alias="from")
    to: str
    label: str  # the method call riding on the token
    reply: str | None = None  # a value that travels back
    fail: bool = False  # the call raises at the receiver


class ScenePredict(_Strict):
    question: str
    options: list[str] = Field(min_length=2, max_length=4)
    answer: int  # index into options
    why: str


class SceneStep(_Strict):
    say: str
    note: str | None = None  # a margin note in the hand font, for the takeaway
    code: list[int] = Field(default_factory=list)  # 1-based lines of the scene's code to light
    show: list[str] = Field(default_factory=list)
    hide: list[str] = Field(default_factory=list)
    link: list[SceneLink] = Field(default_factory=list)
    unlink: list[SceneLink] = Field(default_factory=list)
    set: dict[str, str] = Field(default_factory=dict)
    focus: list[str] = Field(default_factory=list)
    fail: list[str] = Field(default_factory=list)
    send: list[SceneSend] = Field(default_factory=list)
    predict: ScenePredict | None = None


class Scene(_Strict):
    id: str
    guide: str
    title: str
    grid: tuple[int, int]  # columns, rows of the wide layout
    narrow_grid: tuple[int, int] | None = Field(default=None, alias="narrowGrid")  # default: grid, transposed
    language: Literal["python", "java"] = "python"
    code: str
    cast: list[SceneActor] = Field(min_length=1)
    steps: list[SceneStep] = Field(min_length=2)

    @model_validator(mode="after")
    def _consistent(self) -> "Scene":
        where = f"scene {self.id}"
        ids = [a.id for a in self.cast]
        if len(set(ids)) != len(ids):
            raise ValueError(f"{where}: cast ids must be unique")
        cols, rows = self.grid
        narrow = self.narrow_grid or (rows, cols)
        cell = {
            "wide": {a.id: a.at for a in self.cast},
            "narrow": {a.id: a.narrow_at or (a.at[1], a.at[0]) for a in self.cast},
        }
        for layout, (w, h) in (("wide", (cols, rows)), ("narrow", narrow)):
            for aid, (c, r) in cell[layout].items():
                if not (0 <= c < w and 0 <= r < h):
                    raise ValueError(f"{where}: {aid} is outside the {layout} grid")
        n_lines = len(self.code.rstrip("\n").split("\n"))
        shown: set[str] = set()
        links: set[tuple[str, str]] = set()
        for i, s in enumerate(self.steps, 1):
            at = f"{where} step {i}"
            for aid in [*s.show, *s.hide, *s.set, *s.focus, *s.fail]:
                if aid not in ids:
                    raise ValueError(f"{at}: unknown actor {aid}")
            shown |= set(s.show)
            shown -= set(s.hide)
            links = {ln for ln in links if ln[0] in shown and ln[1] in shown}  # hiding an actor drops its links
            for layout in ("wide", "narrow"):
                cells = [cell[layout][aid] for aid in shown]
                if len(set(cells)) != len(cells):
                    raise ValueError(f"{at}: two shown actors share a cell in the {layout} layout")
            for ln in s.unlink:
                if (ln.from_, ln.to) not in links:
                    raise ValueError(f"{at}: unlink {ln.from_}->{ln.to} but there is no such link")
                links.discard((ln.from_, ln.to))
            for ln in s.link:
                if ln.from_ not in shown or ln.to not in shown:
                    raise ValueError(f"{at}: link {ln.from_}->{ln.to} needs both actors shown")
                links.add((ln.from_, ln.to))
            for m in s.send:
                if (m.from_, m.to) not in links:
                    raise ValueError(f"{at}: send {m.from_}->{m.to} needs a link between them first")
            for aid in [*s.set, *s.focus, *s.fail]:
                if aid not in shown:
                    raise ValueError(f"{at}: {aid} is not shown at this step")
            for line in s.code:
                if not 1 <= line <= n_lines:
                    raise ValueError(f"{at}: code line {line} is outside the code ({n_lines} lines)")
            if s.predict and not 0 <= s.predict.answer < len(s.predict.options):
                raise ValueError(f"{at}: predict answer is not one of the options")
        return self

    def json(self) -> dict:
        return self.model_dump(by_alias=True, mode="json")


def scene_ids_in(body: str) -> list[str]:
    """The scene ids a guide body places, in order."""
    return [m.strip() for m in SCENE_FENCE.findall(body)]
