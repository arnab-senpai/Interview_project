"""The 12-week prep plan and the DSA catalog: content/prep/plan.yaml and content/prep/dsa.yaml.

Loaded and checked here, with no web imports, so the content lint can run it too.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator

PREP_DIR = Path(__file__).resolve().parents[3] / "content" / "prep"

Difficulty = Literal["easy", "medium", "hard"]
Tier = Literal["core", "stretch"]
Track = Literal["lld", "hld", "practice"]
TaskKind = Literal["study", "problem", "design", "mock", "check", "drill"]
Language = Literal["python", "java"]
LEETCODE = "https://leetcode.com/problems/{id}/"


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)


class Problem(_Strict):
    id: str = Field(pattern=r"^[a-z0-9]+(-[a-z0-9]+)*$")
    title: str
    difficulty: Difficulty
    tier: Tier


class Pattern(_Strict):
    id: str
    title: str
    week: int = Field(ge=1, le=12)
    signal: str
    problems: list[Problem] = Field(min_length=1)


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
    topic_id: str | None = Field(default=None, alias="topicId")
    language: Language | None = None
    java_reason: str | None = Field(default=None, alias="javaReason")

    @model_validator(mode="after")
    def _java_needs_reason(self) -> "Task":
        if self.language == "java" and not self.java_reason:
            raise ValueError(f"task {self.id} uses Java without saying why (javaReason)")
        return self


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


class PrepPlan(_Strict):
    schema_version: int = Field(alias="schemaVersion")
    id: str
    title: str
    defaults: PlanDefaults
    mistake_tags: list[MistakeTag] = Field(alias="mistakeTags")
    weeks: list[Week]

    @model_validator(mode="after")
    def _weeks_in_order(self) -> "PrepPlan":
        if [w.week for w in self.weeks] != list(range(1, len(self.weeks) + 1)):
            raise ValueError("weeks must run 1, 2, 3, ... with none missing")
        ids = [t.id for w in self.weeks for t in w.tasks]
        if len(ids) != len(set(ids)):
            raise ValueError("task ids must be unique")
        return self


class PrepContent:
    def __init__(self, plan: PrepPlan, dsa: DsaCatalog) -> None:
        self.plan = plan
        self.dsa = dsa
        self.problems = {pr.id: (p, pr) for p in dsa.patterns for pr in p.problems}
        self.tasks = {t.id: (w.week, t) for w in plan.weeks for t in w.tasks}
        self.weeks = {w.week: w for w in plan.weeks}

    def problem_json(self, problem_id: str) -> dict:
        pattern, pr = self.problems[problem_id]
        return {"id": pr.id, "title": pr.title, "difficulty": pr.difficulty, "tier": pr.tier,
                "patternId": pattern.id, "patternTitle": pattern.title, "url": LEETCODE.format(id=pr.id)}

    def task_json(self, task_id: str) -> dict:
        week, t = self.tasks[task_id]
        return {"id": t.id, "week": week, "track": t.track, "kind": t.kind, "title": t.title, "minutes": t.minutes,
                "topicId": t.topic_id, "language": t.language or self.plan.defaults.language, "javaReason": t.java_reason}


def load_prep(prep_dir: Path = PREP_DIR) -> PrepContent:
    plan = PrepPlan.model_validate(yaml.safe_load((prep_dir / "plan.yaml").read_text(encoding="utf-8")))
    dsa = DsaCatalog.model_validate(yaml.safe_load((prep_dir / "dsa.yaml").read_text(encoding="utf-8")))
    return PrepContent(plan, dsa)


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
    if topic_ids is not None:
        for w in content.plan.weeks:
            for t in w.tasks:
                if t.topic_id and t.topic_id not in topic_ids:
                    errors.append(f"task {t.id}: topicId {t.topic_id} is not a chapter or design in this app")
    return errors


@lru_cache(maxsize=1)
def get_prep() -> PrepContent:
    return load_prep()
