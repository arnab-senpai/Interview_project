---
id: lld-oop-pillars
title: "OOP pillars, the way an LLD round uses them"
track: lld
kind: chapter
minutes: 60
summary: "Encapsulation, abstraction, inheritance and polymorphism, each tied to a question an interviewer will ask about your design."
sources:
  - { title: "Python docs, classes", url: "https://docs.python.org/3/tutorial/classes.html" }
  - { title: "Python docs, abc: abstract base classes", url: "https://docs.python.org/3/library/abc.html" }
  - { title: "Python docs, dataclasses", url: "https://docs.python.org/3/library/dataclasses.html" }
lastVerified: 2026-12-08
---

## Why this matters in the round

An LLD round is graded on whether your classes are easy to change. Each pillar answers one question the interviewer will ask while reading your code:

| Pillar | The question it answers |
| --- | --- |
| Encapsulation | Can something outside this class put it in a broken state? |
| Abstraction | Can a caller use this without knowing how it works? |
| Inheritance | Is this really an "is a" relationship, or just code reuse? |
| Polymorphism | Can I add a new kind of thing without editing the code that uses it? |

## Encapsulation: protect the invariants

An invariant is a rule that must always hold, such as "a parking spot holds at most one vehicle" or "a balance is never negative". Keep the data private and change it only through methods that check the rule.

```python
class Account:
    def __init__(self, owner: str) -> None:
        self.owner = owner
        self._balance = 0                 # leading underscore: private by convention

    @property
    def balance(self) -> int:             # read-only from outside
        return self._balance

    def deposit(self, amount: int) -> None:
        if amount <= 0:
            raise ValueError("deposit must be positive")
        self._balance += amount

    def withdraw(self, amount: int) -> None:
        if amount > self._balance:
            raise ValueError("insufficient funds")
        self._balance -= amount
```

Python does not enforce private fields. Say so if asked: the underscore is a contract, and `@property` without a setter makes the field read-only to callers. In Java you would write `private int balance;` and the compiler enforces it.

Step through it: watch the guard turn a bad withdrawal away, then see what happens when code skips the methods.

```scene
oop-encapsulation
```

## Abstraction: a small public surface

Callers should see what a class does, not how. `ParkingLot.park(vehicle) -> Ticket` is an abstraction; a caller that has to pick a floor, scan spots and set flags is not using one. A good test: could you swap the implementation (a list of spots for a heap of free spots) without changing any caller?

## Inheritance: only for "is a"

Use inheritance when the child truly is a kind of the parent and can be used anywhere the parent is (the Liskov rule, covered in SOLID). Do not use it to share a helper method.

```python
from abc import ABC, abstractmethod

class Vehicle(ABC):
    def __init__(self, plate: str) -> None:
        self.plate = plate

    @abstractmethod
    def size(self) -> int: ...           # every vehicle must say how much room it needs

class Bike(Vehicle):
    def size(self) -> int:
        return 1

class Car(Vehicle):
    def size(self) -> int:
        return 2
```

`Vehicle("X")` raises `TypeError`, because `size` is abstract. That is how Python gives you a Java-style abstract class.

## Polymorphism: one call, many behaviours

The caller works with the base type, and each subclass answers in its own way. A new vehicle type needs a new class, not an edit to the parking code.

```python
def spots_needed(vehicles: list[Vehicle]) -> int:
    return sum(v.size() for v in vehicles)   # no isinstance checks, no if/elif chain
```

A chain of `if isinstance(v, Car) ... elif isinstance(v, Bike)` in calling code is the classic smell an interviewer looks for. Each new type would mean editing that chain.

Step through one call to `spots_needed`, then add a Truck and see what the caller has to change.

```scene
oop-polymorphism
```

## Python and Java side by side

| Idea | Python | Java |
| --- | --- | --- |
| Private field | `self._x` (convention) | `private int x;` (enforced) |
| Read-only field | `@property` with no setter | getter, no setter; or `final` |
| Abstract class | `class A(ABC)` with `@abstractmethod` | `abstract class A` |
| Interface | `ABC` or `typing.Protocol` | `interface` |
| Value object | `@dataclass(frozen=True)` | `record` (Java 16+) |

## Check yourself (5 minutes)

- Why is `account._balance = -50` from outside a design problem, even though Python allows it?
- Give one case where inheritance is wrong and composition is right. (Next chapter.)
- Rewrite an `if/elif` on a type field into polymorphic classes.
