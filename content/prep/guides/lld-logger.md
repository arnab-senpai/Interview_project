---
id: lld-logger
title: "LLD problem: logger with levels and sinks"
track: lld
kind: problem
minutes: 60
summary: "A warm-up: strategy for formatters and sinks, and a singleton you can still test."
sources:
  - { title: "Python docs, logging: the standard library design this problem simplifies", url: "https://docs.python.org/3/library/logging.html" }
lastVerified: 2026-12-08
---

## The problem

Design a logging library. Try it yourself for 45 minutes with the template before you read the reference below.

## Step 1: requirements

- Levels: DEBUG < INFO < WARNING < ERROR. A logger drops messages below its level.
- Sinks (destinations): console, file, and an in-memory sink for tests. A logger can write to several.
- Each line has a timestamp, level, logger name and message, in a format that can change.
- Out of scope: rotation, network sinks, async writing (mention them as extensions).

## Steps 2 to 4: entities, diagram, flow

- `Level` (enum), `Record` (dataclass), `Formatter` (interface), `Sink` (interface) with `ConsoleSink`, `FileSink`, `MemorySink`, and `Logger` that has a level, a formatter and a list of sinks.
- Logger 1 to * Sink (aggregation: sinks can be shared). Logger 1 to 1 Formatter.
- Flow: `logger.info(msg)` makes a Record, returns early if the level is too low, formats it, and hands the text to each sink.

## Step 5: patterns

- **Strategy** for `Formatter` and `Sink`: swap behaviour without touching `Logger`.
- **Singleton**, carefully: one shared logger per name is handy, but a hard-coded global is hard to test. Use a registry function, and let tests build their own `Logger`.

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

## Step 7: extensions to rehearse

- **Async writing:** a queue and one writer thread, so a slow sink does not slow the caller. What happens to queued lines on shutdown?
- **Per-sink levels:** errors to a pager sink, everything to a file. Move the level check into the sink, or wrap a sink in a `LevelFilter` (a decorator).
- **Structured logs:** a `JsonFormatter`. Nothing else changes, which proves the strategy split was right.
