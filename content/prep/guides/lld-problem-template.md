---
id: lld-problem-template
title: "The LLD problem template: seven steps, shown in a real round"
track: lld
kind: template
format: lesson
minutes: 25
summary: "Use the same seven steps for every LLD problem, with a time budget for each. Learn them by watching one complete 45-minute mock round, minute by minute, including a mistake and how to recover."
sources:
  - { title: "Python docs, unittest", url: "https://docs.python.org/3/library/unittest.html" }
  - { title: "Eric Freeman and Elisabeth Robson, Head First Design Patterns (2nd ed., O'Reilly, 2020), for the teaching approach" }
lastVerified: 2026-12-09
---

## Why a template

An LLD round is 45 to 90 minutes with an interviewer watching. The most common way to fail is not a wrong design; it is running out of time with a beautiful diagram and no working code, or with code that does not match what the interviewer asked. A fixed sequence of steps, each with a time budget, prevents both.

The seven steps, for a 75-minute round (scale them for 45 or 90):

| Step | Minutes | What you produce |
| --- | --- | --- |
| 1. Clarify requirements | 5 | 4 to 6 functional requirements, 2 or 3 constraints, what is out of scope |
| 2. Entities and relations | 5 | nouns become classes, verbs become methods |
| 3. Class diagram | 7 | main classes, relationships, multiplicity |
| 4. Key flows | 5 | one sequence for the main use case |
| 5. Patterns and why | 3 | name each pattern and the change it protects against |
| 6. Code | 40 | runnable code, one small test, the main flow working end to end |
| 7. Extensions | 10 | answers to two "what if" questions |

A table is easy to read and hard to follow under pressure. So the rest of this lesson is one full mock round on a small problem, narrated as it happens, so you can see what each step sounds like.

## The mock round: CityPark's bike-share stand

> **Interviewer, minute 0:** "CityPark wants a bike-share stand at the mall entrance. Design it. We have 45 minutes."

:::think
Before reading on: write the first three questions you would ask. Then compare with the candidate below.
:::

### Minutes 0 to 4: requirements (step 1)

The candidate does not start drawing. They ask, and write the answers at the top of the file as they go:

- **Candidate:** Who uses it? Members only, or anyone with a card?
- **Interviewer:** Registered members.
- **Candidate:** One stand or many? Can a bike be returned to a different stand?
- **Interviewer:** Start with several stands; yes, return anywhere.
- **Candidate:** How is a ride charged?
- **Interviewer:** Rs 10 per started 30 minutes.
- **Candidate:** Can a member take two bikes at once?
- **Interviewer:** No, one at a time.
- **Candidate:** Is there concurrency, for example two members grabbing the last bike?
- **Interviewer:** Good question. Assume one process, but say what you would protect.
- **Candidate:** Payments, docking hardware, maps?
- **Interviewer:** Out of scope.

```text
# Requirements (agreed)
# - Members rent a bike from a stand and return it to any stand.
# - One active ride per member. A stand has a fixed number of docks.
# - Fee: Rs 10 per started 30 minutes.
# - Out of scope: payments, hardware, maps. Single process; note shared state.
```

Four minutes, and the problem is now small and concrete. Notice "per **started** 30 minutes": the candidate will need to round up, and it is written down so they do not forget.

### Minutes 4 to 9: entities (step 2)

The candidate underlines nouns out loud: member, bike, stand, dock, ride, fee. Then decides:

- `Member` (id, current ride or none). `Bike` (id). `Stand` (id, capacity, bikes docked). `Ride` (member, bike, from stand, start time, end time, fee).
- "Dock" is just a slot count on `Stand`, not a class: it has no behaviour.
- "Fee" is a calculation. Pricing is the kind of thing that changes, so it gets an interface, `Pricing`, with one implementation now.
- A `BikeShare` service ties it together: `rent(member_id, stand_id)` and `give_back(member_id, stand_id)`.

### Minutes 9 to 14: diagram and the main flow (steps 3 and 4)

```text
BikeShare 1 *--- * Stand 1 o--- 0..capacity Bike
BikeShare 1 *--- * Member 1 ---- 0..1 Ride (active)
Ride ---> 1 Bike, Ride ---> 1 Stand (from)
BikeShare ---> Pricing (interface) <|-- PerHalfHour
```

Rent, as a sequence: member asks `BikeShare.rent`, which checks the member has no active ride, asks the stand to release a bike, creates a `Ride` with the start time from the clock, and stores it on the member.

> **Interviewer:** "Why is Pricing an interface? There's only one rule."

> **Candidate:** "You told me the rule today; pricing is the thing most likely to change, weekend rates or member plans. It costs one small class now. If you'd rather, I'll make it a plain function and keep the seam in mind."

That is the right tone: give the reason, offer the simpler option. It shows judgement, not pattern-collecting.

### Minutes 14 to 16: patterns (step 5)

"Strategy for pricing. An injected clock so I can test durations without waiting. The stand guards its own capacity, which is encapsulation. If there were real threads, the check-and-take of the last bike in `rent` would need a lock; I'll mark that line."

### Minutes 16 to 36: code (step 6)

The candidate codes the main flow first, end to end, then adds the error cases. Here is roughly what is on screen at minute 36:

```python
import math
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Callable, Protocol

class Pricing(Protocol):
    def fee(self, minutes: int) -> int: ...

class PerHalfHour:
    def fee(self, minutes: int) -> int:
        return 10 * max(1, math.ceil(minutes / 30))     # per STARTED half hour

class Stand:
    def __init__(self, stand_id: str, capacity: int, bikes: list[str]) -> None:
        if len(bikes) > capacity:
            raise ValueError("more bikes than docks")
        self.stand_id, self.capacity, self._bikes = stand_id, capacity, list(bikes)

    def release(self) -> str:
        if not self._bikes:
            raise ValueError(f"stand {self.stand_id} is empty")
        return self._bikes.pop()

    def dock(self, bike: str) -> None:
        if len(self._bikes) >= self.capacity:
            raise ValueError(f"stand {self.stand_id} is full")
        self._bikes.append(bike)

@dataclass
class Ride:
    member: str
    bike: str
    start: datetime
    end: datetime | None = None
    fee: int | None = None

@dataclass
class BikeShare:
    stands: dict[str, Stand]
    pricing: Pricing
    clock: Callable[[], datetime]
    active: dict[str, Ride] = field(default_factory=dict)   # member id -> ride

    def rent(self, member: str, stand_id: str) -> Ride:
        if member in self.active:
            raise ValueError("one ride at a time")
        bike = self.stands[stand_id].release()              # with threads: lock around check + release
        ride = Ride(member, bike, self.clock())
        self.active[member] = ride
        return ride

    def give_back(self, member: str, stand_id: str) -> Ride:
        ride = self.active.get(member)
        if ride is None:
            raise ValueError("no active ride")
        self.stands[stand_id].dock(ride.bike)
        ride.end = self.clock()
        ride.fee = self.pricing.fee(int((ride.end - ride.start).total_seconds() // 60))
        del self.active[member]
        return ride
```

At minute 30 the candidate hits a bug while writing the test: returning a bike to a **full** stand would end the ride and charge the member even though the bike was never docked. They say it out loud and move `dock` before the ride is closed, so a full stand raises and the ride stays open. Interviewers like seeing this: noticing your own bug, explaining it, and fixing it calmly is worth more than never having one.

The test, with a fake clock that the test moves forward:

```python
now = [datetime(2026, 12, 14, 10, 0)]
share = BikeShare({"gate": Stand("gate", 2, ["B1"]), "food": Stand("food", 1, ["B2"])},
                  PerHalfHour(), clock=lambda: now[0])
ride = share.rent("asha", "gate")
try:
    share.rent("asha", "gate")
    raise AssertionError("one ride at a time")
except ValueError:
    pass
now[0] += timedelta(minutes=31)
try:
    share.give_back("asha", "food")                     # the food court stand is full
    raise AssertionError("full stand must refuse")
except ValueError:
    assert "asha" in share.active                       # the ride is still open, nothing charged
done = share.give_back("asha", "gate")
assert done.bike == "B1" and done.fee == 20             # 31 minutes = 2 started half hours
```

### Minutes 36 to 45: extensions (step 7)

> **Interviewer:** "Two members tap the last bike at the same moment. What happens?"

> **Candidate:** "Both could pass the 'is there a bike' check before either pops. I'd put a lock per stand around `release`, so the check and the take are one step. The second member gets 'stand is empty'. Locks are week 5; for now I've marked the line."

> **Interviewer:** "Weekend pricing?"

> **Candidate:** "A new `Pricing` class, and `BikeShare` gets it at construction. Nothing else changes, which is why I made it an interface at minute 12."

The round ends with working, tested code for the main flow, two error cases, and two extensions answered. That is a strong result. Notice what the candidate did **not** do: no user accounts, no payment classes, no admin screens. Those were out of scope, so they were mentioned, not built.

## What made this round work

- **Requirements first, written down.** "Per started 30 minutes" and "one ride at a time" both turned into lines of code and a test.
- **Time checks.** At minute 16 the candidate stopped designing and started coding. If you are behind at minute 30, stop drawing and code the main flow; working code beats a perfect diagram.
- **Main flow before edge cases.** Rent and return worked end to end before any error handling.
- **Reasons, not pattern names.** Every seam (pricing, clock) came with "because this will change" or "so I can test it".
- **Thinking out loud,** including the bug.

:::qa
? Do I have to follow the minutes exactly?
No. They are a budget to check against, not a script. The two that matter most: requirements in the first 5 minutes, and code started by about the 40% mark.
? What if the interviewer jumps straight to "just code it"?
Then ask your requirement questions in one minute, write them as a comment, and code. Steps 2 to 5 happen in your head and in short comments.
? Should I write tests in the round?
One small test of the main flow, yes, if the round is about runnable code. It proves the design works and catches bugs like the full-stand one above. Ask if unsure.
? What if I don't know which pattern fits?
Don't start from patterns. Describe what varies ("pricing will change") and what must be protected ("the last bike"). The pattern follows, and naming the need is what is graded.
? Python or Java?
The language you are fastest and cleanest in. This plan uses Python, and Java for the concurrency-heavy problems, where each task says why.
:::

:::exercise Run your own mock
Pick the vending machine (this week) and do a full 45-minute mock with a timer and the seven steps, out loud or with a colleague playing interviewer. Write your requirements as a comment, and note the minute you started coding. Afterwards, compare your minute-by-minute with the bike-share round above.
--- hint
If no one can play interviewer, use these follow-ups at minute 35: "add a maintenance mode" and "what if the machine cannot make change?".
--- answer
There is no single answer; check yourself against the self-review list in the Interview notes. The usual first-attempt pattern is spending 20 minutes or more on the diagram and starting code after minute 30. If that happened, next time set a timer for minute 16.
:::

## Interview notes

### The seven steps and their time (for a 75-minute round)

| Step | Minutes | What you produce |
| --- | --- | --- |
| 1. Clarify requirements | 5 | 4 to 6 functional requirements, 2 or 3 constraints, and what is out of scope |
| 2. Entities and relations | 5 | nouns become classes, verbs become methods |
| 3. Class diagram | 7 | main classes, relationships, multiplicity |
| 4. Key flows | 5 | one sequence for the main use case |
| 5. Patterns and why | 3 | name each pattern and the change it protects against |
| 6. Code | 40 | runnable code, one small test, the main flow working end to end |
| 7. Extensions | 10 | answers to two "what if" questions |

If you are behind at minute 30, stop drawing and code the main flow. Working code beats a perfect diagram.

### Step 1: questions worth asking

- Who are the actors (customer, admin, system)?
- What are the 3 or 4 operations that must work?
- Is it one process in memory, or must it survive restarts? (Usually in memory.)
- Is there concurrency? Two people booking the same seat, or one counter shared by many threads?
- What does "done" look like for this round: interfaces only, or runnable code?

Write the answers at the top of your file as a comment. It anchors the interviewer, and it reminds you.

### Step 6: code layout

```text
lld/<problem>/
  models.py      # dataclasses and enums: plain data
  services.py    # the classes with behaviour
  main.py        # a short demo of the main flow
  test_<problem>.py
```

In a single-file round, keep the same order inside one file: enums, models, interfaces, implementations, a demo under `if __name__ == "__main__":`.

### Self-review checklist (tick it after every problem)

- Each class has one reason to change.
- A new variant (vehicle, payment method, level) is a new class, not an edit to an if/elif.
- Shared state is touched in one place, and that place is safe under concurrency if the problem has any.
- Money is an integer in the smallest unit; time comes from an injected clock.
- Errors are raised with a clear message, not printed and ignored.
- The main flow runs, and one test proves it.
- I can name the patterns I used and what each one protects.

### Language

Python by default. For problems that are about threads (thread-safe rate limiter, movie booking with seat holds, pub-sub), the plan uses Java, and each of those tasks says why.

### After the round

Log the task in the Plan tab with how it felt (shaky, OK, solid). Write one line in Notes: the thing you would do first next time.
