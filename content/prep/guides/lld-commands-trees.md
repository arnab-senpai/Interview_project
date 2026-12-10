---
id: lld-commands-trees
title: "Command, Chain of Responsibility, Composite and Iterator, in CityPark's control room"
track: lld
kind: chapter
format: lesson
minutes: 60
summary: "Four patterns for requests and structures. Command turns an action into an object you can undo, queue or log. Chain of Responsibility passes a request along handlers until one deals with it. Composite lets one spot and a whole floor answer the same question. Iterator lets callers walk any structure without knowing its shape. Learned in CityPark's control room."
sources:
  - { title: "Gamma, Helm, Johnson, Vlissides, Design Patterns (1994): Command, Chain of Responsibility, Composite, Iterator" }
  - { title: "Python docs, iterator types and generators", url: "https://docs.python.org/3/library/stdtypes.html#iterator-types" }
  - { title: "Eric Freeman and Elisabeth Robson, Head First Design Patterns (2nd ed., O'Reilly, 2020), for the teaching approach" }
lastVerified: 2026-12-10
---

## Before you start

This is the last pattern lesson of week 4, and it has four short parts. The first two are about **requests**: an attendant's click, a driver's refund claim. The last two are about **structure**: a lot made of floors, made of zones, made of spots.

You need week 1's composition and interfaces. Every pattern here is a few lines of code; the skill is noticing the sentence that calls for it.

## The situation: the control room console

CityPark's control room has a console. Attendants block a spot for cleaning and reserve a spot for a guest. Version 1 is a class with one method per action:

```python
from dataclasses import dataclass, field
from typing import Callable, Iterator, Protocol

@dataclass
class Spot:
    id: str
    status: str = "free"                        # "free", "blocked" or "reserved:<name>"

class ConsoleV1:
    def block(self, spot: Spot) -> None:
        spot.status = "blocked"

    def reserve(self, spot: Spot, guest: str) -> None:
        spot.status = f"reserved:{guest}"

a2 = Spot("A2")
ConsoleV1().block(a2)
assert a2.status == "blocked"
```

## The change requests

> "Attendants misclick. Give them Undo and Redo." Then: "Log every action with what it did." Then: "Let them schedule actions for 6 am, like blocking a whole row for cleaning."

:::think
Undo needs to know what the last action was and how to reverse it. Where would you keep that? Then think about the 6 am schedule: what would you put in the scheduler's list, if not the action itself?
:::

## The obvious fix, and why it hurts

Remember the last action as a name and its arguments, and reverse it with a chain of `if`s:

```python
class ConsoleV2:
    def __init__(self) -> None:
        self.last: tuple | None = None

    def block(self, spot: Spot) -> None:
        self.last = ("block", spot, spot.status)
        spot.status = "blocked"

    def undo(self) -> None:
        if self.last is None:
            return
        action, spot, before = self.last
        if action == "block":
            spot.status = before
        # elif action == "reserve": ...  and one more branch for every new action
        self.last = None
```

Count the cost. Every new action edits `undo`, and redo needs a second chain that mirrors it. The scheduler needs its own `if action == ...` dispatch to run stored actions, and the log needs a third. The knowledge of "what this action does and how to reverse it" is scattered across four places, and they will drift.

## Command: the idea

**Command: turn each request into an object that knows how to carry itself out (`execute`) and, when needed, how to reverse itself (`undo`). Whoever runs it (a console, a queue, a scheduler) only calls those methods, without knowing what the action is.**

A real-world picture: a sticky note with one instruction on it. Anyone can carry the note, put it in a queue, or hand it to someone else to do later. If the note also says how to reverse the instruction, anyone can undo it, without knowing what kind of job it was.

Three words you will hear:

- **Command**: the object for one request, with `execute` and `undo`.
- **Receiver**: the thing the command acts on. Here, a `Spot`.
- **Invoker**: whoever runs commands and keeps the history. Here, the `Console`.

## Command: the refactor, step by step

**Step 1: one class per action, holding everything it needs,** including whatever it must remember to undo itself.

**Step 2: the console keeps two stacks:** commands done, and commands undone (for redo).

**Step 3: a new action clears the redo stack,** because redoing an old branch after new work would be confusing.

```python
class Command(Protocol):
    label: str
    def execute(self) -> None: ...
    def undo(self) -> None: ...

class Block:
    def __init__(self, spot: Spot) -> None:
        self.spot, self.label = spot, f"block {spot.id}"
        self.before = ""

    def execute(self) -> None:
        self.before = self.spot.status           # step 1: remember what undo needs
        self.spot.status = "blocked"

    def undo(self) -> None:
        self.spot.status = self.before

class Reserve:
    def __init__(self, spot: Spot, guest: str) -> None:
        self.spot, self.guest, self.label = spot, guest, f"reserve {spot.id} for {guest}"
        self.before = ""

    def execute(self) -> None:
        if self.spot.status != "free":
            raise ValueError(f"{self.spot.id} is {self.spot.status}")
        self.before = self.spot.status
        self.spot.status = f"reserved:{self.guest}"

    def undo(self) -> None:
        self.spot.status = self.before

class Console:
    def __init__(self) -> None:
        self.done: list[Command] = []            # step 2: two stacks
        self.undone: list[Command] = []
        self.log: list[str] = []

    def run(self, cmd: Command) -> None:
        cmd.execute()                            # if this raises, nothing is recorded
        self.done.append(cmd)
        self.undone.clear()                      # step 3: new work ends the redo history
        self.log.append(cmd.label)

    def undo(self) -> None:
        if self.done:
            cmd = self.done.pop()
            cmd.undo()
            self.undone.append(cmd)
            self.log.append(f"undo {cmd.label}")

    def redo(self) -> None:
        if self.undone:
            cmd = self.undone.pop()
            cmd.execute()
            self.done.append(cmd)
            self.log.append(f"redo {cmd.label}")

a1, a2 = Spot("A1"), Spot("A2")
console = Console()
console.run(Block(a2))
console.run(Reserve(a1, "Mehta"))
console.undo()                                    # the misclick
assert a1.status == "free" and a2.status == "blocked"
console.redo()
assert a1.status == "reserved:Mehta"
console.undo(); console.undo()
assert (a1.status, a2.status) == ("free", "free")
assert console.log == ["block A2", "reserve A1 for Mehta", "undo reserve A1 for Mehta",
                       "redo reserve A1 for Mehta", "undo reserve A1 for Mehta", "undo block A2"]
```

The console has no `if` about action types. It can't: it only knows `execute`, `undo` and `label`.

Step through a block and its undo:

```scene
command-undo
```

## Command: prove it with the 6 am schedule

The scheduler stores commands and runs them later. It is a few lines, and it reuses every command that exists:

```python
class Scheduler:
    def __init__(self, console: Console) -> None:
        self.console = console
        self.pending: dict[str, list[Command]] = {}

    def at(self, time: str, cmd: Command) -> None:
        self.pending.setdefault(time, []).append(cmd)

    def tick(self, now: str) -> None:
        for cmd in self.pending.pop(now, []):
            self.console.run(cmd)                 # scheduled work can be undone like any other

row_b = [Spot("B1"), Spot("B2"), Spot("B3")]
morning = Scheduler(console)
for spot in row_b:
    morning.at("06:00", Block(spot))
morning.tick("05:59")
assert all(s.status == "free" for s in row_b)
morning.tick("06:00")
assert all(s.status == "blocked" for s in row_b)
console.undo()                                    # the last scheduled block is undone like a click
assert row_b[2].status == "free"
```

Nothing about `Block` changed to make it schedulable. A request that is an object can be stored, queued, sent, logged or replayed.

## Chain of Responsibility: the refund problem

Drivers sometimes claim a refund ("the barrier was stuck"). The rule: an attendant can approve up to 100 rupees, a supervisor up to 1,000, the manager anything above. The obvious fix is one function:

```python
def approve_v1(amount: int) -> str:
    if amount <= 100:
        return "attendant"
    elif amount <= 1_000:
        return "supervisor"
    return "manager"

assert approve_v1(450) == "supervisor"
```

Fine, until the requests arrive: "night shift has no supervisor, so the manager covers", "add a fraud check before anyone approves", "the regional office approves above 10,000". Each one edits this function, and the night-shift version is a copy of it with one branch missing.

## Chain of Responsibility: the idea

**Chain of Responsibility: line up handlers one after another. Each handler either deals with the request, or passes it to the next one. The sender only knows the first handler.**

A real-world picture: a support helpline. Level 1 answers what it can and escalates the rest to level 2, which escalates to level 3. You dial one number, and you don't need to know who finally helps you.

```python
@dataclass
class Refund:
    plate: str
    amount: int
    approved_by: str | None = None
    notes: list[str] = field(default_factory=list)

class Handler:
    def __init__(self, next_: "Handler | None" = None) -> None:
        self.next = next_

    def handle(self, r: Refund) -> Refund:
        if self.next is None:
            raise PermissionError(f"nobody can approve {r.amount} for {r.plate}")
        return self.next.handle(r)                   # default: pass it along

class Approver(Handler):
    def __init__(self, name: str, limit: int, next_: Handler | None = None) -> None:
        super().__init__(next_)
        self.name, self.limit = name, limit

    def handle(self, r: Refund) -> Refund:
        if r.amount <= self.limit:
            r.approved_by = self.name
            return r
        return super().handle(r)

class FraudCheck(Handler):
    def __init__(self, blocked: set[str], next_: Handler | None = None) -> None:
        super().__init__(next_)
        self.blocked = blocked

    def handle(self, r: Refund) -> Refund:
        if r.plate in self.blocked:
            raise PermissionError(f"{r.plate} is on the fraud list")
        r.notes.append("fraud check passed")
        return super().handle(r)

day_shift = FraudCheck({"KA99-6666"},
            Approver("attendant", 100, Approver("supervisor", 1_000, Approver("manager", 10**9))))
night_shift = FraudCheck({"KA99-6666"}, Approver("attendant", 100, Approver("manager", 10**9)))

assert day_shift.handle(Refund("KA01-0042", 450)).approved_by == "supervisor"
assert night_shift.handle(Refund("KA01-0042", 450)).approved_by == "manager"
assert day_shift.handle(Refund("KA01-0042", 60)).notes == ["fraud check passed"]
try:
    day_shift.handle(Refund("KA99-6666", 50))
    raise AssertionError("a blocked plate must be refused")
except PermissionError:
    pass
```

The night shift is a different **arrangement** of the same handlers, not a copy of the code. The fraud check is one new handler placed first. Nothing that already worked was edited.

Two things to say in an interview. First, decide what happens when nobody handles the request (here, an error) and say it. Second, in Python a chain is often just a list of functions you loop over; the linked form above is the classic one, and it shines when a handler needs to act both before and after the rest of the chain, as web middleware does.

## Composite: the free-spot question

The dashboard asks, "how many spots are free?". It asks about the whole lot, about floor 1, and about zone B of floor 1. Floor 1 is split into zones; floor 2 is small and holds its spots directly.

:::think
Write the obvious code for "free spots on floor 1" with nested loops. Now try "free spots in the whole lot" when one floor has zones and another doesn't. What does your loop have to check?
:::

The nested loops start asking "is this a zone or a spot?" with `isinstance` at every level, and the next level of nesting (a basement split into wings) adds another loop to every report.

## Composite: the idea

**Composite: let a single thing and a group of things offer the same methods. A group answers by asking each of its children and combining the answers, and a child can itself be a group. Callers treat one spot and a whole lot the same way.**

A real-world picture: a company's head count. Ask a department, and it asks each of its teams; ask a team, and it asks each person; each person answers "one". You can ask at any level, with the same question.

```python
@dataclass
class Spot:                                         # the console's Spot, with one new method
    id: str
    status: str = "free"

    def free_count(self) -> int:                    # a single spot answers for itself
        return 1 if self.status == "free" else 0

@dataclass
class Area:
    name: str
    children: list["Spot | Area"] = field(default_factory=list)

    def free_count(self) -> int:                    # a group asks its children and adds up
        return sum(child.free_count() for child in self.children)

zone_a = Area("1-A", [Spot("1-A1"), Spot("1-A2", "blocked")])
zone_b = Area("1-B", [Spot("1-B1"), Spot("1-B2"), Spot("1-B3", "reserved:Rao")])
floor_1 = Area("floor 1", [zone_a, zone_b])
floor_2 = Area("floor 2", [Spot("2-1"), Spot("2-2")])          # no zones: spots sit directly in it
lot = Area("CityPark", [floor_1, floor_2])

assert lot.free_count() == 5 and floor_1.free_count() == 3 and zone_b.free_count() == 2
assert zone_a.children[0].free_count() == 1                     # one spot answers the same question
```

Both classes have `free_count()`, so `Area` never asks what kind of child it holds. That shared method is the interface; in a bigger design you would write it down as a `Node` protocol.

No `isinstance`, and no knowledge of depth. A basement split into wings is just more `Area`s.

## Iterator: walking the tree without knowing its shape

New question from the dashboard: "list every blocked spot in floor 1", and "find the first free spot in the lot". Both need to **visit each spot**. Callers should not have to know that floor 1 has zones and floor 2 doesn't.

**Iterator: give callers a way to visit every item of a collection one at a time, without them knowing how the collection is stored.**

A real-world picture: a TV remote's "next channel" button. You don't know whether channels are stored by number, by satellite or by language. You press next and get the next one.

In Python an iterator is anything with `__next__`, and a collection offers one through `__iter__`. A generator function (a function with `yield`) writes both for you, and `yield from` hands over to a child's iterator:

```python
def spots_in(node: "Spot | Area") -> Iterator[Spot]:
    if isinstance(node, Spot):                     # the one place that knows the shape
        yield node
    else:
        for child in node.children:
            yield from spots_in(child)             # hand over to the child's walk

assert [s.id for s in spots_in(floor_1) if s.status == "blocked"] == ["1-A2"]
assert next(s for s in spots_in(lot) if s.status == "free").id == "1-A1"
```

Better still, make the walk the area's own `__iter__`, so callers write a plain `for spot in floor_1`. Here is `Area` in its final form, and the same lot built again:

```python
@dataclass
class Area:
    name: str
    children: list["Spot | Area"] = field(default_factory=list)

    def free_count(self) -> int:
        return sum(child.free_count() for child in self.children)

    def __iter__(self) -> Iterator[Spot]:
        for child in self.children:
            if isinstance(child, Area):
                yield from child                   # a sub-area walks itself
            else:
                yield child

floor_1 = Area("floor 1", [Area("1-A", [Spot("1-A1"), Spot("1-A2", "blocked")]),
                           Area("1-B", [Spot("1-B1"), Spot("1-B2"), Spot("1-B3", "reserved:Rao")])])
lot = Area("CityPark", [floor_1, Area("floor 2", [Spot("2-1"), Spot("2-2")])])

assert [s.id for s in floor_1 if s.status == "blocked"] == ["1-A2"]
assert next(s for s in lot if s.status == "free").id == "1-A1"
assert sum(1 for _ in lot) == 7 and lot.free_count() == 5
```

The question "is this a spot or an area?" is asked in exactly one place, and every caller writes a plain `for` loop. Generators are also **lazy**: `next(...)` above stopped at the first free spot without visiting the other six.

:::qa
? Is Command just a function I store and call later?
In Python, for actions without undo, yes: a stored lambda is a command. Use a class when you need `undo`, a label for the log, or saved data such as the status before the change.
? What if a command's undo can't really be undone, like sending an SMS?
Then it isn't undoable, and the honest design says so: let it raise, or record a compensating action ("send a correction"). Undo only reverses what your system controls.
? How is Chain of Responsibility different from Decorator? Both hold a "next".
A decorator always passes the call on and adds a bit. A handler in a chain may stop the request and answer it itself. Decorator: everyone works on every call. Chain: usually one handler ends up dealing with it.
? Composite and Decorator both hold objects of their own type. What is the difference?
A decorator holds exactly one inner object and adds behaviour to it. A composite holds many children and combines their answers. Decorator is a chain of one; composite is a tree.
? Do I ever write `__next__` by hand?
Rarely. Generators cover almost every case. Write a class with `__next__` when the iterator needs extra methods (peek, reset) or must be shared and resumed from several places.
? What if the tree changes while I'm walking it?
Python lists complain or skip items if changed during a loop. Collect what you want to change first (`to_block = [s for s in lot if ...]`), then change it, the same reason Observer copied its listener list in week 3.
:::

## When not to use them

**Command:** no undo, no queue, no log? A method call is clearer. **Chain:** two fixed handlers that never change order are an `if` and an `else`. **Composite:** if there is only one level (a floor of spots, never deeper), a list is enough. **Iterator:** if callers already hold a plain list, hand them the list.

:::exercise Release a reservation, with undo
Guests cancel. Write a `Release` command that turns a reserved spot back to free, refuses a spot that isn't reserved, and can be undone. The console must not change.
--- starter python
```python
class Release:
    def __init__(self, spot: Spot) -> None:
        ...   # your code
    def execute(self) -> None:
        ...
    def undo(self) -> None:
        ...
```
--- examples
```python
def test_release_then_undo():
    """Release frees the spot; undo puts the reservation back"""
    c, s = Console(), Spot("C1")
    c.run(Reserve(s, "Iyer"))
    c.run(Release(s))
    assert s.status == "free"
    c.undo()
    assert s.status == "reserved:Iyer"
```
--- tests
```python
def test_free_spot_is_refused():
    """Releasing a free spot raises ValueError and is not recorded"""
    c, s = Console(), Spot("C2")
    try:
        c.run(Release(s))
    except ValueError:
        assert s.status == "free" and c.done == []
        return
    raise AssertionError("a free spot cannot be released")

def test_blocked_spot_is_refused():
    """Releasing a blocked spot raises ValueError and leaves it blocked"""
    s = Spot("C3", "blocked")
    try:
        Release(s).execute()
    except ValueError:
        assert s.status == "blocked"
        return
    raise AssertionError("a blocked spot cannot be released")

def test_the_log_names_the_command():
    """The console logs the release and its undo"""
    c, s = Console(), Spot("C1")
    c.run(Reserve(s, "Iyer"))
    c.run(Release(s))
    c.undo()
    assert c.log[-1] == "undo release C1"

def test_redo_releases_again():
    """Redo after undo frees the spot again"""
    c, s = Console(), Spot("C1")
    c.run(Reserve(s, "Iyer"))
    c.run(Release(s))
    c.undo()
    c.redo()
    assert s.status == "free"
```
--- checks
unchanged Console
unchanged Reserve
--- hint
Store the reservation you removed in `execute`, so `undo` can put it back. Raise before changing anything if the spot isn't reserved.
--- answer
```python
class Release:
    def __init__(self, spot: Spot) -> None:
        self.spot, self.label, self.before = spot, f"release {spot.id}", ""

    def execute(self) -> None:
        if not self.spot.status.startswith("reserved:"):
            raise ValueError(f"{self.spot.id} is not reserved")
        self.before = self.spot.status
        self.spot.status = "free"

    def undo(self) -> None:
        self.spot.status = self.before

c, s = Console(), Spot("C1")
c.run(Reserve(s, "Iyer"))
c.run(Release(s))
assert s.status == "free"
c.undo()
assert s.status == "reserved:Iyer"
try:
    c.run(Release(Spot("C2")))
    raise AssertionError("a free spot cannot be released")
except ValueError:
    pass
assert c.log[-1] == "undo release C1"            # the failed command was not recorded
```
:::

:::exercise A new domain: a file browser
A folder holds files and other folders. Write `size()` for both (a folder's size is the sum of everything inside it), and make a folder iterable so `[f.name for f in folder]` lists every file at any depth.

```python
@dataclass
class File:
    name: str
    kb: int
```
--- starter python
```python
@dataclass
class File:
    name: str
    kb: int

    def size(self) -> int:
        ...   # your code

@dataclass
class Folder:
    name: str
    items: list = field(default_factory=list)   # files and folders

    def size(self) -> int:
        ...   # your code: everything inside, at any depth

    def __iter__(self):
        ...   # your code: every file inside, at any depth, in order
```
--- examples
```python
def test_sizes_add_up():
    """A folder's size is the sum of everything inside it"""
    photos = Folder("photos", [File("a.jpg", 300), Folder("2026", [File("b.jpg", 500)])])
    home = Folder("home", [File("notes.md", 4), photos])
    assert home.size() == 804 and photos.size() == 800
```
--- tests
```python
def test_iterates_files_at_any_depth():
    """Iterating a folder lists every file, depth first, in order"""
    photos = Folder("photos", [File("a.jpg", 300), Folder("2026", [File("b.jpg", 500)])])
    home = Folder("home", [File("notes.md", 4), photos])
    assert [f.name for f in home] == ["notes.md", "a.jpg", "b.jpg"]

def test_empty_folders():
    """Empty folders have size 0 and list nothing"""
    empty = Folder("tmp", [Folder("deeper")])
    assert empty.size() == 0 and list(empty) == []

def test_a_file_and_a_folder_answer_the_same_question():
    """Files and folders both answer size()"""
    assert File("x", 7).size() == 7 and Folder("f", [File("x", 7)]).size() == 7

def test_iterating_twice():
    """A folder can be listed more than once"""
    f = Folder("f", [File("a", 1), File("b", 2)])
    assert [x.name for x in f] == [x.name for x in f] == ["a", "b"]
```
--- checks
has-method File size
has-method Folder size
--- hint
`File.size` returns its own `kb`. `Folder.size` sums its children's `size()`. For iteration, a generator in `Folder.__iter__` yields a file or `yield from`s a subfolder.
--- answer
```python
@dataclass
class File:
    name: str
    kb: int
    def size(self) -> int:
        return self.kb

@dataclass
class Folder:
    name: str
    items: list["File | Folder"] = field(default_factory=list)

    def size(self) -> int:
        return sum(item.size() for item in self.items)

    def __iter__(self) -> Iterator[File]:
        for item in self.items:
            if isinstance(item, File):
                yield item
            else:
                yield from item

photos = Folder("photos", [File("a.jpg", 300), Folder("2026", [File("b.jpg", 500)])])
home = Folder("home", [File("notes.md", 4), photos])
assert home.size() == 804 and photos.size() == 800
assert [f.name for f in home] == ["notes.md", "a.jpg", "b.jpg"]
```

`File` and `Folder` share `size()` (Composite), and `Folder.__iter__` hides the nesting (Iterator).
:::

## Your design toolbox

Added in this lesson:

- When requests must be undone, queued, scheduled or logged, make each request an object (Command).
- When the handler of a request depends on the request and the arrangement changes, line handlers up and let each one handle or pass (Chain of Responsibility).
- When one thing and a group of things should answer the same question, give them the same method and let groups ask their children (Composite).
- Hide how a collection is stored behind "give me the next one" (Iterator); in Python, a generator.

## Interview notes

### Command: a request as an object

Each action becomes an object with `execute()` and `undo()`. You can then keep a history (undo, redo), queue commands, log them or replay them. Text editors, drawing tools, a parking console and "undo last transfer" in a banking LLD all use it.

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

### Chain of Responsibility: pass it along

A request goes through a list of handlers. Each one handles it, rejects it or passes it on. Middleware pipelines (auth, rate limit, validation), approval chains and support escalation all have this shape.

```python
@dataclass
class Expense:
    amount: int
    approved_by: str | None = None

class ExpenseApprover:
    def __init__(self, name: str, limit: int, next_: "ExpenseApprover | None" = None) -> None:
        self.name, self.limit, self.next = name, limit, next_
    def handle(self, e: Expense) -> Expense:
        if e.amount <= self.limit:
            e.approved_by = self.name
            return e
        if self.next is None:
            raise PermissionError(f"nobody can approve {e.amount}")
        return self.next.handle(e)

chain = ExpenseApprover("lead", 10_000, ExpenseApprover("manager", 100_000, ExpenseApprover("director", 1_000_000)))
assert chain.handle(Expense(2_500)).approved_by == "lead"
assert chain.handle(Expense(60_000)).approved_by == "manager"
```

In Python a chain is often a list of functions you loop over. Mention both and pick the simpler one unless handlers need to wrap the next one (as middleware does). Always say what happens when nobody handles it.

### Composite and Iterator

- **Composite:** leaf and group share an interface (`free_count()`, `size()`, `price()`); a group combines its children's answers. Seen in: file systems, org charts, menus with submenus, a parking lot's floors and zones, an order made of items and bundles.
- **Iterator:** `__iter__` returning a generator hides the structure; `yield from` walks nested children; generators are lazy, so `next(...)` stops early. Don't change a collection while iterating it; collect first, then change.

### Drills (do them in your repo under lld/patterns/)

- Add a `Delete` command to the editor with correct undo.
- Turn the refund chain into a list of functions and compare the two.
- Add `price()` to a menu where a combo holds items and other combos, with a 10% combo discount.

### In the interview

Start from the need ("attendants need undo", "approval depends on the amount", "ask at any level"), name the pattern in one sentence, and show the smallest code. A command with nothing to undo, queue or log is a pattern with no need.
