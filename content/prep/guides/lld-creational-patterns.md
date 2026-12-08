---
id: lld-creational-patterns
title: "Creational patterns: factory, builder, singleton"
track: lld
kind: chapter
minutes: 60
summary: "Three ways to control how objects get made: a factory picks the class, a builder assembles a complex object step by step, and a singleton (used rarely) guarantees one shared instance."
sources:
  - { title: "Gamma, Helm, Johnson, Vlissides, Design Patterns (1994), chapter 3: creational patterns" }
  - { title: "Joshua Bloch, Effective Java (3rd ed.), items 1 to 3: static factories, builders, singletons" }
  - { title: "Python docs, dataclasses", url: "https://docs.python.org/3/library/dataclasses.html" }
lastVerified: 2026-12-08
---

## Why these come up in LLD rounds

Every design creates objects. The interviewer is listening for whether creation is in one place you can change, or scattered as `if kind == ...: X()` across the code. You need to know what each pattern solves, when not to use it, and how it looks in plain Python. Python first: several of these patterns shrink to a few lines because functions and classes are values.

## Factory: one place decides which class

Use a factory when the caller knows what it wants ("a payment for UPI") but should not know which class implements it. Adding a new kind then means one new class and one registry entry, not edits across the codebase. This is the open/closed principle from week 2 in practice.

```python
from abc import ABC, abstractmethod

class Notifier(ABC):
    @abstractmethod
    def send(self, to: str, text: str) -> str: ...

class EmailNotifier(Notifier):
    def send(self, to: str, text: str) -> str:
        return f"email to {to}: {text}"

class SmsNotifier(Notifier):
    def send(self, to: str, text: str) -> str:
        return f"sms to {to}: {text[:160]}"

class NotifierFactory:
    _registry: dict[str, type[Notifier]] = {"email": EmailNotifier, "sms": SmsNotifier}

    @classmethod
    def register(cls, channel: str, notifier: type[Notifier]) -> None:
        cls._registry[channel] = notifier

    @classmethod
    def create(cls, channel: str) -> Notifier:
        try:
            return cls._registry[channel]()
        except KeyError:
            raise ValueError(f"unknown channel {channel!r}") from None

class PushNotifier(Notifier):                  # a new channel: no edits to the factory
    def send(self, to: str, text: str) -> str:
        return f"push to {to}: {text}"

NotifierFactory.register("push", PushNotifier)
assert NotifierFactory.create("push").send("u1", "hi") == "push to u1: hi"
assert isinstance(NotifierFactory.create("email"), EmailNotifier)
```

Names you will hear: a **simple factory** is the one above (one method picks the class). The GoF **factory method** lets a subclass decide what to create (an `Exporter` base with `make_writer()` overridden by `CsvExporter`). An **abstract factory** creates a family of related objects together (a UI kit that makes a matching button, checkbox and menu for one theme). In an interview, say "a factory with a registry" unless the problem really has families.

When not to: if there are two classes and no sign of a third, a plain constructor call is clearer.

## Builder: many optional parts, built step by step

Use a builder when an object has many optional fields, must be valid as a whole, and you want readable construction instead of a constructor with ten positional arguments. The builder collects the parts, then `build()` checks the rules once and returns a frozen object (its fields cannot be reassigned; it gets its own copy of the headers).

```python
from dataclasses import dataclass

@dataclass(frozen=True)
class HttpRequest:
    method: str
    url: str
    headers: dict[str, str]
    body: str | None
    timeout_s: float

class HttpRequestBuilder:
    def __init__(self, method: str, url: str) -> None:
        self._method, self._url = method.upper(), url
        self._headers: dict[str, str] = {}
        self._body: str | None = None
        self._timeout_s = 10.0

    def header(self, name: str, value: str) -> "HttpRequestBuilder":
        self._headers[name] = value
        return self                              # returning self allows chaining

    def json(self, body: str) -> "HttpRequestBuilder":
        self._body = body
        return self.header("Content-Type", "application/json")

    def timeout(self, seconds: float) -> "HttpRequestBuilder":
        self._timeout_s = seconds
        return self

    def build(self) -> HttpRequest:
        if self._method in ("GET", "HEAD") and self._body is not None:
            raise ValueError(f"{self._method} must not have a body")
        if self._timeout_s <= 0:
            raise ValueError("timeout must be positive")
        return HttpRequest(self._method, self._url, dict(self._headers), self._body, self._timeout_s)

req = HttpRequestBuilder("post", "/orders").json('{"sku": "A1"}').timeout(2).build()
assert req.method == "POST" and req.headers["Content-Type"] == "application/json" and req.timeout_s == 2
try:
    HttpRequestBuilder("get", "/orders").json("{}").build()
    raise AssertionError("a GET with a body should be refused")
except ValueError:
    pass
```

The Python shortcut: for a simple object, a `@dataclass` with keyword arguments and defaults already reads like a builder (`Pizza(size="L", cheese=True)`), and `__post_init__` can validate. Reach for a real builder when construction has steps, rules across fields, or several ways to fill a part (the `json()` method above sets a body and a header together).

## Singleton: one shared instance (use sparingly)

A singleton guarantees one instance and a global way to reach it: a configuration object, a connection pool, an ID generator. It is also the pattern interviewers most like to question, because it is global state: it hides dependencies and makes tests share data. Say that before you write one.

In Python, a module is already a singleton (it is imported once), so the honest answer is often "a module-level instance". If the interviewer wants a class, make construction thread-safe:

```python
import threading

class IdGenerator:
    _instance: "IdGenerator | None" = None
    _lock = threading.Lock()

    def __new__(cls) -> "IdGenerator":
        if cls._instance is None:                 # fast path, no lock once created
            with cls._lock:
                if cls._instance is None:         # check again inside the lock
                    inst = super().__new__(cls)
                    inst._next = 0
                    inst._counter_lock = threading.Lock()
                    cls._instance = inst
        return cls._instance

    def next_id(self) -> int:
        with self._counter_lock:
            self._next += 1
            return self._next

a, b = IdGenerator(), IdGenerator()
assert a is b and a.next_id() == 1 and b.next_id() == 2

ids: list[int] = []
threads = [threading.Thread(target=lambda: ids.extend(IdGenerator().next_id() for _ in range(1000))) for _ in range(4)]
for t in threads:
    t.start()
for t in threads:
    t.join()
assert len(set(ids)) == 4000                      # no duplicates across threads
```

The better design in most interviews: create one instance at startup and pass it to the classes that need it (dependency injection). You keep "only one" without the hidden global, and tests can pass a fake. In Java the idiomatic singleton is an `enum` with one value or a static holder class; mention it if the interviewer works in Java.

## Choosing, in one table

| You hear | Reach for | Not when |
| --- | --- | --- |
| "Support email, SMS, and later push" | Factory with a registry | Only one or two fixed classes |
| "Order has 12 optional fields and rules between them" | Builder (or a dataclass with validation) | Three required fields: a constructor is fine |
| "There must be exactly one X" | Pass one instance in; a singleton only if asked | You need different instances in tests |

## Drills (do them in your repo under lld/creational/)

- Add a `WhatsAppNotifier` without editing `NotifierFactory`. Then write a test that registers a fake notifier.
- Add a `retries(n)` step to the request builder and refuse `n > 5` in `build()`.
- Rewrite `IdGenerator` as a plain class passed into two services, and test each service with its own instance.

## In the interview

Name the pattern only after you have said the problem it solves: "payment methods will grow, so creation goes through one factory". Then show the smallest version. For singletons, lead with the testing cost and offer injection first.
