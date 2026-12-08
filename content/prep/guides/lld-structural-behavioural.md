---
id: lld-structural-behavioural
title: "Decorator, Adapter, State, Command, Chain of Responsibility"
track: lld
kind: chapter
minutes: 90
summary: "Five patterns that answer five recurring LLD needs: add behaviour without subclassing (Decorator), fit a foreign interface (Adapter), change behaviour by mode (State), turn requests into objects you can queue and undo (Command), and pass a request along handlers until one deals with it (Chain of Responsibility)."
sources:
  - { title: "Gamma, Helm, Johnson, Vlissides, Design Patterns (1994): Decorator, Adapter, State, Command, Chain of Responsibility" }
  - { title: "Python docs, functools.wraps", url: "https://docs.python.org/3/library/functools.html#functools.wraps" }
lastVerified: 2026-12-08
---

## How to use this chapter

Do not learn these as five diagrams. Learn the sentence that triggers each one, write the small example yourself, then do the drill. In a round you will rarely say a pattern's name first; you say the need ("retries and logging around any client") and the pattern follows.

| You hear | Pattern |
| --- | --- |
| "Add logging, retries, caching around it, in any combination" | Decorator |
| "We must use this third-party SDK, but its interface is different" | Adapter |
| "It behaves differently when idle, running, paused, failed" | State |
| "Undo, redo, queue it, log it, run it later" | Command |
| "Try handler A, else B, else C", "a pipeline of checks" | Chain of Responsibility |

## Decorator: wrap to add behaviour

A decorator has the same interface as the thing it wraps, does something extra, and delegates the rest. Wrappers stack in any order, which is what subclassing cannot do without a class for every combination (`RetryingLoggingCachingClient`...).

```python
from typing import Protocol

class Fetcher(Protocol):
    def get(self, url: str) -> str: ...

class FlakyFetcher:
    """Stands in for a network client: fails the first `fails` calls."""
    def __init__(self, fails: int) -> None:
        self.fails, self.calls = fails, 0
    def get(self, url: str) -> str:
        self.calls += 1
        if self.calls <= self.fails:
            raise ConnectionError("timeout")
        return f"body of {url}"

class Retrying:
    def __init__(self, inner: Fetcher, attempts: int) -> None:
        self.inner, self.attempts = inner, attempts
    def get(self, url: str) -> str:
        for attempt in range(1, self.attempts + 1):
            try:
                return self.inner.get(url)
            except ConnectionError:
                if attempt == self.attempts:
                    raise
        raise AssertionError("unreachable")

class Caching:
    def __init__(self, inner: Fetcher) -> None:
        self.inner, self.cache = inner, {}
    def get(self, url: str) -> str:
        if url not in self.cache:
            self.cache[url] = self.inner.get(url)
        return self.cache[url]

raw = FlakyFetcher(fails=2)
client = Caching(Retrying(raw, attempts=3))       # cache outside, retries inside
assert client.get("/a") == "body of /a" and raw.calls == 3
assert client.get("/a") == "body of /a" and raw.calls == 3   # served from the cache
```

Python's `@decorator` syntax is the same idea for functions (use `functools.wraps` so the wrapped function keeps its name). Say which you mean: the class-level pattern is what an LLD round wants when the wrapped thing is an object with an interface.

## Adapter: make a foreign interface fit

Your code talks to a `PaymentGateway` with `charge(paise, ref)`. A vendor SDK offers `make_payment(amount_in_rupees: float, idempotency_key)`. Write one small class that implements your interface by calling theirs. The rest of the code never sees the vendor.

```python
class PaymentGateway(Protocol):
    def charge(self, amount_paise: int, ref: str) -> bool: ...

class VendorSdk:                                   # not ours; we cannot change it
    def __init__(self) -> None:
        self.seen: dict[str, float] = {}
    def make_payment(self, amount_in_rupees: float, idempotency_key: str) -> dict:
        self.seen.setdefault(idempotency_key, amount_in_rupees)
        return {"status": "SUCCESS", "amount": self.seen[idempotency_key]}

class VendorAdapter:
    def __init__(self, sdk: VendorSdk) -> None:
        self.sdk = sdk
    def charge(self, amount_paise: int, ref: str) -> bool:
        result = self.sdk.make_payment(amount_paise / 100, idempotency_key=ref)
        return result["status"] == "SUCCESS"

gateway: PaymentGateway = VendorAdapter(VendorSdk())
assert gateway.charge(49_900, "order-17")
```

Keep conversions (paise to rupees, status strings to booleans, their exceptions to yours) inside the adapter. That is the whole point: one place to change when the vendor changes.

Adapter versus Decorator: an adapter changes the interface and keeps the behaviour; a decorator keeps the interface and adds behaviour.

## State: behaviour depends on the mode

You met State in the vending machine. The rule: when the same call means different things in different modes, give each mode a class, and let a state decide the next state. The context object just delegates. Here is a media player:

```python
class Player:
    def __init__(self) -> None:
        self.state: "PlayerState" = Stopped()
        self.log: list[str] = []
    def press_play(self) -> None:
        self.state = self.state.play(self)
    def press_pause(self) -> None:
        self.state = self.state.pause(self)

class PlayerState:
    def play(self, p: Player) -> "PlayerState":
        return self
    def pause(self, p: Player) -> "PlayerState":
        return self                                # default: ignore

class Stopped(PlayerState):
    def play(self, p: Player) -> PlayerState:
        p.log.append("start from the beginning")
        return Playing()

class Playing(PlayerState):
    def pause(self, p: Player) -> PlayerState:
        p.log.append("pause")
        return Paused()

class Paused(PlayerState):
    def play(self, p: Player) -> PlayerState:
        p.log.append("resume")
        return Playing()

player = Player()
for press in (player.press_play, player.press_pause, player.press_pause, player.press_play):
    press()
assert player.log == ["start from the beginning", "pause", "resume"] and isinstance(player.state, Playing)
```

With two modes and two calls, an `if` is fine. Reach for State when modes or calls grow and the `if` chains start repeating in every method.

## Command: a request as an object

Wrap each action in an object with `execute()` and `undo()`. You can then keep a history (undo, redo), queue commands, log them, or replay them. Text editors, drawing tools, and "undo last transfer" in a banking LLD all use it.

```python
class Document:
    def __init__(self) -> None:
        self.text = ""

class Insert:
    def __init__(self, doc: Document, pos: int, s: str) -> None:
        self.doc, self.pos, self.s = doc, pos, s
    def execute(self) -> None:
        t = self.doc.text
        self.doc.text = t[: self.pos] + self.s + t[self.pos :]
    def undo(self) -> None:
        t = self.doc.text
        self.doc.text = t[: self.pos] + t[self.pos + len(self.s) :]

class Editor:
    def __init__(self, doc: Document) -> None:
        self.doc = doc
        self.done: list[Insert] = []
        self.undone: list[Insert] = []
    def run(self, cmd: Insert) -> None:
        cmd.execute()
        self.done.append(cmd)
        self.undone.clear()                        # a new action ends the redo history
    def undo(self) -> None:
        if self.done:
            cmd = self.done.pop()
            cmd.undo()
            self.undone.append(cmd)
    def redo(self) -> None:
        if self.undone:
            cmd = self.undone.pop()
            cmd.execute()
            self.done.append(cmd)

doc = Document()
ed = Editor(doc)
ed.run(Insert(doc, 0, "hello"))
ed.run(Insert(doc, 5, " world"))
ed.undo()
assert doc.text == "hello"
ed.redo()
assert doc.text == "hello world"
ed.undo(); ed.run(Insert(doc, 5, "!"))
ed.redo()                                          # nothing to redo after a new action
assert doc.text == "hello!"
```

Say the hard part: undo must restore exactly, so each command stores what it needs (here, the position and the text). For deletes, store the deleted text when you execute.

## Chain of Responsibility: pass it along

A request goes through a list of handlers. Each one either handles it, rejects it, or passes it on. Middleware pipelines (auth, rate limit, validation), approval chains (team lead approves up to 10,000, manager up to 1,00,000, director above), and support escalation all have this shape.

```python
from dataclasses import dataclass

@dataclass
class Expense:
    amount: int
    approved_by: str | None = None

class Approver:
    def __init__(self, name: str, limit: int, next_: "Approver | None" = None) -> None:
        self.name, self.limit, self.next = name, limit, next_
    def handle(self, e: Expense) -> Expense:
        if e.amount <= self.limit:
            e.approved_by = self.name
            return e
        if self.next is None:
            raise PermissionError(f"nobody can approve {e.amount}")
        return self.next.handle(e)

chain = Approver("lead", 10_000, Approver("manager", 100_000, Approver("director", 1_000_000)))
assert chain.handle(Expense(2_500)).approved_by == "lead"
assert chain.handle(Expense(60_000)).approved_by == "manager"
try:
    chain.handle(Expense(5_000_000))
    raise AssertionError("over every limit")
except PermissionError:
    pass
```

In Python a chain is often just a list of functions you loop over. The linked version above is the classic form; mention both and pick the simpler one unless handlers need to wrap the next one (as middleware does).

## Drills (do them in your repo under lld/patterns/)

- Add a `Logging` decorator to the fetcher that records each URL, and show both orders (logging outside or inside retries) and what each logs.
- Add a `Delete` command to the editor with correct undo.
- Add a `Buffering` state to the player: play while buffering does nothing, and buffering returns to the state it came from.
- Turn the approval chain into a list of functions and compare the two.

## In the interview

Start from the need, name the pattern in one sentence, and show the smallest code. Interviewers mark you down for patterns with no need ("I added a Command here for extensibility" when nothing is undone or queued), and up for saying when not to use one.
