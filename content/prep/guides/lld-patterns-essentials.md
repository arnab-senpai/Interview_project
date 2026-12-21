---
id: lld-patterns-essentials
title: "LLD patterns in one sitting: the six you will reach for"
track: lld
kind: chapter
minutes: 45
summary: "For short plans. Factory, Builder, Singleton (and why to avoid it), Decorator, Adapter and State, plus the one lock every booking question needs, each shown on CityPark in a few lines. Enough to name the right pattern in an LLD round; the full lessons stay in the Library."
sources:
  - { title: "Gamma, Helm, Johnson, Vlissides, Design Patterns (1994)" }
  - { title: "Eric Freeman and Elisabeth Robson, Head First Design Patterns (2nd ed., O'Reilly, 2020)" }
  - { title: "Python docs, threading.Lock", url: "https://docs.python.org/3/library/threading.html#lock-objects" }
  - { title: "Brandon Rhodes, Python Design Patterns", url: "https://python-patterns.guide/" }
lastVerified: 2026-12-21
---

## Before you start

Your plan is short, so it keeps the lessons that matter most: OOP, interfaces and composition, SOLID, Strategy and Observer, and the parking lot, vending machine and LRU problems. This page covers the other patterns an interviewer expects you to **recognise and name**, in one sitting. Each one gets the same three things: the smell that calls for it, the smallest CityPark code that shows it, and the one line to say in an interview.

You do not need to memorise class diagrams. In an LLD round, a pattern earns its place only when you can say which change request it makes cheap.

## The map: what each pattern answers

| You hear... | Reach for | What it buys |
|---|---|---|
| "Create the right kind of X from a string or a config" | Factory | One place knows the concrete classes |
| "X has many optional settings" | Builder | Readable construction, checked once |
| "There must be exactly one X" | Usually not Singleton: pass one instance in | Testable code |
| "Add logging, caching or retries without editing X" | Decorator | Behaviour stacked from outside |
| "Our code expects A, the vendor gives B" | Adapter | The vendor's shape stays at the edge |
| "X behaves differently in each status" | State | No `if status ==` in every method |
| "Two people grab the same seat or spot" | A lock around check-then-act | No double booking |

:::think
Before reading on: CityPark's gate must take a payment through either a card terminal or a UPI app, chosen in the config file. Which two rows of the table might you use, and why?
:::

## Factory: one place that knows the concrete classes

**Smell:** `if kind == "bike": Bike() elif kind == "car": Car()` copied into the gate, the app and the reports.

```python
from dataclasses import dataclass
from typing import Protocol


class Vehicle(Protocol):
    plate: str
    def size(self) -> int: ...


@dataclass
class Bike:
    plate: str
    def size(self) -> int:
        return 1


@dataclass
class Car:
    plate: str
    def size(self) -> int:
        return 2


VEHICLES: dict[str, type] = {"bike": Bike, "car": Car}


def make_vehicle(kind: str, plate: str) -> Vehicle:
    try:
        return VEHICLES[kind](plate)
    except KeyError:
        raise ValueError(f"unknown vehicle kind: {kind}") from None


assert make_vehicle("car", "KA01").size() == 2
```

Adding a truck is one class and one line in `VEHICLES`. **Say:** "A small factory keeps the mapping from kind to class in one place, so adding a vehicle type doesn't touch the gate."

## Builder: many optional settings, checked once

**Smell:** a constructor with eight parameters, half of them optional, and callers passing `None, None, True`.

```python
@dataclass(frozen=True)
class Lot:
    name: str
    floors: int
    ev_chargers: int
    open_24h: bool


class LotBuilder:
    def __init__(self, name: str) -> None:
        self._name, self._floors, self._ev, self._open = name, 1, 0, False

    def floors(self, n: int) -> "LotBuilder":
        self._floors = n
        return self

    def ev_chargers(self, n: int) -> "LotBuilder":
        self._ev = n
        return self

    def open_24h(self) -> "LotBuilder":
        self._open = True
        return self

    def build(self) -> Lot:
        if self._ev > self._floors * 20:
            raise ValueError("more chargers than spots")
        return Lot(self._name, self._floors, self._ev, self._open)


lot = LotBuilder("MG Road").floors(3).ev_chargers(6).open_24h().build()
assert lot.floors == 3 and lot.open_24h
```

In Python, keyword arguments with defaults often do the same job. Use a builder when construction has steps or needs a check across fields. **Say:** "Builder gives readable construction and validates the whole object once, at `build()`."

## Singleton: know it, then avoid it

**Smell:** "there is only one pricing config". The classic Singleton hides a global behind a class, which makes tests share state. The better answer is to **create one instance at start-up and pass it in** (dependency injection). A module-level object is Python's natural "one of".

```python
class Clock:
    def now_hour(self) -> int:
        return 9


class FixedClock(Clock):
    def __init__(self, hour: int) -> None:
        self.hour = hour

    def now_hour(self) -> int:
        return self.hour


class Gate:
    def __init__(self, clock: Clock) -> None:   # passed in, not fetched from a global
        self.clock = clock

    def is_night(self) -> bool:
        return not 6 <= self.clock.now_hour() < 22


assert Gate(FixedClock(23)).is_night() and not Gate(FixedClock(10)).is_night()
```

**Say:** "I'd create one instance at start-up and inject it, rather than a Singleton, so tests can swap it."

## Decorator: add behaviour from outside

**Smell:** "log every fee calculation" or "cache the rate lookup", without editing the pricing class. A decorator wraps an object with the **same interface** and adds one thing.

```python
class PricingRule(Protocol):
    def fee(self, vehicle: str, hours: int) -> int: ...


class HourlyRate:
    RATES = {"bike": 20, "car": 50}

    def fee(self, vehicle: str, hours: int) -> int:
        return self.RATES[vehicle] * hours


class LoggedRule:
    def __init__(self, inner: PricingRule, log: list[str]) -> None:
        self.inner, self.log = inner, log

    def fee(self, vehicle: str, hours: int) -> int:
        amount = self.inner.fee(vehicle, hours)
        self.log.append(f"{vehicle} {hours}h -> {amount}")
        return amount


class CappedRule:
    def __init__(self, inner: PricingRule, cap: int) -> None:
        self.inner, self.cap = inner, cap

    def fee(self, vehicle: str, hours: int) -> int:
        return min(self.cap, self.inner.fee(vehicle, hours))


log: list[str] = []
rule = LoggedRule(CappedRule(HourlyRate(), cap=300), log)
assert rule.fee("car", 10) == 300 and log == ["car 10h -> 300"]
```

Decorators stack: cap, then log. **Say:** "Decorator adds behaviour without touching the class, and each wrapper does one job."

## Adapter: keep the vendor's shape at the edge

**Smell:** the new payment vendor's SDK has `make_txn(amount_rupees: float, ref: str) -> dict`, and your code expects `charge(paise: int) -> bool`.

```python
class PaymentGateway(Protocol):
    def charge(self, paise: int) -> bool: ...


class VendorSdk:                       # their code: we cannot change it
    def make_txn(self, amount_rupees: float, ref: str) -> dict:
        return {"status": "OK", "ref": ref, "amount": amount_rupees}


class VendorAdapter:
    def __init__(self, sdk: VendorSdk) -> None:
        self.sdk, self.count = sdk, 0

    def charge(self, paise: int) -> bool:
        self.count += 1
        reply = self.sdk.make_txn(paise / 100, ref=f"citypark-{self.count}")
        return reply["status"] == "OK"


gateway: PaymentGateway = VendorAdapter(VendorSdk())
assert gateway.charge(15000)
```

That answers the question from the start: the config picks **which** gateway to build (a factory), and each vendor sits behind the same interface through an **adapter**. **Say:** "An adapter translates their API into our interface, so swapping vendors is one new class."

## State: when behaviour depends on the status

**Smell:** every method of a ticket starts with `if self.status == "active": ... elif self.status == "paid": ...`. Move each status into its own class; the object asks its current state what to do, and the state picks the next one.

```python
class TicketState(Protocol):
    def pay(self, t: "Ticket") -> None: ...
    def exit(self, t: "Ticket") -> None: ...


class Active:
    def pay(self, t: "Ticket") -> None:
        t.state = Paid()

    def exit(self, t: "Ticket") -> None:
        raise ValueError("pay before you leave")


class Paid:
    def pay(self, t: "Ticket") -> None:
        raise ValueError("already paid")

    def exit(self, t: "Ticket") -> None:
        t.state = Closed()


class Closed:
    def pay(self, t: "Ticket") -> None:
        raise ValueError("ticket closed")

    def exit(self, t: "Ticket") -> None:
        raise ValueError("ticket closed")


class Ticket:
    def __init__(self) -> None:
        self.state: TicketState = Active()

    def pay(self) -> None:
        self.state.pay(self)

    def exit(self) -> None:
        self.state.exit(self)


t = Ticket()
t.pay()
t.exit()
assert isinstance(t.state, Closed)
```

For two or three statuses, an enum plus a transition table is often clearer; State pays off when each status has real behaviour. The vending machine problem in your plan uses the same idea. **Say:** "Each status is a class, so invalid moves are refused in one place and a new status doesn't touch the others."

## The lock: two drivers, one spot

Any booking question (spots, seats, rooms) has a **check-then-act**: "is it free?" then "take it". Two threads can both see "free" before either takes it. Hold one lock around both steps.

```python
import threading


class Spots:
    def __init__(self, n: int) -> None:
        self.free = set(range(n))
        self.lock = threading.Lock()

    def take(self) -> int | None:
        with self.lock:                    # check and act as one step
            if not self.free:
                return None
            return self.free.pop()


spots = Spots(50)
got: list[int] = []
got_lock = threading.Lock()


def driver() -> None:
    s = spots.take()
    if s is not None:
        with got_lock:
            got.append(s)


threads = [threading.Thread(target=driver) for _ in range(80)]
for th in threads:
    th.start()
for th in threads:
    th.join()
assert len(got) == 50 and len(set(got)) == 50   # every spot taken once, never twice
```

In a database the same idea is a conditional update (`UPDATE spot SET taken_by = ? WHERE id = ? AND taken_by IS NULL`) or a unique constraint. **Say:** "The race is check-then-act; I make it atomic with a lock in memory, or a conditional update in the database."

:::qa
? Which of these come up most in LLD rounds?
Strategy and Observer (already in your plan), then State, Factory and Decorator. Builder and Adapter come up as one-liners. Singleton comes up mostly so you can say why you'd avoid it.
? How do I tell Decorator from Adapter?
A decorator keeps the same interface and adds behaviour. An adapter changes the interface and adds nothing.
? How do I tell State from Strategy?
Same shape on a diagram. A strategy is picked from outside and stays put; a state object chooses the next state itself as part of its work.
? Do I need Java for the concurrency part?
No. Python's `threading.Lock` shows the idea. If the role is Java-heavy, the full concurrency lesson in the Library shows `ReentrantLock` and `ConcurrentHashMap` beside the Python version.
:::

## Where to go deeper

These are the short versions. If your timeline grows, or a company is known for LLD-heavy rounds, the full lessons are in the Library: creational patterns, wrapper patterns, state and template method, command and composite, and concurrency.

## Interview notes

- Name a pattern only with the change it makes cheap: "a pricing strategy, so weekend rates are one new class".
- **Factory**: kind to class in one place. **Builder**: many optional fields, validated at `build()`. **Singleton**: prefer one instance injected at start-up.
- **Decorator**: same interface, adds behaviour, stacks. **Adapter**: converts their interface to ours.
- **State**: each status a class; invalid transitions fail in one place.
- **Booking races**: check-then-act must be atomic: a lock, a conditional update, or a unique constraint.
