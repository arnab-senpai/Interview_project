---
id: lld-state-template
title: "State and Template Method, on CityPark's barrier and nightly reports"
track: lld
kind: chapter
format: lesson
minutes: 40
summary: "Two patterns about steps. State gives each mode of an object its own class, so the same call can mean different things in different modes. Template Method writes a fixed sequence of steps once and lets subclasses fill in the details. Learned on CityPark's exit barrier and its nightly revenue reports, then set side by side with Strategy."
sources:
  - { title: "Gamma, Helm, Johnson, Vlissides, Design Patterns (1994): State, Template Method" }
  - { title: "Python docs, abc (abstract base classes)", url: "https://docs.python.org/3/library/abc.html" }
  - { title: "Eric Freeman and Elisabeth Robson, Head First Design Patterns (2nd ed., O'Reilly, 2020), for the teaching approach" }
lastVerified: 2026-12-10
---

## Before you start

You met State in week 2's vending machine. You see it again here on a new machine, because a pattern you have used twice is one you will recognise in an interview. Then comes Template Method, a pattern for "the same steps, with different details".

Both are easy to confuse with week 3's Strategy. The end of this lesson puts all three side by side, and that comparison is a common interview question.

## The situation: the exit barrier

CityPark's exit barrier reacts to four events: a payment went through, a car drove past the sensor, a fault was detected, and an engineer repaired it. Its first version keeps a mode string and checks it in every method:

```python
from abc import ABC, abstractmethod
from dataclasses import dataclass

class BarrierV1:
    def __init__(self) -> None:
        self.mode = "closed"
        self.log: list[str] = []

    def paid(self) -> None:
        if self.mode == "closed":
            self.mode = "open"
            self.log.append("lift")
        elif self.mode == "open":
            self.log.append("already open")
        elif self.mode == "broken":
            self.log.append("refund: barrier broken")

    def car_passed(self) -> None:
        if self.mode == "open":
            self.mode = "closed"
            self.log.append("lower")

    def fault(self) -> None:
        if self.mode != "broken":
            self.mode = "broken"
            self.log.append("call engineer")

    def repaired(self) -> None:
        if self.mode == "broken":
            self.mode = "closed"
            self.log.append("back in service")

b = BarrierV1()
b.paid(); b.car_passed(); b.fault(); b.paid(); b.repaired()
assert b.log == ["lift", "lower", "call engineer", "refund: barrier broken", "back in service"]
```

Three modes and four events. It works, and it is readable. Keep it this way while it stays this size.

## The change request: hold it open for an ambulance

> "Attendants need a hold button. While held, the barrier stays up: payments are not needed, cars passing don't lower it. A release button lowers it again. And a fault while held must keep the arm up, for safety."

:::think
Count the places you would edit in `BarrierV1`. How many methods grow a new `elif`? Where would you look to answer "what does the barrier do while held?"
:::

## The obvious fix, and why it hurts

Add `"held"` to the mode strings and an `elif self.mode == "held"` to every method, plus `hold()` and `release()`, each with its own `if` chain. Count the cost:

- **Every** existing method is edited, including `fault()`, which now needs a special case for "held".
- The rules for "held" end up spread across six methods. To answer "what does a held barrier do?", you read all six.
- A missed branch fails silently. If you forget the `elif` in `car_passed`, a held barrier quietly does nothing, which looks right until the day it should have done something.
- The next mode ("night mode: monthly-pass holders only") edits all six methods again.

The problem: the code is organised **by event**, but the changes arrive **by mode**.

## State: the idea

**State: when an object's behaviour depends on its mode, and the mode changes as it works, give each mode its own class with the same methods. The object holds its current mode and passes every call to it. Each mode decides which mode comes next.**

A real-world picture: one button on a game controller. On land it jumps, in water it swims, and during a cut-scene it does nothing. The button did not change; the mode did, and the game moves you from mode to mode as you play.

Three words you will hear:

- **Context**: the object the outside world talks to. Here, `Barrier`.
- **State**: the interface every mode offers, one method per event. Here, `BarrierState`.
- **Concrete state**: one mode. Here, `Closed`, `Open`, `OutOfOrder` and `HeldOpen`.

## State: the refactor, step by step

**Step 1: one class per mode, with a method for every event.** A base class gives the default for events a mode ignores, so each mode only writes what it cares about.

**Step 2: each method returns the next mode.** A mode that doesn't change returns itself.

**Step 3: the context only passes calls on** and stores whatever mode comes back.

```python
class Barrier:
    def __init__(self) -> None:
        self.state: BarrierState = Closed()
        self.log: list[str] = []

    # step 3: the context decides nothing; it passes each event to its mode
    def paid(self) -> None:
        self.state = self.state.paid(self)
    def car_passed(self) -> None:
        self.state = self.state.car_passed(self)
    def fault(self) -> None:
        self.state = self.state.fault(self)
    def repaired(self) -> None:
        self.state = self.state.repaired(self)
    def hold(self) -> None:
        self.state = self.state.hold(self)
    def release(self) -> None:
        self.state = self.state.release(self)

class BarrierState:
    """Step 1: defaults shared by every mode. Step 2: each method returns the next mode."""
    def paid(self, b: Barrier) -> "BarrierState":
        return self                                  # most modes ignore most events
    def car_passed(self, b: Barrier) -> "BarrierState":
        return self
    def fault(self, b: Barrier) -> "BarrierState":
        b.log.append("call engineer")
        return OutOfOrder()
    def repaired(self, b: Barrier) -> "BarrierState":
        return self
    def hold(self, b: Barrier) -> "BarrierState":
        b.log.append("lift and hold")
        return HeldOpen()
    def release(self, b: Barrier) -> "BarrierState":
        return self

class Closed(BarrierState):
    def paid(self, b: Barrier) -> BarrierState:
        b.log.append("lift")
        return Open()

class Open(BarrierState):
    def paid(self, b: Barrier) -> BarrierState:
        b.log.append("already open")
        return self
    def car_passed(self, b: Barrier) -> BarrierState:
        b.log.append("lower")
        return Closed()

class OutOfOrder(BarrierState):
    def paid(self, b: Barrier) -> BarrierState:
        b.log.append("refund: barrier broken")
        return self
    def fault(self, b: Barrier) -> BarrierState:
        return self                                  # already broken: don't call twice
    def repaired(self, b: Barrier) -> BarrierState:
        b.log.append("back in service")
        return Closed()
    def hold(self, b: Barrier) -> BarrierState:
        return self                                  # a broken arm can't be held up

class HeldOpen(BarrierState):
    # paid and car_passed: the defaults (do nothing) are exactly right
    def fault(self, b: Barrier) -> BarrierState:
        b.log.append("call engineer, arm stays up")
        return self                                  # safety first: stay held
    def hold(self, b: Barrier) -> BarrierState:
        return self
    def release(self, b: Barrier) -> BarrierState:
        b.log.append("lower")
        return Closed()

gate = Barrier()
gate.paid(); gate.car_passed()                       # a normal exit
gate.hold(); gate.car_passed(); gate.paid(); gate.fault()
assert isinstance(gate.state, HeldOpen)              # still up for the ambulance
gate.release(); gate.fault(); gate.paid(); gate.repaired()
assert gate.log == ["lift", "lower", "lift and hold", "call engineer, arm stays up", "lower",
                    "call engineer", "refund: barrier broken", "back in service"]
assert isinstance(gate.state, Closed)
```

To answer "what does a held barrier do?", read one class: `HeldOpen`. Its comment even says which events it leaves to the defaults.

Step through a payment, a car passing and the hold button:

```scene
barrier-states
```

## State: what it makes cheap, and what it doesn't

Be honest about the trade. A **new mode** is one new class: night mode would be `PassHoldersOnly(BarrierState)` and nothing else changes except the one place that switches into it. A **new event** still touches the base class and the context once, because every mode must have an answer for it. With a default in the base class, though, only the modes that care need their own code. That is why `hold` and `release` cost two lines in `Barrier`, two defaults in `BarrierState`, and code only in the three modes that react.

## A different kind of change: two reports that drift

At midnight CityPark sends the owner a revenue report as plain text, and finance gets the same numbers as CSV for their spreadsheet. Two people wrote the two functions:

```python
@dataclass
class Stay:
    plate: str
    fee: int
    paid: bool

def text_report(stays: list[Stay]) -> str:
    lines, total = ["CityPark daily revenue"], 0
    for s in stays:
        if s.paid:
            lines.append(f"{s.plate:<10}{s.fee:>6}")
            total += s.fee
    lines.append(f"{'TOTAL':<10}{total:>6}")
    return "\n".join(lines)

def csv_report(stays: list[Stay]) -> str:
    rows, total = ["plate,fee"], 0
    for s in stays:
        rows.append(f"{s.plate},{s.fee}")            # forgot to skip unpaid stays
        total += s.fee
    rows.append(f"total,{total}")
    return "\n".join(rows)

day = [Stay("KA01-0042", 180, True), Stay("KA05-1111", 100, False), Stay("STAFF-07", 0, True),
       Stay("KA03-9090", 150, True)]
assert text_report(day).endswith("330") and csv_report(day).endswith("430")   # the owner and finance disagree
```

They have already drifted: the CSV counts an unpaid stay. Now two more requests arrive: "leave staff cars out of both reports", and "the owner wants a third version as a Markdown table for the team chat".

:::think
Look at the two functions side by side. Which lines are the same idea in both, and which lines are truly different? Where should the staff rule live so that it can never drift again?
:::

## The obvious fix, and why it hurts

Add the staff check to both functions and copy one of them to make a Markdown version. Now the rules "only paid stays" and "no staff cars" live in three places. The next rule ("leave out stays under 15 minutes") edits three places again. And this design has already drifted once, which is the strongest evidence that it will drift again.

The rules about **which stays count** and **how the total is computed** are the same everywhere. Only the **formatting** of the header, each row and the footer differs.

## Template Method: the idea

**Template Method: write the fixed steps once, in one method of a base class. Leave the steps that vary as small methods that subclasses fill in. The base class calls them in its own order; subclasses never change the order.**

A real-world picture: a printed bank deposit slip. The bank decides the boxes and their order: date, account number, amount, signature. Every customer fills in the boxes differently, but nobody gets to reorder the form.

Three words you will hear:

- **Template method**: the method holding the fixed steps. Here, `render`.
- **Hook** (or primitive operation): a step a subclass fills in. Here, `header`, `row` and `footer`.
- **The Hollywood principle**: "don't call us, we'll call you". Subclasses don't call the steps; the base class calls them.

## Template Method: the refactor, step by step

**Step 1: mark what is the same and what differs.** Choosing the stays and summing them is the same everywhere; three bits of formatting differ.

**Step 2: write the same part once, as the template method,** calling a method for each part that differs.

**Step 3: each format becomes a small subclass** that fills in only those methods.

```python
class DailyReport(ABC):
    def render(self, stays: list[Stay]) -> str:              # the template method: written once
        counted = [s for s in stays if s.paid and not s.plate.startswith("STAFF") and self.include(s)]
        total = sum(s.fee for s in counted)
        return "\n".join([self.header(), *(self.row(s) for s in counted), self.footer(total)])

    def include(self, stay: Stay) -> bool:                   # an optional hook, with a default
        return True

    @abstractmethod
    def header(self) -> str: ...
    @abstractmethod
    def row(self, stay: Stay) -> str: ...
    @abstractmethod
    def footer(self, total: int) -> str: ...

class TextReport(DailyReport):
    def header(self) -> str:
        return "CityPark daily revenue"
    def row(self, stay: Stay) -> str:
        return f"{stay.plate:<10}{stay.fee:>6}"
    def footer(self, total: int) -> str:
        return f"{'TOTAL':<10}{total:>6}"

class CsvReport(DailyReport):
    def header(self) -> str:
        return "plate,fee"
    def row(self, stay: Stay) -> str:
        return f"{stay.plate},{stay.fee}"
    def footer(self, total: int) -> str:
        return f"total,{total}"

assert TextReport().render(day).endswith("330") and CsvReport().render(day).endswith("total,330")
assert "STAFF" not in CsvReport().render(day)
```

The rule about which stays count now exists once. The two reports can no longer disagree.

## Template Method: prove it with the Markdown table

The owner's Markdown version is one new class with three short methods. `render` is not edited:

```python
class MarkdownReport(DailyReport):
    def header(self) -> str:
        return "| plate | fee |\n| --- | ---: |"
    def row(self, stay: Stay) -> str:
        return f"| {stay.plate} | {stay.fee} |"
    def footer(self, total: int) -> str:
        return f"| **total** | **{total}** |"

assert MarkdownReport().render(day).splitlines() == [
    "| plate | fee |", "| --- | ---: |", "| KA01-0042 | 180 |", "| KA03-9090 | 150 |", "| **total** | **330** |"]
```

And when "leave out stays under 15 minutes" arrives, it is one line in `render`, and all three reports obey it.

## Strategy, State and Template Method side by side

All three let one part of the behaviour vary. They differ in **who chooses** and **how the varying part is plugged in**:

| | Strategy (week 3) | State | Template Method |
| --- | --- | --- | --- |
| What varies | one rule or algorithm | everything the object does, by mode | some steps inside a fixed sequence |
| Plugged in by | composition: the object holds one | composition: the object holds its current mode | inheritance: a subclass fills in steps |
| Who chooses | the caller, from outside | the modes themselves, as events arrive | whoever creates the subclass |
| Changes while running? | only if someone swaps it | yes, all the time | no |
| CityPark example | `Checkout` holds a `PricingRule` | `Barrier` holds `Closed`, `Open`... | `DailyReport.render` with three formats |

:::qa
? Template Method uses inheritance. Didn't we learn to prefer composition?
We did, and this is the case where inheritance is fine: a small fixed skeleton, a few tiny steps, one level of subclasses. If the steps grow, or you want to mix formats (CSV rows with a text header), switch to Strategy: pass a formatter object into one `Report` class. In Python you can even pass three functions.
? Should a state object be created on every change, or shared?
These modes hold no data of their own, so one shared instance of each would do. Creating a new one is simpler to read and costs almost nothing. If a mode needs its own data (how long it has been held, for example), a new object per change is the right choice anyway.
? Should the modes decide the next mode, or the context?
In this lesson the modes decide, which keeps each mode's rules in one class. The alternative is a transition table in the context: a dictionary from (mode, event) to next mode. A table is great when modes have no behaviour beyond "go to the next mode". When each mode also does things (log, refund, call an engineer), classes are clearer.
? Is a state machine with an enum and a dictionary wrong, then?
No. For pure transitions (an order goes PLACED, PAID, SHIPPED, DELIVERED), an enum and a table of allowed moves is often the best answer. Reach for State classes when the **behaviour** per mode grows, as it did here.
? Can a hook have a default?
Yes: `include` above returns `True` unless a subclass says otherwise. Hooks with defaults are optional; abstract hooks are required. Python's `@abstractmethod` stops anyone creating a report that forgot one.
:::

## When not to use them

**State:** two or three modes and two or three events, unlikely to grow? Keep the `if` on a mode field, as `BarrierV1` did. Switch when the change requests arrive by mode. **Template Method:** if only one step differs, pass that step in as a function or a strategy instead of creating a class hierarchy. If subclasses need to change the order of the steps, the skeleton is not really fixed, and this pattern is the wrong fit.

:::exercise A bikes-only report
The bike-stand team wants the text report, but only for bike plates (they start with "BK"). Write it without editing `DailyReport` or `TextReport`.
--- starter python
```python
class BikeTextReport(TextReport):
    ...   # your code
```
--- examples
```python
def test_only_bikes():
    """Only bike plates appear, with their total"""
    bikes = day + [Stay("BK22-0001", 20, True), Stay("BK22-0002", 20, False)]
    assert BikeTextReport().render(bikes).splitlines()[1:] == [f"{'BK22-0001':<10}{20:>6}", f"{'TOTAL':<10}{20:>6}"]
```
--- tests
```python
def test_same_header_as_the_text_report():
    """The header is the text report's header"""
    assert BikeTextReport().render(day).splitlines()[0] == TextReport().render(day).splitlines()[0]

def test_no_bikes_means_a_zero_total():
    """With no bike stays the report is the header and a zero total"""
    assert BikeTextReport().render(day).splitlines()[1:] == [f"{'TOTAL':<10}{0:>6}"]

def test_unpaid_bikes_stay_out():
    """An unpaid bike stay is not counted"""
    out = BikeTextReport().render([Stay("BK1", 30, False), Stay("BK2", 40, True)])
    assert "BK1" not in out and out.endswith(f"{40:>6}")

def test_the_text_report_is_unchanged():
    """The normal text report still shows every paid car"""
    assert TextReport().render(day).endswith("330")
```
--- checks
implements BikeTextReport TextReport
has-method BikeTextReport include
unchanged DailyReport
unchanged TextReport
--- hint
Which hook already exists for "should this stay count"? Override only that.
--- answer
```python
class BikeTextReport(TextReport):
    def include(self, stay: Stay) -> bool:
        return stay.plate.startswith("BK")

bikes = day + [Stay("BK22-0001", 20, True), Stay("BK22-0002", 20, False)]
assert BikeTextReport().render(bikes).splitlines()[1:] == [f"{'BK22-0001':<10}{20:>6}", f"{'TOTAL':<10}{20:>6}"]
```

The skeleton still applies its own rules first (paid only, no staff), then your hook.
:::

:::exercise A new domain: a traffic light
A traffic light goes red, then green, then yellow, then red again on each `tick()`. An `emergency()` from any colour switches it to flashing red, where `tick()` does nothing; `clear()` returns it to red. Write it with State.

The tests read `light.state.name`: "red", "green", "yellow" or "flashing red".
--- starter python
```python
class Light:
    def __init__(self) -> None:
        self.state = ...   # your code
    def tick(self) -> None:
        ...
    def emergency(self) -> None:
        ...
    def clear(self) -> None:
        ...
```
--- examples
```python
def test_the_cycle():
    """Red, then green, yellow and red again on each tick"""
    light, seen = Light(), []
    for _ in range(3):
        light.tick()
        seen.append(light.state.name)
    assert seen == ["green", "yellow", "red"]
```
--- tests
```python
def test_starts_red():
    """A new light is red"""
    assert Light().state.name == "red"

def test_emergency_from_any_colour():
    """Emergency from green or yellow turns it flashing red"""
    for ticks in (1, 2):
        light = Light()
        for _ in range(ticks):
            light.tick()
        light.emergency()
        assert light.state.name == "flashing red"

def test_tick_does_nothing_while_flashing():
    """Ticks do nothing while flashing red"""
    light = Light()
    light.emergency()
    light.tick()
    light.tick()
    assert light.state.name == "flashing red"

def test_clear_returns_to_red():
    """Clear returns a flashing light to red; clear on a normal colour changes nothing"""
    light = Light()
    light.tick()
    light.clear()
    assert light.state.name == "green"
    light.emergency()
    light.clear()
    assert light.state.name == "red"
```
--- checks
no-if Light
no-type-check Light
--- hint
Put `emergency` in the base class once, since every colour reacts the same way. Only `FlashingRed` needs its own `clear`.
--- answer
```python
class Colour:
    name = ""
    def tick(self) -> "Colour":
        return self
    def emergency(self) -> "Colour":
        return FlashingRed()
    def clear(self) -> "Colour":
        return self

class Red(Colour):
    name = "red"
    def tick(self) -> Colour:
        return Green()

class Green(Colour):
    name = "green"
    def tick(self) -> Colour:
        return Yellow()

class Yellow(Colour):
    name = "yellow"
    def tick(self) -> Colour:
        return Red()

class FlashingRed(Colour):
    name = "flashing red"
    def clear(self) -> Colour:
        return Red()

class Light:
    def __init__(self) -> None:
        self.state: Colour = Red()
    def tick(self) -> None:
        self.state = self.state.tick()
    def emergency(self) -> None:
        self.state = self.state.emergency()
    def clear(self) -> None:
        self.state = self.state.clear()

light, seen = Light(), []
for _ in range(4):
    light.tick()
    seen.append(light.state.name)
light.emergency(); light.tick()
seen.append(light.state.name)
light.clear()
assert seen == ["green", "yellow", "red", "green", "flashing red"] and light.state.name == "red"
```

These modes need nothing from the light, so their methods take no `Light` argument. The barrier's modes took one because they write to its log.
:::

## Your design toolbox

Added in this lesson:

- When change requests arrive **by mode**, organise the code by mode: one class per mode, and the context only delegates (State).
- When several versions repeat the same steps, write the steps once and let each version fill in only what differs (Template Method).
- Strategy, State and Template Method all vary one part. Choose by who picks the part and whether it changes while running.

## Interview notes

### State: behaviour depends on the mode

When the same call means different things in different modes, give each mode a class, and let a state decide the next state. The context object just delegates. A media player:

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

With two modes and two calls, an `if` is fine. Reach for State when modes or calls grow and the `if` chains repeat in every method. For pure transitions with no per-mode behaviour, an enum and a transition table is simpler. Seen in: vending machine, ATM, elevator, order lifecycle, traffic light.

### Template Method: fixed steps, variable details

The base class's method owns the order of steps and calls abstract (or defaulted) hooks; subclasses fill in hooks only.

```python
class Exporter(ABC):
    def export(self, rows: list[dict]) -> str:
        kept = [r for r in rows if self.keep(r)]
        return self.begin() + "".join(self.line(r) for r in kept) + self.end()
    def keep(self, row: dict) -> bool:             # optional hook
        return True
    @abstractmethod
    def begin(self) -> str: ...
    @abstractmethod
    def line(self, row: dict) -> str: ...
    def end(self) -> str:
        return ""

class CsvExporter(Exporter):
    def begin(self) -> str:
        return "id,amount\n"
    def line(self, row: dict) -> str:
        return f"{row['id']},{row['amount']}\n"

assert CsvExporter().export([{"id": 1, "amount": 5}]) == "id,amount\n1,5\n"
```

Points to say out loud: inheritance is fine here because the skeleton is small and fixed; if steps must be mixed, use Strategy instead; Python lets you pass functions for the varying steps.

### Strategy versus State versus Template Method

Strategy: caller picks one rule, held by composition, stays until swapped. State: modes pick the next mode as events arrive, held by composition, changes constantly. Template Method: subclass fills in steps of a fixed skeleton, by inheritance, fixed when the object is created.

### Drills (do them in your repo under lld/patterns/)

- Add night mode to the barrier: only monthly-pass holders (a `paid(pass_holder=True)` event) lift it.
- Rewrite the reports with Strategy (one `Report` class holding a formatter) and compare the two.
- Model an order's lifecycle with an enum and a transition table, and say why State classes would be overkill there.

### In the interview

Say what varies and how ("behaviour changes by mode" or "the steps are fixed, the details differ") before naming a pattern. Expect "how is this different from Strategy?" and answer with who chooses.
