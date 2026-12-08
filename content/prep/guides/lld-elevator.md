---
id: lld-elevator
title: "LLD problem: elevator system"
track: lld
kind: problem
minutes: 90
summary: "Several elevators in one building: hall calls and car calls, a LOOK scheduler inside each car (keep going while there is work ahead, then turn), a Strategy that picks which car answers a hall call, and a simulation clock so the whole thing is testable."
sources:
  - { title: "Gamma, Helm, Johnson, Vlissides, Design Patterns (1994), Strategy and State" }
  - { title: "Abraham Silberschatz et al., Operating System Concepts, disk scheduling: SCAN and LOOK (the same idea for an elevator)" }
  - { title: "Python docs, enum", url: "https://docs.python.org/3/library/enum.html" }
lastVerified: 2026-12-08
---

## The problem

Design the control system for a building with N floors and M elevators. People press up or down on a floor (a hall call) and press a floor number inside a car (a car call). The system decides which car answers each hall call and in what order each car visits its floors. Try it for 75 minutes with the template, then compare.

## Step 1: requirements

- Floors 0 to N-1, M cars. Each car is at one floor and is moving up, moving down or idle.
- Hall call: floor plus direction. Exactly one car is assigned to it.
- Car call: a floor pressed inside a car. That car must visit it.
- A car does not reverse while it still has stops ahead in its direction (no ping-pong): passengers going up are not carried down first.
- A hall call for "down" is not answered by a car passing upward, unless that floor is where the car turns around.
- Time moves in ticks: one tick moves one floor or serves one stop. This makes the design testable without sleeps.
- Out of scope, mentioned: door timing, weight limits, emergency and maintenance modes, express zones. They come back as extensions.

## Steps 2 to 4: entities and relationships

- `Direction` enum: UP, DOWN, IDLE.
- `Elevator`: id, current floor, direction, its car stops, its assigned hall calls, and a log of where it stopped. It owns the "which floor next" logic.
- `Dispatcher` (Strategy): given a hall call and the cars, picks one. `NearestCarDispatcher` is the first version.
- `ElevatorSystem`: owns the cars and the dispatcher, takes button presses, and advances the clock with `step()`.

```
ElevatorSystem 1--* Elevator
ElevatorSystem --> Dispatcher (Strategy) <|-- NearestCarDispatcher
Elevator --> Direction
```

## Step 5: patterns and why

- **Strategy** for dispatching: "nearest car", "least busy car", "zone per car" are all real policies, and buildings change them. The system does not change when the policy does.
- **The LOOK algorithm** inside each car: keep the direction while any stop lies ahead, serve stops on the way, turn only when nothing is ahead. Same as disk-head scheduling. It bounds waiting and avoids ping-pong.
- **State** is the extension for car modes (normal, maintenance, fire service): each mode answers "may I accept calls" and "where next" differently. With one mode, an enum is enough; say when you would switch.
- **One lock in `ElevatorSystem`** if buttons are pressed from many threads: a hall call must be assigned once. The cars are only changed under that lock (or by one control loop thread that owns them).

## Step 6: reference code

```python
from __future__ import annotations

import threading
from dataclasses import dataclass, field
from enum import Enum
from typing import Protocol

class Direction(Enum):
    UP = 1
    DOWN = -1
    IDLE = 0

    def opposite(self) -> "Direction":
        return {Direction.UP: Direction.DOWN, Direction.DOWN: Direction.UP}.get(self, Direction.IDLE)

@dataclass
class Elevator:
    id: int
    floor: int = 0
    direction: Direction = Direction.IDLE
    car_stops: set[int] = field(default_factory=set)
    hall_stops: set[tuple[int, Direction]] = field(default_factory=set)
    stopped_at: list[int] = field(default_factory=list)

    def targets(self) -> set[int]:
        return self.car_stops | {f for f, _ in self.hall_stops}

    def busy(self) -> bool:
        return bool(self.targets())

    def _ahead(self, d: Direction) -> bool:
        return any((f > self.floor) if d is Direction.UP else (f < self.floor) for f in self.targets())

    def _stop_here(self) -> bool:
        d = self.direction
        return (self.floor in self.car_stops
                or (self.floor, d) in self.hall_stops
                or (not self._ahead(d) and (self.floor, d.opposite()) in self.hall_stops))  # turnaround floor

    def step(self) -> None:
        """One tick: serve this floor, or move one floor (LOOK)."""
        if not self.busy():
            self.direction = Direction.IDLE
            return
        if self.direction is Direction.IDLE:
            nearest = min(self.targets(), key=lambda f: (abs(f - self.floor), f))
            self.direction = Direction.UP if nearest >= self.floor else Direction.DOWN
        if not self._ahead(self.direction) and not self._stop_here():
            self.direction = self.direction.opposite()      # nothing ahead: turn around
        if self._stop_here():
            self._serve()
            return
        self.floor += self.direction.value

    def _serve(self) -> None:
        d = self.direction
        self.car_stops.discard(self.floor)
        self.hall_stops.discard((self.floor, d))
        if not self._ahead(d) and (self.floor, d.opposite()) in self.hall_stops:
            self.hall_stops.discard((self.floor, d.opposite()))
            self.direction = d.opposite()                   # we pick up people going the other way
        self.stopped_at.append(self.floor)

class Dispatcher(Protocol):
    def choose(self, cars: list[Elevator], floor: int, direction: Direction, floors: int) -> Elevator: ...

class NearestCarDispatcher:
    """Cheapest car: an idle car or one already heading this way costs its distance;
    any other car must finish its run first, so it pays a penalty of a full building."""

    def choose(self, cars: list[Elevator], floor: int, direction: Direction, floors: int) -> Elevator:
        def cost(e: Elevator) -> tuple[int, int]:
            dist = abs(e.floor - floor)
            if not e.busy():
                return dist, e.id
            on_the_way = e.direction is direction and (
                (direction is Direction.UP and e.floor <= floor) or
                (direction is Direction.DOWN and e.floor >= floor))
            return (dist if on_the_way else dist + 2 * floors), e.id
        return min(cars, key=cost)

class ElevatorSystem:
    def __init__(self, floors: int, cars: int, dispatcher: Dispatcher | None = None) -> None:
        self.floors = floors
        self.cars = [Elevator(i) for i in range(cars)]
        self.dispatcher = dispatcher or NearestCarDispatcher()
        self._lock = threading.Lock()

    def _check(self, floor: int) -> None:
        if not 0 <= floor < self.floors:
            raise ValueError(f"no floor {floor}")

    def hall_call(self, floor: int, direction: Direction) -> int:
        self._check(floor)
        if direction is Direction.IDLE:
            raise ValueError("a hall call is up or down")
        with self._lock:                                    # assigned exactly once
            for car in self.cars:
                if (floor, direction) in car.hall_stops:
                    return car.id                           # already assigned: pressing twice changes nothing
            car = self.dispatcher.choose(self.cars, floor, direction, self.floors)
            car.hall_stops.add((floor, direction))
            return car.id

    def car_call(self, car_id: int, floor: int) -> None:
        self._check(floor)
        with self._lock:
            self.cars[car_id].car_stops.add(floor)

    def step(self) -> None:
        with self._lock:
            for car in self.cars:
                car.step()

    def run_until_idle(self, max_ticks: int = 1_000) -> int:
        for tick in range(max_ticks):
            if not any(c.busy() for c in self.cars):
                return tick
            self.step()
        raise RuntimeError("did not settle")
```

## Step 6b: tests that prove the rules

```python
# LOOK: going up, serve every stop above in order, then turn for the down call.
s = ElevatorSystem(floors=10, cars=1)
for f in (5, 2, 8):
    s.car_call(0, f)
s.hall_call(6, Direction.DOWN)            # passed on the way up, answered on the way down
s.run_until_idle()
assert s.cars[0].stopped_at == [2, 5, 8, 6]

# The turnaround floor answers a call in the other direction.
s = ElevatorSystem(floors=10, cars=1)
s.hall_call(4, Direction.DOWN)
s.run_until_idle()
assert s.cars[0].stopped_at == [4] and s.cars[0].floor == 4

# Dispatch: a car already heading this way beats an idle one further off,
# and a car moving away is not chosen.
s = ElevatorSystem(floors=10, cars=2)
a, b = s.cars
a.floor, a.direction, a.car_stops = 5, Direction.UP, {9}
assert s.hall_call(7, Direction.UP) == a.id           # on its way: cost 2, versus idle B at 0: cost 7
assert s.hall_call(4, Direction.DOWN) == b.id         # A has passed 4 going up
assert s.hall_call(7, Direction.UP) == a.id           # pressing again does not assign a second car
s.run_until_idle()
assert a.stopped_at == [7, 9] and b.stopped_at == [4]

# Bad input is rejected.
for bad in (lambda: s.car_call(0, 10), lambda: s.hall_call(3, Direction.IDLE)):
    try:
        bad()
        raise AssertionError("should have raised")
    except ValueError:
        pass
```

## Step 7: extensions to rehearse

- **Better dispatch:** cost by estimated time to arrive (floors to travel plus stops before it), not distance. It is a new `Dispatcher`; nothing else changes.
- **Reassignment:** a hall call assigned to a car that then gets stuck should move to another car. Keep the assignment in the system (call to car id) so it can be moved.
- **Modes (State pattern):** maintenance takes no calls; fire service goes to the lobby and ignores hall calls. Each mode object answers `accepts_calls()` and `next_floor()`.
- **Capacity:** a full car skips hall calls but still serves car calls. Add `load` and a check in `_stop_here`.
- **Real time instead of ticks:** a control loop thread calls `step()` every second; button presses come from other threads and only take the lock. The tick-based core stays testable.
- **Java:** if the interviewer wants real threads per car, this is where Java's `ScheduledExecutorService` and a `ReentrantLock` fit. The design does not change.

## Self-review against the template

- Hall calls and car calls are different inputs with different rules, and both are written down.
- The "which car" decision is a Strategy; the "which floor next" decision lives in the car (LOOK).
- No ping-pong: a car turns only when nothing is ahead, and the test proves the order.
- Pressing a button twice is harmless; bad floors are rejected.
- Time is a tick, so every rule has a fast, exact test.
