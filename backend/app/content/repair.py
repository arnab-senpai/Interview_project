"""Broken projects the learner downloads and repairs in their own editor (content/prep/repair/<id>/).

    project.yaml    title, minutes, the tests that fail at the start, and one entry per planted bug (RepairMeta)
    start/          what the learner downloads: README.md with the tickets, the code, and its tests
    fix/            the files of the reference fix, laid over start/
    hidden/         test_hidden.py, which the learner gets when their clock stops

Standard library only, run with ``python -m unittest``. tests/test_repair.py proves that each project starts with
exactly the planned failures, and that the reference fix passes the visible and the hidden tests.
"""

from __future__ import annotations

import difflib
import io
import re
import zipfile
from dataclasses import dataclass
from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict, Field

TEST = re.compile(r"^    def (test_\w+)\(self\):$", re.M)


class Bug(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str
    title: str
    file: str
    tests: list[str] = Field(min_length=1)  # visible and hidden tests that fail because of it
    cause: str
    find: str  # how somebody could have found it
    fix: str
    trap: str  # a fix that looks right and is not
    ask: str  # a narrow question for an assistant


class RepairMeta(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str
    title: str
    summary: str
    minutes: int = Field(gt=0)
    failing: list[str] = Field(min_length=1)
    bugs: list[Bug] = Field(min_length=2)


@dataclass
class RepairProject:
    meta: RepairMeta
    start: dict[str, str]
    fix: dict[str, str]
    hidden: str

    def zip(self) -> bytes:
        """The project as a zip with one folder in it."""
        out = io.BytesIO()
        with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
            for name, text in self.start.items():
                z.writestr(f"{self.meta.id}/{name}", text)
        return out.getvalue()

    def tickets(self) -> str:
        """The open tickets, from the project's own README."""
        return self.start["README.md"].split("## Open tickets\n", 1)[1].strip()

    def diff(self) -> list[dict[str, str]]:
        """What the reference fix changes, file by file."""
        return [{"file": name, "diff": "\n".join(list(difflib.unified_diff(
            self.start[name].splitlines(), text.splitlines(), lineterm="", n=2))[2:])} for name, text in self.fix.items()]


def _tree(folder: Path) -> dict[str, str]:
    return {f.relative_to(folder).as_posix(): f.read_text(encoding="utf-8")
            for f in sorted(folder.rglob("*")) if f.is_file() and "__pycache__" not in f.parts}


def load_projects(folder: Path) -> dict[str, RepairProject]:
    out: dict[str, RepairProject] = {}
    for d in sorted(p for p in folder.iterdir() if (p / "project.yaml").exists()) if folder.exists() else []:
        meta = RepairMeta.model_validate(yaml.safe_load((d / "project.yaml").read_text(encoding="utf-8")))
        if meta.id != d.name:
            raise ValueError(f"repair/{d.name}: id {meta.id} must match the folder name")
        out[meta.id] = RepairProject(meta, _tree(d / "start"), _tree(d / "fix"),
                                     (d / "hidden" / "test_hidden.py").read_text(encoding="utf-8"))
    return out


def check_project(p: RepairProject) -> list[str]:
    where = f"repair/{p.meta.id}"
    errors: list[str] = []
    visible = [t for name, text in p.start.items() if name.startswith("tests/") for t in TEST.findall(text)]
    known = visible + TEST.findall(p.hidden)
    if len(set(known)) != len(known):
        errors.append(f"{where}: two tests share a name")
    errors += [f"{where}: failing names no visible test {t}" for t in p.meta.failing if t not in visible]
    errors += [f"{where}: bug {b.id} names no test {t}" for b in p.meta.bugs for t in b.tests if t not in known]
    errors += [f"{where}: bug {b.id} names no file {b.file}" for b in p.meta.bugs if b.file not in p.fix]
    explained = {t for b in p.meta.bugs for t in b.tests}
    errors += [f"{where}: no bug explains the failing test {t}" for t in p.meta.failing if t not in explained]
    errors += [f"{where}: the fix changes {name}, which is not in start/" for name in p.fix if name not in p.start]
    if "\n## Open tickets\n" not in p.start.get("README.md", ""):
        errors.append(f"{where}: start/README.md needs an 'Open tickets' heading")
    if len({b.id for b in p.meta.bugs}) != len(p.meta.bugs):
        errors.append(f"{where}: two bugs share an id")
    return errors
