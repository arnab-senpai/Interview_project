---
id: lld-elevator
title: "LLD problem: elevator system"
track: lld
kind: problem
format: lesson
minutes: 90
summary: "Several elevators in one building, built up from a first-come-first-served car that ping-pongs: the LOOK rule inside each car, a dispatcher Strategy that picks which car answers a hall call, one lock so a call is assigned once, and ticks instead of sleeps so every rule has an exact test."
sources:
  - { title: "Gamma, Helm, Johnson, Vlissides, Design Patterns (1994), Strategy and State" }
  - { title: "Abraham Silberschatz et al., Operating System Concepts, disk scheduling: SCAN and LOOK (the same idea for an elevator)" }
  - { title: "Python docs, enum", url: "https://docs.python.org/3/library/enum.html" }
lastVerified: 2026-12-10
---

## The ask, and try it first

> "Design the control system for a building's elevators. N floors, M elevators. People press up or down on a floor, and press a floor number inside a car. Decide which car answers each call, and in what order each car visits its floors."

This problem looks like a physics simulation, and that is the trap. The interviewer wants two decisions made clearly: **which car** goes, and **which floor next**. Everything else (doors, motors, weight) is out of scope until they ask. Give it 75 minutes with the template first, then read on.

## Step 1: requirements, as a conversation

- **You:** What buttons are there?
- **Interviewer:** Up and down on each floor, and floor numbers inside each car.
- **You:** So two kinds of request: a **hall call** (a floor and a direction, from outside) and a **car call** (a floor, from inside a car). Does every hall call go to exactly one car?
- **Interviewer:** Yes. And pressing the same button twice does nothing new.
- **You:** If a car is going up with people inside, can it turn around to fetch someone below first?
- **Interviewer:** No. That would be awful for the people inside.
- **You:** Someone on floor 6 pressed down. A car passes floor 6 going up. Does it stop?
- **Interviewer:** No: they want to go down. Unless 6 is where the car turns around anyway.
- **You:** Can I model time as ticks, where one tick moves one floor or serves one stop? Then I can test without sleeping.
- **Interviewer:** Fine.
- **You:** Doors, weight limits, fire mode, maintenance?
- **Interviewer:** Out of scope. Tell me how you'd add them.

Agreed, written at the top of the file:

- Floors 0 to N-1, M cars. Each car is at a floor and is going up, going down or idle.
- Hall call (floor, direction): exactly one car is assigned. Car call (floor): that car must visit it. Pressing twice changes nothing.
- A car never reverses while it still has stops ahead in its direction.
- A car going up does not stop for a "down" call, unless that floor is where it turns around.
- Time moves in ticks. Out of scope, mentioned: doors, weight, modes, express zones.

## Steps 2 to 4: nouns to classes

| Noun | Becomes | Why |
| --- | --- | --- |
| direction | enum `Direction` (UP, DOWN, IDLE) | a fixed set of values |
| elevator, car | class `Elevator` (floor, direction, its stops, a log) | it owns "which floor next" |
| hall call, car call | entries in the car's two stop sets | data, not behaviour |
| "which car answers" | interface `Dispatcher`, first `NearestCarDispatcher` | the building will want other policies (Strategy) |
| building | class `ElevatorSystem` (cars, dispatcher, a lock) | takes button presses and moves time |
| button, door, motor | not classes | out of scope; a button press is a method call |

```text
ElevatorSystem 1--* Elevator
ElevatorSystem --> Dispatcher (Strategy) <|-- NearestCarDispatcher
Elevator --> Direction
```

## Version 1: one car, first come, first served

Start with the obvious: one car, and a queue of floors in the order they were pressed.

```python
class FifoElevator:
    def __init__(self) -> None:
        self.floor, self.travelled = 0, 0
        self.queue: list[int] = []
        self.stopped_at: list[int] = []

    def press(self, floor: int) -> None:
        if floor not in self.queue:
            self.queue.append(floor)

    def run(self) -> None:
        for f in self.queue:
            self.travelled += abs(f - self.floor)
            self.floor = f
            self.stopped_at.append(f)
        self.queue.clear()

fifo = FifoElevator()
for f in (5, 2, 8):                         # three people press 5, 2 and 8, in that order
    fifo.press(f)
fifo.run()
assert fifo.stopped_at == [5, 2, 8] and fifo.travelled == 14
```

It works: everyone arrives. But the person going to 8 rode up to 5, down to 2, and back up to 8. That is **ping-pong**, and it breaks the rule we agreed: a car doesn't reverse while it has stops ahead.

## Change request 1: no ping-pong

:::think
The car is at floor 0 and the stops are 5, 2 and 8. In what order should it visit them? Now the car is at floor 4, going up, and the stops are 2, 6 and 9. What order now? Write the rule in one sentence.
:::

The rule is called **LOOK**: keep going in your direction while there is any stop ahead, serving stops as you pass them. When nothing is left ahead, turn around. The same rule moves the read head of a hard disk, which is where the name comes from.

A real-world picture: a bus on a straight road. It drives to the last stop anyone needs in one direction, picking up and dropping off on the way, then turns around. It never doubles back halfway because someone behind waved.

For stops 5, 2 and 8 from floor 0, LOOK visits 2, 5 and 8 and travels 8 floors instead of 14. Nobody rides in the wrong direction.

Two subtleties live in the car's "should I stop here?" check:

- **A car call** for this floor: always stop.
- **A hall call** for this floor: stop only if its direction matches the car's direction, **or** this is the turnaround floor (nothing is ahead), in which case the car serves the call and turns to its direction.

## Change request 2: two cars, so which one goes?

The building adds a second car. Someone on floor 4 presses down. Car A is at floor 5, going up to 9. Car B is idle at floor 0.

The obvious rule is "send the nearest car". A is 1 floor away and B is 4, so A goes. But A is going **up**, away from floor 4: it travels to 9 first, then comes back down. The person waits 9 floors of travel instead of 4.

The fix is a better cost. An idle car costs its distance. A car already heading toward the call, in the call's direction, costs its distance. Any other car has to finish its run first, so it gets a big penalty. And because the building will want other policies later ("least busy car", "one car per zone"), the choice goes behind an interface. That is week 3's Strategy, again.

## Change request 3: buttons from many threads

Buttons on twelve floors and in two cars are pressed at the same time, from different threads. Two people on floor 7 press up together. Both threads could check "is (7, UP) assigned yet?", both see "no", and two cars are sent. The check and the assignment must be one step: one lock in `ElevatorSystem`, held for button presses and for each tick. Cars are only changed under that lock.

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


## Mistakes reviewers see

- **One big class with motors, doors and buttons.** None of that was asked. Two decisions (which car, which floor next) are the whole problem.
- **First come, first served,** or "go to the nearest stop", which can starve a far floor forever. LOOK is fair and avoids ping-pong.
- **A car going up that stops for a "down" call** halfway. The rider gets in and rides the wrong way.
- **Dispatch inside `Elevator`.** A car can't compare itself with other cars. The building decides; the car executes.
- **`time.sleep` in the simulation.** Ticks make every rule an exact, fast test.
- **No lock, or a lock per car only.** The race is in assigning a hall call to one of several cars, so the lock belongs to the system.

:::qa
? Why does the turnaround floor answer a call in the other direction?
The car is stopping there anyway, because nothing is ahead. The person wants to go the way the car is about to go. Skipping them would make them wait a whole extra trip.
? Should a car call ever be refused?
In a real building, pressing a floor behind you is accepted and served after the turnaround. Some lifts ignore it; ask the interviewer. Refusing floors that don't exist is always right.
? Where would State come in?
Modes. A car in maintenance accepts no calls; in fire service it goes to the lobby and ignores hall calls. Each mode would answer "may I accept calls?" and "where next?". With one mode, an enum field is enough; say when you would switch to State classes, which is week 4's lesson.
? Why one lock for the whole system instead of one per car?
Assigning a hall call reads every car and changes one. A lock per car would need several locks at once, in a fixed order, to avoid deadlock. One lock is simple, and button presses are rare, so it costs nothing.
? How would this run in real time?
One control-loop thread calls `step()` every second. Button presses arrive from other threads and only take the lock to record the call. The tick-based core stays exactly as it is, and the tests still run instantly.
:::

:::exercise The least busy car
Some buildings prefer spreading work: pick the car with the fewest stops left, and break ties by distance. Write `LeastBusyDispatcher` and show `ElevatorSystem` takes it without any edit.

```python
class LeastBusyDispatcher:
    def choose(self, cars: list[Elevator], floor: int, direction: Direction, floors: int) -> Elevator:
        ...   # your code
```
--- hint
`len(car.targets())` is how busy a car is. `min` with a tuple key sorts by the first item, then the second.
--- answer
```python
class LeastBusyDispatcher:
    def choose(self, cars: list[Elevator], floor: int, direction: Direction, floors: int) -> Elevator:
        return min(cars, key=lambda c: (len(c.targets()), abs(c.floor - floor), c.id))

spread = ElevatorSystem(floors=10, cars=2, dispatcher=LeastBusyDispatcher())
near, far = spread.cars
near.floor, near.car_stops = 1, {3, 5, 7}             # close to the call, but busy
far.floor = 9                                         # far away, but idle
assert spread.hall_call(2, Direction.UP) == far.id
```
:::

:::exercise Take a car out of service
An engineer takes a car out of service. It must get no new hall calls, whatever dispatcher the building uses. Write `InServiceOnly`, a dispatcher that wraps any other dispatcher and hides out-of-service cars from it.
--- hint
This is week 4's Decorator: same `choose` method, holds an inner dispatcher, filters the list of cars before passing it on.
--- answer
```python
class InServiceOnly:
    def __init__(self, inner: Dispatcher, out_of_service: set[int]) -> None:
        self.inner, self.out = inner, out_of_service

    def choose(self, cars: list[Elevator], floor: int, direction: Direction, floors: int) -> Elevator:
        usable = [c for c in cars if c.id not in self.out]
        if not usable:
            raise RuntimeError("no car in service")
        return self.inner.choose(usable, floor, direction, floors)

repairs: set[int] = {0}
building = ElevatorSystem(floors=10, cars=2, dispatcher=InServiceOnly(NearestCarDispatcher(), repairs))
assert building.hall_call(0, Direction.UP) == 1       # car 0 is nearest, but out of service
repairs.clear()                                       # repaired
assert building.hall_call(1, Direction.UP) == 0
```
:::

## Interview notes

**Requirements:** N floors, M cars; hall calls (floor, direction) assigned to exactly one car; car calls (floor) for that car; pressing twice changes nothing; no reversing while stops lie ahead; a car going up does not stop for a down call except at its turnaround floor; time in ticks. Out of scope: doors, weight, modes, express zones.

**Classes:** `Direction` enum; `Elevator` (floor, direction, car stops, hall stops, LOOK in `step()`); `Dispatcher` Strategy (`NearestCarDispatcher` with an "on the way" cost and a penalty for cars moving away); `ElevatorSystem` (cars, dispatcher, one lock, `hall_call`, `car_call`, `step`).

**Patterns:** Strategy for which car; LOOK inside each car for which floor; State for modes when asked; one system lock because assignment reads all cars.

**Extensions to rehearse:**

- **Better dispatch:** cost by estimated time to arrive (floors to travel plus stops before it), not distance. It is a new `Dispatcher`; nothing else changes.
- **Reassignment:** a hall call assigned to a car that then gets stuck should move to another car. Keep the assignment in the system (call to car id) so it can be moved.
- **Modes (State pattern):** maintenance takes no calls; fire service goes to the lobby and ignores hall calls. Each mode object answers `accepts_calls()` and `next_floor()`.
- **Capacity:** a full car skips hall calls but still serves car calls. Add `load` and a check in `_stop_here`.
- **Real time instead of ticks:** a control loop thread calls `step()` every second; button presses come from other threads and only take the lock. The tick-based core stays testable.
- **Java:** if the interviewer wants real threads per car, this is where Java's `ScheduledExecutorService` and a `ReentrantLock` fit. The design does not change.
