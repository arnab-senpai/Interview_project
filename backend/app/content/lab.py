"""Failure lab drills: content/lab/<id>.yaml.

A drill is an incident from a real public postmortem, rebuilt as a small system that the browser
simulates (frontend/src/lab/sim.ts). The file holds the system (stations, caches, lease-holding
members, request flows), the fault, the actions a learner can take, and the story around it: the
page, logs, recent changes, a diagnosis question, follow-ups, the real timeline and the source.

Loaded and checked here with no web imports, so the content lint can run it. Running the drills'
`checks` (action plans that must or must not resolve the incident) needs the simulation itself:
`node frontend/scripts/check-lab.mjs` does that.

    python -m backend.app.content.lab          # validate, print a summary
    python -m backend.app.content.lab --json   # validate, print every drill as JSON (for the sim check)
"""

from __future__ import annotations

import json
import sys
from functools import lru_cache
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator

LAB_DIR = Path(__file__).resolve().parents[3] / "content" / "lab"
ID = r"^[a-z0-9]+(-[a-z0-9]+)*$"


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)


Cell = tuple[int, int]


class Station(_Strict):
    id: str = Field(pattern=ID)
    label: str
    kind: Literal["client", "edge", "service", "cache", "db", "control", "storage"]
    servers: int = Field(ge=1, le=1000)
    service_ms: float = Field(alias="serviceMs", gt=0)
    queue_limit: int = Field(alias="queueLimit", ge=0)
    drop_expired: bool = Field(default=False, alias="dropExpired")
    cpu_multiplier: float = Field(default=1, alias="cpuMultiplier", gt=0)
    extra_ms: float = Field(default=0, alias="extraMs", ge=0)
    at: Cell


class Cache(_Strict):
    id: str = Field(pattern=ID)
    label: str
    keys: int = Field(ge=1, le=200_000)
    bad_source: bool = Field(default=False, alias="badSource")
    delete_on_error: bool = Field(default=False, alias="deleteOnError")
    at: Cell


class Members(_Strict):
    id: str = Field(pattern=ID)
    label: str
    count: int = Field(ge=1, le=5000)
    renew_every_sec: float = Field(alias="renewEverySec", gt=0)
    station: str
    timeout_ms: float = Field(alias="timeoutMs", gt=0)
    retry_ms: float = Field(alias="retryMs", gt=0)
    size_factor: float = Field(default=1, alias="sizeFactor", gt=0)
    at: Cell


class Flow(_Strict):
    id: str = Field(pattern=ID)
    label: str
    rate: float = Field(gt=0, le=5000)  # the browser simulates every request: keep it light
    timeout_ms: float = Field(alias="timeoutMs", gt=0)
    retries: int = Field(ge=0, le=10)
    backoff_ms: float = Field(alias="backoffMs", ge=0)
    path: list[dict] = Field(min_length=1)
    admit: float = Field(default=1, ge=0, le=1)
    at: Cell


class Link(_Strict):
    from_: str = Field(alias="from")
    to: str
    label: str | None = None


class System(_Strict):
    stations: list[Station] = Field(default_factory=list)
    caches: list[Cache] = Field(default_factory=list)
    members: list[Members] = Field(default_factory=list)
    flows: list[Flow] = Field(min_length=1)
    links: list[Link] = Field(default_factory=list)


class Effect(_Strict):
    set: str
    to: float | bool
    over_sec: float | None = Field(default=None, alias="overSec", gt=0)


class Condition(_Strict):
    metric: str
    below: float | None = None
    at_least: float | None = Field(default=None, alias="atLeast")
    equals: float | bool | None = None


class Action(_Strict):
    id: str = Field(pattern=ID)
    label: str
    detail: str
    takes_sec: float = Field(alias="takesSec", ge=0)
    effects: list[Effect] = Field(min_length=1)
    requires: list[Condition] = Field(default_factory=list)
    fail_text: str | None = Field(default=None, alias="failText")
    log: str | None = None
    repeatable: bool = False
    group: str | None = None


class Chart(_Strict):
    metric: str
    label: str
    unit: Literal["%", "ms", "rps", "n"]
    target: float | None = None


class Choice(_Strict):
    text: str
    correct: bool = False
    why: str


class PreventChoice(_Strict):
    text: str
    good: bool
    why: str


class Source(_Strict):
    title: str
    publisher: str
    date: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    url: str = Field(pattern=r"^https://")


class TimedLog(_Strict):
    at: float
    text: str
    level: Literal["info", "warn", "error"] = "info"


class Change(_Strict):
    at: float
    who: str
    text: str


class Fault(_Strict):
    at: float = Field(ge=0)
    effects: list[Effect] = Field(min_length=1)


class PlanStep(_Strict):
    at: float = Field(ge=0)
    action: str


class Check(_Strict):
    name: str
    plan: list[PlanStep]
    resolves: bool


class Page(_Strict):
    title: str
    body: str


class Slo(_Strict):
    flow: str
    success_at_least: float = Field(alias="successAtLeast", gt=0, le=1)
    p99_below: float = Field(alias="p99Below", gt=0)


class Resolve(_Strict):
    hold_sec: int = Field(alias="holdSec", ge=10, le=600)
    require: list[Condition] = Field(default_factory=list)
    require_text: str = Field(alias="requireText")


class Diagnose(_Strict):
    question: str
    options: list[Choice] = Field(min_length=3, max_length=5)


class Prevent(_Strict):
    question: str
    options: list[PreventChoice] = Field(min_length=3, max_length=6)


class TimelineItem(_Strict):
    when: str
    text: str


class Debrief(_Strict):
    what_happened: str = Field(alias="whatHappened")
    timeline: list[TimelineItem] = Field(min_length=2)
    lessons: list[str] = Field(min_length=2)


PARAMS = {
    "station": {"servers", "serviceMs", "queueLimit", "dropExpired", "cpuMultiplier", "extraMs"},
    "flow": {"rate", "timeoutMs", "retries", "backoffMs", "admit"},
    "cache": {"badSource", "deleteOnError", "flush"},
    "members": {"timeoutMs", "retryMs", "sizeFactor", "allow", "restart", "renewEverySec"},
}
# What the sim records each second, per kind of part (see Sim.second in sim.ts).
METRICS = {
    "station": {"util", "queue", "rejected", "served", "servers"},
    "flow": {"rps", "attempts", "success", "p50", "p99", "shed", "admit"},
    "cache": {"hit", "valid"},
    "members": {"in"},
}


class Drill(_Strict):
    id: str = Field(pattern=ID)
    title: str
    summary: str
    difficulty: Literal["warm-up", "core", "hard"]
    minutes: int = Field(ge=5, le=60)
    concepts: list[str] = Field(min_length=1)
    seed: int
    clock_start: str = Field(alias="clockStart", pattern=r"^\d{2}:\d{2}$")
    max_sec: int = Field(alias="maxSec", ge=300, le=3600)
    scale_note: str | None = Field(default=None, alias="scaleNote")
    page: Page
    system: System
    slo: Slo
    resolve: Resolve
    faults: list[Fault] = Field(min_length=1)
    logs: list[TimedLog] = Field(default_factory=list)
    changes: list[Change] = Field(default_factory=list)
    charts: list[Chart] = Field(min_length=2, max_length=8)
    actions: list[Action] = Field(min_length=3)
    hints: list[str] = Field(min_length=1)
    diagnose: Diagnose
    prevent: Prevent
    debrief: Debrief
    source: Source
    checks: list[Check] = Field(min_length=2)

    @model_validator(mode="after")
    def _consistent(self) -> "Drill":
        where = f"drill {self.id}"
        sys_ = self.system
        parts: dict[str, set[str]] = {
            "station": {s.id for s in sys_.stations},
            "flow": {f.id for f in sys_.flows},
            "cache": {c.id for c in sys_.caches},
            "members": {m.id for m in sys_.members},
        }
        every = [i for ids in parts.values() for i in ids]
        if len(set(every)) != len(every):
            raise ValueError(f"{where}: part ids must be unique across stations, flows, caches and members")
        cells = [p.at for p in [*sys_.stations, *sys_.caches, *sys_.members, *sys_.flows]]
        if len(set(cells)) != len(cells):
            raise ValueError(f"{where}: two parts share a cell on the diagram")
        for m in sys_.members:
            if m.station not in parts["station"]:
                raise ValueError(f"{where}: members {m.id} renew through unknown station {m.station}")
        for f in sys_.flows:
            _check_path(f.path, parts, f"{where} flow {f.id}")
        for ln in sys_.links:
            for end in (ln.from_, ln.to):
                if end not in every:
                    raise ValueError(f"{where}: link to unknown part {end}")

        def effect_ok(e: Effect, at: str) -> None:
            kind, pid, key = _split(e.set, at)
            if pid not in parts.get(kind, set()):
                raise ValueError(f"{at}: {e.set} names an unknown {kind}")
            if key not in PARAMS[kind]:
                raise ValueError(f"{at}: {e.set}: {kind}s have no parameter {key}")
            if e.over_sec and isinstance(e.to, bool):
                raise ValueError(f"{at}: only numbers can ramp")

        def cond_ok(c: Condition, at: str) -> None:
            kind, pid, key = _split(c.metric, at)
            if pid not in parts.get(kind, set()):
                raise ValueError(f"{at}: {c.metric} names an unknown {kind}")
            if key not in PARAMS[kind] | METRICS[kind]:
                raise ValueError(f"{at}: {c.metric} is neither a parameter nor a metric")
            if c.below is None and c.at_least is None and c.equals is None:
                raise ValueError(f"{at}: a condition needs below, atLeast or equals")

        for i, fault in enumerate(self.faults):
            for e in fault.effects:
                effect_ok(e, f"{where} fault {i + 1}")
        ids = [a.id for a in self.actions]
        if len(set(ids)) != len(ids):
            raise ValueError(f"{where}: action ids must be unique")
        for a in self.actions:
            for e in a.effects:
                effect_ok(e, f"{where} action {a.id}")
            for c in a.requires:
                cond_ok(c, f"{where} action {a.id}")
            if a.requires and not a.fail_text:
                raise ValueError(f"{where} action {a.id}: an action with requires needs failText")
        for c in self.resolve.require:
            cond_ok(c, f"{where} resolve")
        for ch in self.charts:
            kind, pid, key = _split(ch.metric, f"{where} chart")
            if pid not in parts.get(kind, set()) or key not in METRICS[kind]:
                raise ValueError(f"{where}: chart metric {ch.metric} is not recorded")
        if self.slo.flow not in parts["flow"]:
            raise ValueError(f"{where}: SLO names unknown flow {self.slo.flow}")
        # The fault must land after a calm baseline, so the learner can see what normal looks like.
        if min(f.at for f in self.faults) < 30:
            raise ValueError(f"{where}: the first fault needs at least 30s of normal running before it")

        right = [o for o in self.diagnose.options if o.correct]
        if len(right) != 1:
            raise ValueError(f"{where}: the diagnosis needs exactly one correct option")
        _length_bias([o.text for o in self.diagnose.options], [o.correct for o in self.diagnose.options], f"{where} diagnosis")
        goods = [o.good for o in self.prevent.options]
        if not any(goods) or all(goods):
            raise ValueError(f"{where}: follow-ups need both good and poor options")

        for chk in self.checks:
            for st in chk.plan:
                if st.action not in ids:
                    raise ValueError(f"{where} check '{chk.name}': unknown action {st.action}")
        if not any(c.resolves for c in self.checks) or all(c.resolves for c in self.checks):
            raise ValueError(f"{where}: checks need at least one plan that resolves and one that doesn't")
        return self

    def json(self) -> dict:
        return self.model_dump(by_alias=True, mode="json", exclude_none=True)

    def listing(self) -> dict:
        return {
            "id": self.id, "title": self.title, "summary": self.summary, "difficulty": self.difficulty,
            "minutes": self.minutes, "concepts": self.concepts, "source": self.source.model_dump(mode="json"),
        }


def _split(path: str, at: str) -> tuple[str, str, str]:
    bits = path.split(".")
    if len(bits) != 3 or bits[0] not in PARAMS:
        raise ValueError(f"{at}: '{path}' should look like station.<id>.<name>")
    return bits[0], bits[1], bits[2]


def _check_path(steps: list[dict], parts: dict[str, set[str]], at: str) -> None:
    for s in steps:
        if set(s) == {"station"}:
            if s["station"] not in parts["station"]:
                raise ValueError(f"{at}: unknown station {s['station']}")
        elif set(s) == {"members"}:
            if s["members"] not in parts["members"]:
                raise ValueError(f"{at}: unknown members {s['members']}")
        elif set(s) == {"cache", "miss"}:
            if s["cache"] not in parts["cache"]:
                raise ValueError(f"{at}: unknown cache {s['cache']}")
            _check_path(s["miss"], parts, at)
        else:
            raise ValueError(f"{at}: a step is {{station}}, {{members}} or {{cache, miss}}, not {sorted(s)}")


def _length_bias(texts: list[str], right: list[bool], at: str) -> None:
    """The right answer may not stand out as the longest option (the v2 quiz lint does the same)."""
    lengths = [len(t) for t in texts]
    mean = sum(lengths) / len(lengths)
    r = lengths[right.index(True)]
    if r == max(lengths) and r > 1.2 * mean:
        raise ValueError(f"{at}: the correct option is much the longest; even out the lengths")


def load_lab(lab_dir: Path = LAB_DIR) -> dict[str, Drill]:
    drills: dict[str, Drill] = {}
    if not lab_dir.exists():
        return drills
    for f in sorted(lab_dir.glob("*.yaml")):
        raw = yaml.safe_load(f.read_text(encoding="utf-8"))
        try:
            d = Drill.model_validate(raw)
        except Exception as e:  # name the file: pydantic's message doesn't
            raise ValueError(f"{f.name}: {e}") from e
        if d.id != f.stem:
            raise ValueError(f"{f.name}: id {d.id} must match the file name")
        drills[d.id] = d
    return drills


ORDER = {"warm-up": 0, "core": 1, "hard": 2}


@lru_cache(maxsize=1)
def get_lab() -> dict[str, Drill]:
    drills = load_lab()
    return dict(sorted(drills.items(), key=lambda kv: (ORDER[kv[1].difficulty], kv[0])))


if __name__ == "__main__":
    lab = load_lab()
    if "--json" in sys.argv:
        print(json.dumps([d.json() for d in lab.values()]))
    else:
        for d in lab.values():
            print(f"{d.id}: {d.title} ({len(d.actions)} actions, {len(d.checks)} checks)")
