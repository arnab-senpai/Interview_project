"""Judged exercises inside lesson guides.

An exercise is a ``:::exercise Title`` block. Its body starts with the task; ``--- name`` lines (outside
code fences) open further parts:

    --- starter python     the code the editor opens with (one fenced block)
    --- examples           visible tests, run by Run and Submit (test_* functions)
    --- tests              hidden tests, run by Submit
    --- checks             design checks, one per line (see judge_harness.CHECKS)
    --- change             a new requirement, unlocked after a pass (Markdown)
    --- change tests       hidden tests for the new requirement
    --- change answer      code a reference answer adds for the new requirement
    --- hint               (any number) revealed one at a time
    --- answer             the reference answer

An exercise is judged when it has ``tests``. Its prelude is the lesson's own Python before it: every
python block outside exercises, plus earlier exercises' answers, in order. That is what the learner's
code can use (Checkout, HourlyRate, ...), and what the backend test runs the reference answer against.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from . import judge_harness

LESSON_OPEN = re.compile(r"^:::(think|qa|exercise)\b\s*(.*)$")
PART = re.compile(r"^--- (starter(?: [a-z]+)?|examples|tests|checks|change(?: tests| answer)?|hint|answer)$")
FENCE = re.compile(r"```([a-z]*)\n(.*?)```", re.S)
LANGUAGES = {"python"}


def slug(title: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-") or "exercise"


def _code(text: str, lang: str = "python") -> str:
    """The code of a part: its fenced blocks of that language, joined."""
    return "\n".join(code.rstrip() + "\n" for fl, code in FENCE.findall(text) if fl == lang)


@dataclass
class Exercise:
    key: str
    title: str
    line: int  # where the block opens in the guide body, from 0
    parts: dict[str, list[str]] = field(default_factory=dict)
    language: str = "python"
    prelude: list[str] = field(default_factory=list)  # the lesson's earlier code, one chunk per block

    def part(self, name: str) -> str:
        return "\n".join(self.parts.get(name, []))

    @property
    def judged(self) -> bool:
        return bool(self.part("tests").strip())

    @property
    def starter(self) -> str:
        return _code(self.part("starter"), self.language)

    @property
    def examples(self) -> str:
        return _code(self.part("examples"), self.language)

    @property
    def tests(self) -> str:
        return _code(self.part("tests"), self.language)

    @property
    def checks(self) -> list[str]:
        return [ln.strip() for ln in self.part("checks").splitlines() if ln.strip() and not ln.strip().startswith("#")]

    @property
    def change(self) -> str:
        return self.part("change").strip()

    @property
    def change_tests(self) -> str:
        return _code(self.part("change tests"), self.language)

    @property
    def answer_code(self) -> str:
        return _code(self.part("answer"), self.language)

    @property
    def reference(self) -> str:
        """The full reference solution: the starter, then the answer (which fills in or replaces its stubs)."""
        return self.starter + "\n" + self.answer_code

    @property
    def change_answer(self) -> str:
        return _code(self.part("change answer"), self.language)

    def json(self) -> dict:
        """What the browser needs to judge it. Hidden tests travel too: this is self-study, not an exam."""
        return {"key": self.key, "title": self.title, "language": self.language, "prelude": self.prelude,
                "starter": self.starter, "examples": self.examples, "tests": self.tests, "checks": self.checks,
                "change": self.change, "changeTests": self.change_tests}


def parse_exercises(body: str) -> list[Exercise]:
    lines = body.split("\n")
    out: list[Exercise] = []
    prelude: list[str] = []
    in_fence, fence_lang, fence_buf = False, "", []
    i = 0
    while i < len(lines):
        line = lines[i]
        m = LESSON_OPEN.match(line.strip()) if not in_fence else None
        if m and m.group(1) == "exercise":
            ex = Exercise(key=slug(m.group(2).strip()), title=m.group(2).strip(), line=i, prelude=list(prelude))
            part = "task"
            inner_fence = False
            j = i + 1
            while j < len(lines):
                t = lines[j].strip()
                if t.startswith("```"):
                    inner_fence = not inner_fence
                if not inner_fence and t == ":::":
                    break
                pm = PART.match(t) if not inner_fence else None
                if pm:
                    part = pm.group(1)
                    if part.startswith("starter"):
                        ex.language = part.split(" ", 1)[1] if " " in part else "python"
                        part = "starter"
                    ex.parts.setdefault(part, [])
                    j += 1
                    continue
                ex.parts.setdefault(part, []).append(lines[j])
                j += 1
            out.append(ex)
            # Later exercises may use what this one's answer defines, as the guide's own test runs it.
            for chunk in (_code(ex.part("task")), ex.starter, ex.answer_code, ex.change_answer):
                if chunk.strip():
                    prelude.append(chunk)
            i = j + 1
            continue
        t = line.strip()
        if t.startswith("```"):
            if not in_fence:
                in_fence, fence_lang, fence_buf = True, t[3:].strip(), []
            else:
                if fence_lang == "python":
                    prelude.append("\n".join(fence_buf) + "\n")
                in_fence = False
        elif in_fence:
            fence_buf.append(line)
        i += 1
    return out


def check_exercises(gid: str, body: str) -> list[str]:
    """Static problems with a guide's exercises (the run-time proof lives in tests/test_exercises.py)."""
    errors: list[str] = []
    seen: set[str] = set()
    for ex in parse_exercises(body):
        if ex.key in seen:
            errors.append(f"guide {gid}: two exercises share the title {ex.title!r}")
        seen.add(ex.key)
        has_judge_parts = any(p in ex.parts for p in ("starter", "examples", "tests", "checks", "change", "change tests"))
        if not has_judge_parts:
            continue
        where = f"guide {gid}, exercise {ex.title!r}"
        if ex.language not in LANGUAGES:
            errors.append(f"{where}: language {ex.language} cannot be judged yet")
        if not ex.judged:
            errors.append(f"{where}: a judged exercise needs '--- tests'")
        if not ex.starter.strip():
            errors.append(f"{where}: a judged exercise needs '--- starter python' with the code the editor opens with")
        for line in ex.checks:
            if judge_harness.parse_check(line) is None:
                errors.append(f"{where}: unknown or malformed check {line!r}")
        if bool(ex.change) != bool(ex.change_tests.strip()):
            errors.append(f"{where}: '--- change' and '--- change tests' go together")
        if ex.change_tests.strip() and not ex.change_answer.strip():
            errors.append(f"{where}: a change request needs '--- change answer'")
        for name in ("examples", "tests", "change tests"):
            src = _code(ex.part(name), ex.language)
            if src.strip() and not re.search(r"^def test_\w+\(\)", src, re.M):
                errors.append(f"{where}: '--- {name}' must hold test_* functions")
    return errors
