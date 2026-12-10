---
id: lld-logger
title: "LLD problem: logger with levels and sinks"
track: lld
kind: problem
format: lesson
minutes: 60
summary: "Your first LLD problem, worked from the interviewer's question to tested code: requirements as a dialogue, nouns to classes, a plain first version, then sinks, formatters, an injected clock and a testable singleton as the change requests arrive."
sources:
  - { title: "Python docs, logging: the standard library design this problem simplifies", url: "https://docs.python.org/3/library/logging.html" }
lastVerified: 2026-12-09
---

## The ask, and try it first

> "Design a logging library our services can use."

This is your first full LLD problem, so it is worked end to end, at the pace you would think in a real round. The CityPark gate software from week 1 will be its first user. Before reading on, give it 20 minutes on your own with the seven-step template: requirements, classes, a sketch, then code. Then read the walkthrough and compare. The parts you missed are the parts that will stick.

## Step 1: requirements, as a conversation

Interviewers leave the question vague on purpose; asking good questions is part of the grade. Here is how the first five minutes might go:

- **You:** Who calls the logger, and what do they want to record?
- **Interviewer:** Our services. Things like "gate 2 opened" or "payment failed".
- **You:** Do messages have a severity? Should some be hidden in production?
- **Interviewer:** Yes. Debug, info, warning, error. Production shows info and above.
- **You:** Where do the lines go: the console, a file, somewhere remote?
- **Interviewer:** Console and a file for now. Maybe more later.
- **You:** Can one logger write to more than one place at once?
- **Interviewer:** Yes, console and file together is common.
- **You:** What does a line look like, and will that change?
- **Interviewer:** Time, level, which component, the message. The ops team wants JSON one day.
- **You:** Is it used from several threads?
- **Interviewer:** Yes, our services are multi-threaded.
- **You:** Should I handle file rotation or sending logs over the network?
- **Interviewer:** Out of scope, but tell me how you would add them.

What you agreed, written at the top of your file:

- Levels DEBUG < INFO < WARNING < ERROR; a logger drops messages below its level.
- Destinations ("sinks"): console and file now, more later; one logger can write to several.
- Each line has time, level, logger name and message; the format will change (JSON).
- Safe to call from several threads.
- Out of scope: rotation, network sinks, async writing. Mention them as extensions.

Notice which answers hint at change: "maybe more later" (sinks) and "JSON one day" (format). Those are the places your design needs seams.

## Steps 2 to 4: nouns to classes, and a first sketch

Underline the nouns in the requirements and decide what each one is:

| Noun | Becomes | Why |
| --- | --- | --- |
| logger | class `Logger` | has behaviour: filter by level, hand off lines |
| level | enum `Level` | a fixed, ordered set of values |
| message, time, name | fields of a `Record` | plain data about one log call |
| line format | interface `Formatter` | stated to change (JSON) |
| destination (console, file) | interface `Sink`, one class per kind | stated to grow |
| thread | not a class | a constraint: the file sink needs a lock |

Verbs become methods: "log at a level" becomes `Logger.log(level, message)` with `info()`, `error()` shortcuts; "write a line" becomes `Sink.write(line)`; "format" becomes `Formatter.format(record)`.

```text
Logger 1 ---- 1 Formatter  <|-- PlainFormatter, JsonFormatter
Logger 1 o--- 1..* Sink    <|-- ConsoleSink, FileSink, MemorySink
Logger ..> Record           (builds one per call)
```

The flow for one call: `logger.info(msg)` makes a Record, returns early if the level is too low, formats it once, and hands the text to each sink.

:::think
Before reading on: which two of these classes would you leave out if you had only 30 minutes? Which two must stay, because the interviewer told you they will change?
:::

## Version 1: the plainest thing that works

Start with something that runs. In a real round this is your safety net: if time runs out, you still have working code.

```python
class Level1Logger:
    ORDER = {"DEBUG": 10, "INFO": 20, "WARNING": 30, "ERROR": 40}

    def __init__(self, name: str, level: str = "INFO") -> None:
        self.name, self.level = name, level
        self.lines: list[str] = []                    # stands in for the console

    def log(self, level: str, message: str) -> None:
        if self.ORDER[level] < self.ORDER[self.level]:
            return
        self.lines.append(f"{level} {self.name}: {message}")

v1 = Level1Logger("gate")
v1.log("DEBUG", "sensor tick")
v1.log("ERROR", "barrier stuck")
assert v1.lines == ["ERROR gate: barrier stuck"]
```

It filters by level and it works. Now run the interviewer's follow-ups against it, one at a time, and let each one shape the design.

## The change requests shape the design

**"Write to a file as well as the console."** Version 1 has the destination welded in (`self.lines.append`). Adding a file means editing `log`, and adding a third destination means editing it again. That is the open/closed problem from SOLID. The fix: a `Sink` interface with `write(line)`, and the logger holds a list of sinks. A new destination is a new class.

**"How do you test that an error was logged?"** With a list of sinks, a test passes a `MemorySink` that just keeps lines. But the timestamp still changes every run, so the exact line cannot be checked. The fix: inject the clock, a function that returns the time. Production passes the real clock; tests pass a fixed one. That is dependency inversion from SOLID, applied to time.

**"Ops wants JSON lines."** If the format lives inside `log`, JSON means editing the logger. The fix: a `Formatter` interface. Plain text and JSON are two classes; the logger calls whichever it was given.

**"Every part of the service should share one logger per name."** Here is the trap. The textbook answer is a Singleton, a class that allows only one instance, reached through a global. But a hard global is hard to test: every test shares its state. The better answer is a small registry function, `get_logger(name)`, that returns the same logger for the same name, while tests can still build their own `Logger` directly.

**"Two threads log to the same file."** Two writes can interleave and produce half lines. The file sink takes a lock around each write. The logger itself needs no lock: it keeps no state that changes per call.

Each request added one seam: sinks (Strategy, which you meet properly in week 3), formatters (also Strategy), an injected clock (dependency inversion), a registry instead of a hard singleton, and one lock where the shared resource is.

## Step 6: reference code


```python
from __future__ import annotations

import threading
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime, timezone
from enum import IntEnum
from typing import Callable


class Level(IntEnum):
    DEBUG = 10
    INFO = 20
    WARNING = 30
    ERROR = 40


@dataclass(frozen=True)
class Record:
    at: datetime
    level: Level
    name: str
    message: str


class Formatter(ABC):
    @abstractmethod
    def format(self, r: Record) -> str: ...


class PlainFormatter(Formatter):
    def format(self, r: Record) -> str:
        return f"{r.at.isoformat(timespec='seconds')} {r.level.name:<7} {r.name}: {r.message}"


class Sink(ABC):
    @abstractmethod
    def write(self, line: str) -> None: ...


class ConsoleSink(Sink):
    def write(self, line: str) -> None:
        print(line)


class MemorySink(Sink):
    def __init__(self) -> None:
        self.lines: list[str] = []

    def write(self, line: str) -> None:
        self.lines.append(line)


class FileSink(Sink):
    def __init__(self, path: str) -> None:
        self._path = path
        self._lock = threading.Lock()          # two threads must not interleave half lines

    def write(self, line: str) -> None:
        with self._lock, open(self._path, "a", encoding="utf-8") as f:
            f.write(line + "\n")


class Logger:
    def __init__(self, name: str, level: Level = Level.INFO, sinks: list[Sink] | None = None,
                 formatter: Formatter | None = None,
                 clock: Callable[[], datetime] = lambda: datetime.now(timezone.utc)) -> None:
        self.name = name
        self.level = level
        self.sinks = sinks if sinks is not None else [ConsoleSink()]
        self.formatter = formatter or PlainFormatter()
        self._clock = clock

    def log(self, level: Level, message: str) -> None:
        if level < self.level:
            return
        line = self.formatter.format(Record(self._clock(), level, self.name, message))
        for sink in self.sinks:
            sink.write(line)

    def debug(self, m: str) -> None: self.log(Level.DEBUG, m)
    def info(self, m: str) -> None: self.log(Level.INFO, m)
    def warning(self, m: str) -> None: self.log(Level.WARNING, m)
    def error(self, m: str) -> None: self.log(Level.ERROR, m)


_registry: dict[str, Logger] = {}
_registry_lock = threading.Lock()


def get_logger(name: str) -> Logger:
    """One shared logger per name (the singleton the problem asks for), still replaceable in tests."""
    with _registry_lock:
        if name not in _registry:
            _registry[name] = Logger(name)
        return _registry[name]
```

A test, with a fixed clock so the output is exact:

```python
def test_logger_filters_and_formats() -> None:
    fixed = datetime(2026, 12, 14, 9, 0, tzinfo=timezone.utc)
    mem = MemorySink()
    log = Logger("orders", Level.INFO, [mem], clock=lambda: fixed)
    log.debug("hidden")
    log.error("payment failed")
    assert mem.lines == ["2026-12-14T09:00:00+00:00 ERROR   orders: payment failed"]

test_logger_filters_and_formats()
```


## Mistakes reviewers see

- **The format built inside `log`.** Then JSON means editing the logger. Keep formatting behind an interface.
- **A Singleton class with a hidden global and no way to replace it in tests.** Say why you chose a registry function instead.
- **`datetime.now()` called inside `log`.** The output cannot be tested exactly. Inject the clock.
- **A lock around the whole logger.** Only the file is shared; lock the narrowest thing.
- **Printing errors and carrying on.** A sink that fails should raise or report, not silently drop lines.

:::qa
? Isn't this over-designed for a logger?
For a 20-line script, yes: Python's `print` is a logger. The interviewer told you sinks and formats will change and threads exist, so those three seams are earned. Rotation and network sinks were not asked for, so they stay extensions.
? Why is `Level` an `IntEnum` and not strings?
Levels have an order (DEBUG < INFO), and an `IntEnum` compares as numbers, so `level < self.level` just works. Strings would need the lookup table version 1 used.
? Why does `MemorySink` exist if nobody uses it in production?
It is for tests. Building a fake into the design, behind the same interface as the real thing, is normal and interviewers like seeing it.
? Should `Logger` be a Singleton?
Not as a class that forbids a second instance. "One logger per name" is a lookup rule, so a registry function gives you sharing without making tests share state.
? Where exactly does the lock go, and why there?
In `FileSink.write`, because the file is the only thing two threads share. `MemorySink.lines.append` is safe enough for tests in CPython; a production in-memory sink would lock too.
:::

:::exercise Add a JSON formatter
Write `JsonFormatter(Formatter)` so that a record becomes one JSON object per line with keys `at`, `level`, `logger` and `message`. Check that the `Logger` class did not need any edit.
--- starter python
```python
import json

class JsonFormatter(Formatter):
    def format(self, r: Record) -> str:
        ...   # your code: one JSON object with the keys at, level, logger and message
```
--- examples
```python
def test_warning_as_json():
    """A warning becomes one JSON object with the four keys"""
    at = datetime(2026, 12, 14, 9, 0, tzinfo=timezone.utc)
    mem = MemorySink()
    Logger("gate", Level.INFO, [mem], JsonFormatter(), clock=lambda: at).warning("queue long")
    assert json.loads(mem.lines[0]) == {"at": "2026-12-14T09:00:00+00:00", "level": "WARNING",
                                        "logger": "gate", "message": "queue long"}
```
--- tests
```python
def test_one_line_per_record():
    """Each record is exactly one line, even when the message has quotes"""
    at = datetime(2026, 12, 14, 9, 0, tzinfo=timezone.utc)
    mem = MemorySink()
    Logger("gate", Level.INFO, [mem], JsonFormatter(), clock=lambda: at).error('said "stop"\nthen left')
    assert len(mem.lines) == 1 and "\n" not in mem.lines[0]
    assert json.loads(mem.lines[0])["message"] == 'said "stop"\nthen left'

def test_level_filter_still_works():
    """The logger's own level still filters before formatting"""
    mem = MemorySink()
    Logger("gate", Level.WARNING, [mem], JsonFormatter()).info("ignored")
    assert mem.lines == []
```
--- checks
implements JsonFormatter Formatter
unchanged Logger
unchanged Record
--- change
The finance team wants a spreadsheet: a `CsvFormatter` that writes `at,level,logger,message` on one line, for example `2026-12-14T09:00:00+00:00,WARNING,gate,queue long`. Add it without editing `JsonFormatter` or `Logger`.
--- change tests
```python
def test_csv_line():
    """A warning becomes one comma-separated line"""
    at = datetime(2026, 12, 14, 9, 0, tzinfo=timezone.utc)
    mem = MemorySink()
    Logger("gate", Level.INFO, [mem], CsvFormatter(), clock=lambda: at).warning("queue long")
    assert mem.lines == ["2026-12-14T09:00:00+00:00,WARNING,gate,queue long"]
```
--- change answer
```python
class CsvFormatter(Formatter):
    def format(self, r: Record) -> str:
        return ",".join([r.at.isoformat(timespec="seconds"), r.level.name, r.name, r.message])
```
--- hint
`json.dumps` with a dict; `r.level.name` gives `"ERROR"`; `r.at.isoformat(timespec="seconds")` gives the time.
--- answer
```python
import json

class JsonFormatter(Formatter):
    def format(self, r: Record) -> str:
        return json.dumps({"at": r.at.isoformat(timespec="seconds"), "level": r.level.name,
                           "logger": r.name, "message": r.message})

at = datetime(2026, 12, 14, 9, 0, tzinfo=timezone.utc)
mem = MemorySink()
Logger("gate", Level.INFO, [mem], JsonFormatter(), clock=lambda: at).warning("queue long")
assert json.loads(mem.lines[0]) == {"at": "2026-12-14T09:00:00+00:00", "level": "WARNING",
                                    "logger": "gate", "message": "queue long"}
```

`Logger` was not edited: the formatter is a part it holds, so a new format is a new class.
:::

:::exercise Per-sink levels
Ops wants errors sent to a pager while everything goes to the file. Without editing `Logger`, write a `LevelFilter(Sink)` that wraps another sink and only passes lines at or above its own level. Decide what it needs to know, given that a sink receives a formatted string, not a Record.
--- starter python
```python
class LevelFilter(Sink):
    def __init__(self, inner: Sink, level: Level) -> None:
        ...   # your code

    def write(self, line: str) -> None:
        ...   # your code: pass the line on only when its level is at or above self's level
```
--- examples
```python
def test_only_errors_reach_the_pager():
    """Everything goes to the file; only the error reaches the pager"""
    pager, everything = MemorySink(), MemorySink()
    log = Logger("gate", Level.DEBUG, [everything, LevelFilter(pager, Level.ERROR)])
    log.info("opened")
    log.error("barrier stuck")
    assert len(everything.lines) == 2 and len(pager.lines) == 1
```
--- tests
```python
def test_warning_does_not_page():
    """A warning stays below an ERROR filter"""
    pager = MemorySink()
    Logger("gate", Level.DEBUG, [LevelFilter(pager, Level.ERROR)]).warning("slow")
    assert pager.lines == []

def test_the_line_passes_unchanged():
    """A line that passes is written exactly as it came"""
    pager, everything = MemorySink(), MemorySink()
    Logger("gate", Level.DEBUG, [everything, LevelFilter(pager, Level.WARNING)]).error("down")
    assert pager.lines == everything.lines

def test_filters_can_wrap_filters():
    """A filter can wrap another filter: the stricter one wins"""
    pager = MemorySink()
    log = Logger("gate", Level.DEBUG, [LevelFilter(LevelFilter(pager, Level.ERROR), Level.INFO)])
    log.warning("slow")
    log.error("down")
    assert len(pager.lines) == 1
```
--- checks
implements LevelFilter Sink
unchanged Logger
--- hint
A sink sees only text. Either give the wrapper a way to read the level back out of the line, or change what sinks receive. For this exercise, read the level from the plain format: it is the second space-separated word.
--- answer
```python
class LevelFilter(Sink):
    """Wraps a sink and passes on only lines at or above `level` (plain format: level is the second word)."""

    def __init__(self, inner: Sink, level: Level) -> None:
        self.inner, self.level = inner, level

    def write(self, line: str) -> None:
        if Level[line.split()[1]] >= self.level:
            self.inner.write(line)

pager, everything = MemorySink(), MemorySink()
log = Logger("gate", Level.DEBUG, [everything, LevelFilter(pager, Level.ERROR)], clock=lambda: at)
log.info("opened")
log.error("barrier stuck")
assert len(everything.lines) == 2 and len(pager.lines) == 1
```

This wrapper has the same interface as the thing it wraps and adds a rule: that is the Decorator pattern from week 4. Parsing the level back out of text is fragile, which is a good thing to say out loud; the cleaner fix is to pass the `Record` to sinks and format inside each sink.
:::

## Interview notes

**Requirements:** levels DEBUG < INFO < WARNING < ERROR with a per-logger threshold; several sinks per logger (console, file, memory for tests); line = time, level, name, message, format will change; thread-safe. Out of scope: rotation, network sinks, async.

**Classes:** `Level` (IntEnum), `Record` (frozen dataclass), `Formatter` interface (`PlainFormatter`, `JsonFormatter`), `Sink` interface (`ConsoleSink`, `FileSink`, `MemorySink`), `Logger` (level, formatter, sinks, injected clock), `get_logger(name)` registry.

**Patterns:** Strategy for formatters and sinks; a registry instead of a hard Singleton, so tests can build their own logger; a lock only inside `FileSink`.

**Extensions to rehearse:**

- **Async writing:** a queue and one writer thread, so a slow sink does not slow the caller. What happens to queued lines on shutdown?
- **Per-sink levels:** errors to a pager sink, everything to a file. Move the level check into the sink, or wrap a sink in a `LevelFilter` (a decorator).
- **Structured logs:** a `JsonFormatter`. Nothing else changes, which proves the strategy split was right.
