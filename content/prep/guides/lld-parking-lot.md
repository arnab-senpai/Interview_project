---
id: lld-parking-lot
title: "LLD problem: parking lot"
track: lld
kind: problem
minutes: 90
summary: "The most asked LLD problem: spot types and vehicle sizes, tickets, a pricing Strategy, a spot-allocation Strategy, display boards as Observers, and one lock so two cars never get the same spot."
sources:
  - { title: "Gamma, Helm, Johnson, Vlissides, Design Patterns (1994), Strategy and Observer" }
  - { title: "Python docs, threading.Lock", url: "https://docs.python.org/3/library/threading.html#lock-objects" }
  - { title: "Python docs, datetime", url: "https://docs.python.org/3/library/datetime.html" }
lastVerified: 2026-12-08
---

## The problem

Design a multi-floor parking lot. Vehicles enter, get a ticket and a spot, leave, and pay by how long they stayed. Try it for 75 minutes with the template first, then compare.

## Step 1: requirements

Ask, then write down what you agreed:

- Vehicle types: motorcycle, car, truck. Spot sizes: small, compact, large.
- A motorcycle fits any spot, a car fits compact or large, a truck needs large. Use the smallest spot that fits, so big spots stay free for big vehicles.
- Several floors; each floor has a display board showing free spots by size.
- Entry issues a ticket with the spot and the entry time. Exit takes the ticket, computes the fee, frees the spot.
- Pricing: per started hour by vehicle type, and it will change (weekend rates, flat night rates).
- Two entry gates run at once, so two cars must never get the same spot.
- Out of scope: payments (assume paid), reservations, EV charging. Mention them as extensions.

## Steps 2 to 4: entities and relationships

- `VehicleType` and `SpotSize` enums, with a "fits" table between them.
- `Spot` (id, floor, size, the vehicle in it or none). `Floor` owns its spots.
- `Ticket` (id, plate, vehicle type, spot, entry time, exit time, fee).
- `ParkingLot` owns floors, issues tickets, and holds the strategies and the observers.
- `AllocationStrategy`: picks a spot for a vehicle. `PricingStrategy`: fee for a ticket.
- `SpotListener`: anything that wants to hear when a spot is taken or freed (display boards).

```
ParkingLot 1--* Floor 1--* Spot
ParkingLot --> AllocationStrategy, PricingStrategy (Strategy)
ParkingLot --> SpotListener* (Observer)  <|-- DisplayBoard
ParkingLot 1--* Ticket --> Spot
```

## Step 5: patterns and why

- **Strategy** for allocation (nearest floor first, or spread across floors) and for pricing (hourly, weekend). Both are stated to change.
- **Observer** for display boards: the lot announces spot changes; boards keep their own counts. A new listener (an app, an analytics feed) is added without touching the lot.
- **One lock around "find a spot and take it"**: the check and the take must be one step, or two gates can both see the same spot free. The fee calculation needs no lock.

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

## Step 7: extensions to rehearse

- **Spread the load:** a `LeastFullFloor` allocation strategy. Show that `ParkingLot` does not change.
- **Reservations:** a spot can be held for a plate until a time. That is a new spot state (free, held, taken) and a check in allocation.
- **EV charging:** a spot feature, not a new size. Add `features: set[str]` and let the strategy filter on it.
- **Faster allocation at scale:** scanning every spot is O(spots). Keep a free list per floor and size (a deque or a heap by spot number), and update it in `enter` and `leave` under the same lock.
- **Payment:** `leave` returns the fee; a `PaymentStrategy` (cash, card, UPI) takes it. Exit should not free the spot until payment succeeds; say how you would order those two steps.
- **Java:** the same design maps directly, with `ReentrantLock` or `synchronized` on `enter` and `leave`, and `ConcurrentHashMap` for active tickets. Python is enough here because the lock is the only concurrency point.

## Self-review against the template

- Requirements written down, including what is out of scope.
- Rules that vary are behind interfaces (allocation, pricing); events go to listeners (boards).
- The race between two gates is named and closed with one lock around find-and-take.
- Money is whole rupees, and the "started hour" rule is explicit and tested.
- Tests cover the happy path, a full lot, a reused ticket, weekend pricing and the race.
