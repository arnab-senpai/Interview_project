---
id: lld-parking-lot
title: "LLD problem: parking lot"
track: lld
kind: problem
format: lesson
minutes: 90
summary: "The most asked LLD problem, built from CityPark's week 1 code: spot sizes and vehicle types, tickets, a pricing Strategy, an allocation Strategy, display boards as Observers, and one lock so two gates never hand out the same spot."
sources:
  - { title: "Gamma, Helm, Johnson, Vlissides, Design Patterns (1994), Strategy and Observer" }
  - { title: "Python docs, threading.Lock", url: "https://docs.python.org/3/library/threading.html#lock-objects" }
  - { title: "Python docs, datetime", url: "https://docs.python.org/3/library/datetime.html" }
lastVerified: 2026-12-09
---

## The ask, and try it first

> "Design a multi-floor parking lot."

This is the most asked LLD problem, and you have been building it for three weeks: CityPark's spots and vehicles (week 1), its exit desk (week 2), its pricing rules and display boards (this week). Today you put it together the way a real round would. Give it 75 minutes on your own with the seven-step template first, then read this walkthrough and compare.

## Step 1: requirements, as a conversation

- **You:** What vehicles, and what spot sizes?
- **Interviewer:** Motorcycles, cars, trucks. Small, compact and large spots.
- **You:** Which vehicle fits which spot?
- **Interviewer:** A motorcycle fits any spot, a car compact or large, a truck only large.
- **You:** If a car could take a compact or a large spot, which should it get?
- **Interviewer:** You tell me.
- **You:** The smallest that fits, so large spots stay free for trucks. And the nearest floor first?
- **Interviewer:** Fine. That rule might change, though.
- **You:** How does the driver pay?
- **Interviewer:** Per started hour by vehicle type. Weekend and night rates are coming.
- **You:** Anything shown to drivers?
- **Interviewer:** Each floor has a board with free spots by size.
- **You:** How many entry gates?
- **Interviewer:** Two, running at the same time.
- **You:** Payments, reservations, EV charging?
- **Interviewer:** Out of scope for now. Tell me how you would add them.

Agreed, written at the top of the file:

- Vehicle types: motorcycle, car, truck. Spot sizes: small, compact, large. Motorcycle fits any, car fits compact or large, truck needs large. Use the smallest spot that fits, nearest floor first; this rule may change.
- Several floors, each with a display board showing free spots by size.
- Entry issues a ticket with the spot and entry time. Exit takes the ticket, computes the fee, frees the spot.
- Pricing per started hour by vehicle type; it will change.
- Two entry gates at once: two cars must never get the same spot.
- Out of scope: payments, reservations, EV charging. Mention them as extensions.

Three answers hint at change ("might change", "rates are coming", "show on boards") and one at concurrency ("two gates"). Those four are where your design will need its seams.

## Steps 2 to 4: nouns to classes

| Noun | Becomes | Why |
| --- | --- | --- |
| vehicle type, spot size | enums `VehicleType`, `SpotSize`, and a "fits" table | fixed sets of values |
| spot | class `Spot` (id, floor, size, plate or none) | guards "one vehicle" |
| floor | a list of spots | no behaviour beyond holding spots |
| ticket | class `Ticket` (id, plate, vehicle, spot, entry, exit, fee) | ties a stay together |
| parking lot | class `ParkingLot` | issues tickets, holds the rules and the listeners |
| "which spot" rule | interface `AllocationStrategy` | stated to change |
| price | interface `PricingStrategy` | stated to change |
| display board | class `DisplayBoard`, an observer | reacts to spot changes |
| gate | not a class | an actor calling `enter`; its concurrency is a lock |

```text
ParkingLot 1 *--- 1..* Floor 1 *--- 1..* Spot
ParkingLot ---> AllocationStrategy, PricingStrategy   (Strategy)
ParkingLot ---> SpotListener *  <|.. DisplayBoard      (Observer)
ParkingLot 1 --- * Ticket ---> 1 Spot
```

Notice "floor" did not become a class. It has no rules of its own; a list of spots is enough. If floors later get their own behaviour (closed for cleaning), promote it then.

## Version 1: week 1's CityPark, on several floors

Start from what works. Week 1 ended with a `CityPark` class: spots that guard their own plate, vehicles that know their size, `enter` and `exit`. The first version here is the same idea with floors and the fits table: a loop over floors and sizes, take the first free spot. It works for one gate, a fixed price and no boards.

Then the follow-ups arrive, and each one adds a seam you already know.

## The change requests shape the design

**"The allocation rule might change."** Nearest-floor-first today; spreading cars across floors tomorrow. The loop that picks a spot moves behind `AllocationStrategy.pick(floors, vehicle)`, with `NearestFirst` as the first implementation. The lot calls whichever it holds. That is this week's Strategy.

**"Weekend and night rates are coming."** Same move for the fee: `PricingStrategy.fee(ticket, exited)`, with `HourlyPricing` first and `WeekendPricing` as the second. The lot never contains an `if weekend`.

**"Boards show free spots by size."** The lot announces "this spot changed" to a list of `SpotListener`s; each `DisplayBoard` keeps its own counts. An app or analytics feed joins the list later without touching the lot. That is Observer.

**"Two gates run at the same time."** This is the one that bites, so it gets its own section.

## The race between two gates

Finding a spot and taking it are two steps: look for a free spot, then write the plate into it. If two gates run those steps at the same time, both can see the same spot free before either takes it.

Here is that interleaving, slowed down so it happens every time. Each gate finds, then (after the other has also found) takes:

```python
class RaceSpot:
    def __init__(self, spot_id: str) -> None:
        self.spot_id, self.plate = spot_id, None

def find_free(spots: list[RaceSpot]) -> RaceSpot | None:
    return next((s for s in spots if s.plate is None), None)

spots = [RaceSpot("0-C1")]                    # one compact spot left
north_sees = find_free(spots)                 # north gate: "0-C1 is free"
south_sees = find_free(spots)                 # south gate, a moment later: "0-C1 is free"
north_sees.plate = "KA-01"                    # north takes it
south_sees.plate = "KA-02"                    # south takes it too, overwriting KA-01
assert north_sees is south_sees and spots[0].plate == "KA-02"   # two tickets, one spot, KA-01 lost
```

:::think
Before reading on: which two lines must never be separated by another gate's work? What is the smallest change that guarantees it?
:::

The check ("is it free?") and the action ("take it") must happen as one step that no other gate can split. A **lock** does exactly that: only one thread at a time can hold it, so the second gate waits until the first has found **and** taken. The second gate then finds the next free spot, or none.

Step through the race, then the same two gates with a lock.

```scene
parking-race
```

In the reference code, `ParkingLot.enter` does `with self._lock:` around find-and-take. The fee calculation and the board announcements stay **outside** the lock: they touch nothing shared, and holding a lock longer than needed makes every gate wait. In week 5 you will meet the full toolbox (atomics, read-write locks, lock ordering); for this problem one lock is the right answer.

## Step 6: reference code


```python
import itertools
import threading
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum
from typing import Protocol

class VehicleType(Enum):
    MOTORCYCLE = "motorcycle"
    CAR = "car"
    TRUCK = "truck"

class SpotSize(Enum):
    SMALL = 1
    COMPACT = 2
    LARGE = 3

# Smallest first: allocation tries them in this order.
FITS: dict[VehicleType, list[SpotSize]] = {
    VehicleType.MOTORCYCLE: [SpotSize.SMALL, SpotSize.COMPACT, SpotSize.LARGE],
    VehicleType.CAR: [SpotSize.COMPACT, SpotSize.LARGE],
    VehicleType.TRUCK: [SpotSize.LARGE],
}

@dataclass
class Spot:
    id: str
    floor: int
    size: SpotSize
    plate: str | None = None

    @property
    def free(self) -> bool:
        return self.plate is None

@dataclass
class Ticket:
    id: int
    plate: str
    vehicle: VehicleType
    spot: Spot
    entered: datetime
    exited: datetime | None = None
    fee: int | None = None          # rupees

class AllocationStrategy(Protocol):
    def pick(self, floors: list[list[Spot]], vehicle: VehicleType) -> Spot | None: ...

class NearestFirst:
    """Lowest floor first, and on each floor the smallest spot that fits."""
    def pick(self, floors: list[list[Spot]], vehicle: VehicleType) -> Spot | None:
        for spots in floors:
            for size in FITS[vehicle]:
                for spot in spots:
                    if spot.free and spot.size is size:
                        return spot
        return None

class PricingStrategy(Protocol):
    def fee(self, ticket: Ticket, exited: datetime) -> int: ...

class HourlyPricing:
    RATES = {VehicleType.MOTORCYCLE: 20, VehicleType.CAR: 50, VehicleType.TRUCK: 100}

    def fee(self, ticket: Ticket, exited: datetime) -> int:
        minutes = (exited - ticket.entered) / timedelta(minutes=1)
        hours = max(1, -int(-minutes // 60))       # every started hour counts, minimum one
        return hours * self.RATES[ticket.vehicle]

class WeekendPricing(HourlyPricing):
    def fee(self, ticket: Ticket, exited: datetime) -> int:
        base = super().fee(ticket, exited)
        return base * 3 // 2 if ticket.entered.weekday() >= 5 else base

class SpotListener(Protocol):
    def spot_changed(self, spot: Spot) -> None: ...

class DisplayBoard:
    def __init__(self, floor: int, spots: list[Spot]) -> None:
        self.floor = floor
        self.free = {size: sum(1 for s in spots if s.size is size and s.free) for size in SpotSize}

    def spot_changed(self, spot: Spot) -> None:
        if spot.floor == self.floor:
            self.free[spot.size] += 1 if spot.free else -1

class LotFull(Exception):
    pass

class ParkingLot:
    def __init__(self, floors: list[list[Spot]], allocation: AllocationStrategy, pricing: PricingStrategy) -> None:
        self.floors = floors
        self.allocation = allocation
        self.pricing = pricing
        self.listeners: list[SpotListener] = []
        self.active: dict[int, Ticket] = {}
        self._ids = itertools.count(1)
        self._lock = threading.Lock()

    def subscribe(self, listener: SpotListener) -> None:
        self.listeners.append(listener)

    def _announce(self, spot: Spot) -> None:
        for listener in self.listeners:
            listener.spot_changed(spot)

    def enter(self, plate: str, vehicle: VehicleType, now: datetime) -> Ticket:
        with self._lock:                              # find and take must be one step
            if any(t.plate == plate for t in self.active.values()):
                raise ValueError(f"{plate} is already inside")
            spot = self.allocation.pick(self.floors, vehicle)
            if spot is None:
                raise LotFull(f"no spot for a {vehicle.value}")
            spot.plate = plate
            ticket = Ticket(next(self._ids), plate, vehicle, spot, now)
            self.active[ticket.id] = ticket
        self._announce(spot)
        return ticket

    def leave(self, ticket_id: int, now: datetime) -> Ticket:
        with self._lock:
            ticket = self.active.pop(ticket_id, None)
            if ticket is None:
                raise ValueError("unknown or already used ticket")
            ticket.spot.plate = None
        ticket.exited = now
        ticket.fee = self.pricing.fee(ticket, now)
        self._announce(ticket.spot)
        return ticket
```


## Step 6b: tests that prove the rules


```python
def make_lot(pricing: PricingStrategy | None = None) -> tuple[ParkingLot, list[DisplayBoard]]:
    floors = [
        [Spot("0-S1", 0, SpotSize.SMALL), Spot("0-C1", 0, SpotSize.COMPACT), Spot("0-L1", 0, SpotSize.LARGE)],
        [Spot("1-C1", 1, SpotSize.COMPACT), Spot("1-C2", 1, SpotSize.COMPACT)],
    ]
    lot = ParkingLot(floors, NearestFirst(), pricing or HourlyPricing())
    boards = [DisplayBoard(i, spots) for i, spots in enumerate(floors)]
    for b in boards:
        lot.subscribe(b)
    return lot, boards

mon = datetime(2026, 12, 28, 9, 0)            # a Monday
lot, boards = make_lot()

bike = lot.enter("KA01-B", VehicleType.MOTORCYCLE, mon)
car = lot.enter("KA01-C", VehicleType.CAR, mon)
truck = lot.enter("KA01-T", VehicleType.TRUCK, mon)
assert (bike.spot.id, car.spot.id, truck.spot.id) == ("0-S1", "0-C1", "0-L1")   # smallest fit, nearest floor
assert boards[0].free == {SpotSize.SMALL: 0, SpotSize.COMPACT: 0, SpotSize.LARGE: 0}

car2 = lot.enter("KA02-C", VehicleType.CAR, mon)
assert car2.spot.id == "1-C1" and boards[1].free[SpotSize.COMPACT] == 1
try:
    lot.enter("KA03-T", VehicleType.TRUCK, mon)
    raise AssertionError("no large spot is free")
except LotFull:
    pass

out = lot.leave(car.id, mon + timedelta(minutes=61))     # two started hours
assert out.fee == 100 and boards[0].free[SpotSize.COMPACT] == 1
try:
    lot.leave(car.id, mon + timedelta(hours=3))
    raise AssertionError("a ticket must not be used twice")
except ValueError:
    pass
assert lot.leave(bike.id, mon + timedelta(minutes=5)).fee == 20             # minimum one hour

sat = datetime(2027, 1, 2, 10, 0)                         # a Saturday
lot2, _ = make_lot(WeekendPricing())
t = lot2.enter("KA09-C", VehicleType.CAR, sat)
assert lot2.leave(t.id, sat + timedelta(hours=2)).fee == 150                # 2 h x 50, x 1.5

# Two gates at once: 20 cars race for the 4 spots a car fits; exactly 4 get in.
lot3, _ = make_lot()
lot3.enter("BIKE", VehicleType.MOTORCYCLE, mon)           # takes the small spot
got, full = [], []
def arrive(n: int) -> None:
    try:
        got.append(lot3.enter(f"CAR{n}", VehicleType.CAR, mon).spot.id)
    except LotFull:
        full.append(n)
threads = [threading.Thread(target=arrive, args=(n,)) for n in range(20)]
for th in threads:
    th.start()
for th in threads:
    th.join()
# 4 spots fit a car (0-C1, 0-L1, 1-C1, 1-C2); every one is used once, the rest are turned away
assert sorted(got) == ["0-C1", "0-L1", "1-C1", "1-C2"] and len(full) == 16
```


## Mistakes reviewers see

- **A `Vehicle` subclass per type with nothing in it.** An enum and a fits table say the same in three lines. Use classes when types have behaviour.
- **Pricing inside `ParkingLot.leave`.** Then weekend rates edit the lot. Keep it behind `PricingStrategy`.
- **The lock around the whole of `enter` and `leave`, including the board updates.** Correct but slow; lock only find-and-take and free.
- **No lock at all,** or "I'd use a database transaction" without saying what it protects. Name the race first.
- **Floats for money and minutes.** Whole rupees; started hours with an explicit rounding rule, tested.
- **A ticket that can be used twice.** `leave` must refuse an unknown or already used ticket.

:::qa
? Why is `Spot.plate` a public field here, when week 1 made it private?
In week 1 the spot guarded its own rule. Here the lot's lock guards find-and-take for all spots at once, so the lot is the only writer, and the rule lives in `enter`. Both are defensible; say which object owns the rule and why. A private field with `take()` and `release()` methods is also fine.
? Why `Protocol` for the strategies instead of `ABC`?
Either works. `Protocol` lets any object with a `pick` method be a strategy without subclassing; `ABC` fails earlier if a method is missing. Pick one and be consistent.
? Should `DisplayBoard` recount all spots on every change?
It could, but then every change costs a full scan. Adjusting its own counts by one is cheaper, and correct because it starts from the true counts and hears every change.
? Is one lock enough with two floors and two gates?
Yes, for this scale. One lock for the whole lot is simple and obviously correct. If gates waited too long, you could lock per floor, at the cost of a harder "find the nearest spot across floors" step. Say that trade-off; don't build it.
? Why Python here, when concurrency questions in this plan use Java?
The only concurrency point is one lock around find-and-take, and Python's `threading.Lock` expresses it exactly. The test with 20 threads proves it. The Java version maps one to one with `ReentrantLock` and `ConcurrentHashMap`.
:::

:::exercise Spread the load
Write `LeastFullFloor`, an allocation strategy that picks the floor with the most free spots that fit, and the smallest fitting spot on that floor. Show that `ParkingLot` needs no edit.
--- starter python
```python
class LeastFullFloor:
    def pick(self, floors: list[list[Spot]], vehicle: VehicleType) -> Spot | None:
        ...   # your code: the floor with the most free spots that fit, then the smallest fitting spot there
```
--- examples
```python
from datetime import datetime

def test_the_emptier_floor_wins():
    """A car goes to the floor with more free compact spots"""
    floors = [[Spot("0-C1", 0, SpotSize.COMPACT)],
              [Spot("1-C1", 1, SpotSize.COMPACT), Spot("1-C2", 1, SpotSize.COMPACT)]]
    spread = ParkingLot(floors, LeastFullFloor(), HourlyPricing())
    assert spread.enter("KA-11", VehicleType.CAR, datetime(2026, 12, 28, 9)).spot.floor == 1
```
--- tests
```python
def test_only_spots_that_fit_count():
    """Small spots do not count for a car"""
    floors = [[Spot("0-S1", 0, SpotSize.SMALL), Spot("0-S2", 0, SpotSize.SMALL), Spot("0-S3", 0, SpotSize.SMALL)],
              [Spot("1-C1", 1, SpotSize.COMPACT)]]
    assert LeastFullFloor().pick(floors, VehicleType.CAR).id == "1-C1"

def test_smallest_fitting_spot_on_that_floor():
    """On the chosen floor, a car takes the compact spot before the large one"""
    floors = [[Spot("0-L1", 0, SpotSize.LARGE), Spot("0-C1", 0, SpotSize.COMPACT)]]
    assert LeastFullFloor().pick(floors, VehicleType.CAR).id == "0-C1"

def test_taken_spots_do_not_count():
    """Taken spots are not free room"""
    floors = [[Spot("0-C1", 0, SpotSize.COMPACT), Spot("0-C2", 0, SpotSize.COMPACT, plate="X"),
               Spot("0-C3", 0, SpotSize.COMPACT, plate="Y")],
              [Spot("1-C1", 1, SpotSize.COMPACT), Spot("1-C2", 1, SpotSize.COMPACT)]]
    assert LeastFullFloor().pick(floors, VehicleType.CAR).floor == 1

def test_nothing_fits():
    """With no fitting spot anywhere, pick returns None"""
    floors = [[Spot("0-S1", 0, SpotSize.SMALL)], [Spot("1-C1", 1, SpotSize.COMPACT, plate="X")]]
    assert LeastFullFloor().pick(floors, VehicleType.TRUCK) is None
```
--- checks
implements LeastFullFloor AllocationStrategy
unchanged ParkingLot
unchanged NearestFirst
--- hint
For each floor, count free spots that fit the vehicle (sizes from `FITS[vehicle]`). Pick the floor with the highest count, then reuse `NearestFirst().pick([that_floor], vehicle)`.
--- answer
```python
class LeastFullFloor:
    def pick(self, floors: list[list[Spot]], vehicle: VehicleType) -> Spot | None:
        fits = set(FITS[vehicle])
        best = max(floors, key=lambda spots: sum(1 for s in spots if s.free and s.size in fits), default=None)
        return NearestFirst().pick([best], vehicle) if best else None

floors = [[Spot("0-C1", 0, SpotSize.COMPACT)],
          [Spot("1-C1", 1, SpotSize.COMPACT), Spot("1-C2", 1, SpotSize.COMPACT)]]
spread = ParkingLot(floors, LeastFullFloor(), HourlyPricing())
assert spread.enter("KA-11", VehicleType.CAR, mon).spot.floor == 1   # floor 1 has more room
```

`ParkingLot` was not edited: allocation is a part it holds.
:::

:::exercise A lot-wide board
The entrance wants one big board for the whole lot, showing total free spots by size across all floors. Write `LotBoard` as a new listener and subscribe it.
--- starter python
```python
class LotBoard:
    def __init__(self, floors: list[list[Spot]]) -> None:
        ...   # your code: self.free maps each SpotSize to the free spots of that size on all floors

    def spot_changed(self, spot: Spot) -> None:
        ...   # your code
```
--- examples
```python
from datetime import datetime

def test_counts_every_floor():
    """The board starts with the free spots of all floors"""
    lot, _ = make_lot()
    board = LotBoard(lot.floors)
    assert board.free[SpotSize.COMPACT] == 3 and board.free[SpotSize.SMALL] == 1
```
--- tests
```python
from datetime import datetime

def test_entry_and_exit_move_the_count():
    """A car entering takes one compact spot; leaving gives it back"""
    lot, _ = make_lot()
    board = LotBoard(lot.floors)
    lot.subscribe(board)
    t = lot.enter("KA-21", VehicleType.CAR, datetime(2026, 12, 28, 9))
    assert board.free[SpotSize.COMPACT] == 2
    lot.leave(t.id, datetime(2026, 12, 28, 10))
    assert board.free[SpotSize.COMPACT] == 3

def test_changes_on_any_floor_count():
    """Cars parked on floor 1 still change the lot-wide board"""
    lot, _ = make_lot()
    board = LotBoard(lot.floors)
    lot.subscribe(board)
    for plate in ("A", "B", "C"):
        lot.enter(plate, VehicleType.CAR, datetime(2026, 12, 28, 9))
    assert board.free[SpotSize.COMPACT] == 1 and board.free[SpotSize.LARGE] == 0   # floor 0 fills first

def test_floor_boards_still_work():
    """The per-floor boards keep working beside the new one"""
    lot, boards = make_lot()
    lot.subscribe(LotBoard(lot.floors))
    lot.enter("A", VehicleType.CAR, datetime(2026, 12, 28, 9))
    assert boards[0].free[SpotSize.COMPACT] == 0
```
--- checks
implements LotBoard SpotListener
unchanged ParkingLot
unchanged DisplayBoard
--- hint
It is a `DisplayBoard` that does not filter by floor: start from all spots on all floors, and adjust on every change.
--- answer
```python
class LotBoard:
    def __init__(self, floors: list[list[Spot]]) -> None:
        all_spots = [s for f in floors for s in f]
        self.free = {size: sum(1 for s in all_spots if s.size is size and s.free) for size in SpotSize}

    def spot_changed(self, spot: Spot) -> None:
        self.free[spot.size] += 1 if spot.free else -1

lot4, _ = make_lot()
entrance = LotBoard(lot4.floors)
lot4.subscribe(entrance)
lot4.enter("KA-21", VehicleType.CAR, mon)
assert entrance.free[SpotSize.COMPACT] == 2                         # 3 compact spots in all, one taken
```
:::

## Interview notes

**Requirements:** motorcycle, car, truck; small, compact, large; smallest fit, nearest floor first (may change); floors with display boards; ticket on entry, fee on exit per started hour (rates will change); two gates at once. Out of scope: payments, reservations, EV.

**Classes:** `VehicleType`, `SpotSize` enums and a `FITS` table; `Spot`; `Ticket`; `ParkingLot` (floors, strategies, listeners, active tickets, a lock); `AllocationStrategy` (`NearestFirst`); `PricingStrategy` (`HourlyPricing`, `WeekendPricing`); `SpotListener` (`DisplayBoard`).

**Patterns:** Strategy for allocation and pricing (both stated to change); Observer for boards; one lock around find-and-take, none around fees.

**Extensions to rehearse:**

- **Spread the load:** a `LeastFullFloor` allocation strategy. Show that `ParkingLot` does not change.
- **Reservations:** a spot can be held for a plate until a time. That is a new spot state (free, held, taken) and a check in allocation.
- **EV charging:** a spot feature, not a new size. Add `features: set[str]` and let the strategy filter on it.
- **Faster allocation at scale:** scanning every spot is O(spots). Keep a free list per floor and size (a deque or a heap by spot number), and update it in `enter` and `leave` under the same lock.
- **Payment:** `leave` returns the fee; a `PaymentStrategy` (cash, card, UPI) takes it. Exit should not free the spot until payment succeeds; say how you would order those two steps.
- **Java:** the same design maps directly, with `ReentrantLock` or `synchronized` on `enter` and `leave`, and `ConcurrentHashMap` for active tickets. Python is enough here because the lock is the only concurrency point.

**Self-review:**

- Requirements written down, including what is out of scope.
- Rules that vary are behind interfaces (allocation, pricing); events go to listeners (boards).
- The race between two gates is named and closed with one lock around find-and-take.
- Money is whole rupees, and the "started hour" rule is explicit and tested.
- Tests cover the happy path, a full lot, a reused ticket, weekend pricing and the race.
