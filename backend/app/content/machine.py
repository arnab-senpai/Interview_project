"""Machine coding: a 90-minute build from an empty file (content/prep/machine/<id>/).

    build.yaml      title, minutes, the class the tests call, design checks, review questions (BuildMeta)
    brief.md        what to build and the calls the tests make
    helpers.py      small helpers the tests use, loaded before the learner's code
    must.py         must-have tests, shown to the learner
    hidden.py       hidden scenarios, opened by passing the must-haves
    surprise.md     a late change request, and surprise.py with its tests
    sample.py       a sample answer, with notes.md on why it looks like that

Test files are cut into features by ``# == Title ==`` lines. tests/test_machine.py proves that the sample passes
everything and that half-finished and wrong builds fail for a clear reason.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict, Field

from . import judge_harness

FEATURE = re.compile(r"^# == (.+) ==$")
TEST = re.compile(r"^def (test_\w+)\(\):$")
FILES = ("brief.md", "helpers.py", "must.py", "hidden.py", "surprise.md", "surprise.py", "sample.py", "notes.md")


class ReviewQuestion(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str
    ask: str
    look: str  # shown once the learner has answered


class BuildMeta(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)
    id: str
    title: str
    summary: str
    minutes: int = Field(gt=0)
    entry: str  # the class the tests call
    checks: list[str] = []
    hang_notes: dict[str, str] = Field(default={}, alias="hangNotes")  # test -> why a run may never end there
    review: list[ReviewQuestion] = Field(min_length=2)


@dataclass
class MachineBuild:
    meta: BuildMeta
    files: dict[str, str]

    def features(self, stage: str) -> list[dict]:
        """The features of must, hidden or surprise, in order, with the names of their tests."""
        out: list[dict] = []
        for line in self.files[f"{stage}.py"].splitlines():
            if m := FEATURE.match(line):
                out.append({"title": m.group(1), "tests": []})
            elif (m := TEST.match(line)) and out:
                out[-1]["tests"].append(m.group(1))
        return out

    def count(self, stage: str) -> int:
        return sum(len(f["tests"]) for f in self.features(stage))


def load_builds(folder: Path) -> dict[str, MachineBuild]:
    out: dict[str, MachineBuild] = {}
    for d in sorted(p for p in folder.iterdir() if (p / "build.yaml").exists()) if folder.exists() else []:
        meta = BuildMeta.model_validate(yaml.safe_load((d / "build.yaml").read_text(encoding="utf-8")))
        if meta.id != d.name:
            raise ValueError(f"machine/{d.name}: id {meta.id} must match the folder name")
        out[meta.id] = MachineBuild(meta, {f: (d / f).read_text(encoding="utf-8") for f in FILES})
    return out


def check_build(b: MachineBuild) -> list[str]:
    where = f"machine/{b.meta.id}"
    errors = [f"{where}: unknown or malformed check {c!r}" for c in b.meta.checks if judge_harness.parse_check(c) is None]
    names: list[str] = []
    for stage in ("must", "hidden", "surprise"):
        listed = [t for f in b.features(stage) for t in f["tests"]]
        written = re.findall(r"^def (test_\w+)", b.files[f"{stage}.py"], re.M)
        if not listed or listed != written:
            errors.append(f"{where}/{stage}.py: every test needs a '# == Feature ==' line above it")
        names += listed
    errors += [f"{where}: hangNotes names no test {t}" for t in b.meta.hang_notes if t not in names]
    if len(set(names)) != len(names):
        errors.append(f"{where}: two tests share a name")
    if len({q.id for q in b.meta.review}) != len(b.meta.review):
        errors.append(f"{where}: two review questions share an id")
    return errors
