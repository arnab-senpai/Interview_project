---
id: lld-oop-pillars
title: "OOP pillars, learned on a parking lot"
track: lld
kind: chapter
format: lesson
minutes: 60
summary: "Why classes exist, and the four pillars (encapsulation, abstraction, inheritance, polymorphism) learned by fixing a small parking-lot script that breaks as it grows."
sources:
  - { title: "Python docs, classes", url: "https://docs.python.org/3/tutorial/classes.html" }
  - { title: "Python docs, abc: abstract base classes", url: "https://docs.python.org/3/library/abc.html" }
  - { title: "Python docs, dataclasses", url: "https://docs.python.org/3/library/dataclasses.html" }
  - { title: "Eric Freeman and Elisabeth Robson, Head First Design Patterns (2nd ed., O'Reilly, 2020), for the teaching approach" }
lastVerified: 2026-12-09
---

## Before you start

This lesson is for you if you can write Python functions, lists and dicts, but classes still feel like ceremony. By the end you will know why each of the four OOP pillars exists, because you will watch a small program break without it.

The LLD lessons in weeks 1 to 4 share one running example: **CityPark**, the parking lot of a shopping mall. You will meet it again in SOLID, in Strategy and Observer, and in the week 3 parking lot problem. Learning one small world well is easier than learning a new one in every lesson.

How to read it: in order, once, with a Python file open. When a box says **Think first**, stop and write your answer before reading on. Guessing wrong is fine; it is how the idea sticks. The **Interview notes** switch at the top shows the short version for revision.

## The situation: CityPark's first script

CityPark has 4 spots. A spot has a size: 1 fits a bike, 2 fits a car, 4 fits a truck. A vehicle can use any free spot that is big enough. The first version of the gate software was written in an afternoon, with dicts and functions:

```python
spots = [
    {"id": "A1", "size": 1, "plate": None},
    {"id": "A2", "size": 2, "plate": None},
    {"id": "A3", "size": 2, "plate": None},
    {"id": "B1", "size": 4, "plate": None},
]

def size_needed(vehicle_type: str) -> int:
    if vehicle_type == "bike":
        return 1
    elif vehicle_type == "car":
        return 2
    raise ValueError(f"unknown vehicle {vehicle_type!r}")

def park(plate: str, vehicle_type: str) -> str:
    need = size_needed(vehicle_type)
    for spot in spots:
        if spot["plate"] is None and spot["size"] >= need:
            spot["plate"] = plate
            return spot["id"]
    raise ValueError("lot full")

assert park("KA-01", "car") == "A2"
assert park("KA-02", "bike") == "A1"
```

It works, and for a 4-spot lot it is fine. Nothing in this lesson says this code was wrong on day one. The trouble starts when the code grows and more people touch it.

## What goes wrong as it grows

Over the next month, three things happen at CityPark.

**Monday: a second gate.** A colleague writes the exit gate. To free a spot, their code does `spots[1]["plate"] = None`. To fix a mistake one evening, someone runs `spots[2]["plate"] = "KA-09"` by hand, on a spot that already holds a car. Nothing stops it. The rule "a spot holds at most one car" lives only in `park()`, and anyone can walk around it:

```python
spots[2]["plate"] = "KA-07"      # parked properly earlier
spots[2]["plate"] = "KA-09"      # someone writes straight into the dict
assert spots[2]["plate"] == "KA-09"   # KA-07's car is still there, but the system forgot it
```

**Wednesday: billing wants free spot counts.** The billing team writes its own loop over `spots`, and so does the display board team. Now three places know that spots are a list of dicts with a `"plate"` key. When you want to change the list to something faster, you have to find and fix all three.

**Friday: trucks.** Adding trucks means another `elif` in `size_needed`, and the billing team's price function has its own `if vehicle_type == "car"` chain that also needs a branch. Miss one and a truck is charged as a bike.

:::think
Before reading on: which of the three problems worries you most, and why? Write one sentence. Then guess what single change to the code would have prevented the Monday bug.
:::

Each of those three problems is the reason one of the four OOP pillars exists:

| Problem at CityPark | Pillar that fixes it | The question it answers |
| --- | --- | --- |
| Anyone can write any plate into any spot | Encapsulation | Can outside code put this thing in a broken state? |
| Every team loops over the raw list | Abstraction | Can a caller use this without knowing how it works inside? |
| Every new vehicle type edits several if/elif chains | Inheritance and polymorphism | Can I add a new kind of thing without editing the code that uses it? |

## Classes in two minutes

You need four words before the fixes. A **class** is a blueprint: it says what data a thing has and what it can do. An **object** (also called an **instance**) is one thing built from that blueprint. Its data are **attributes**, and the functions that belong to it are **methods**.

```python
class Counter:
    def __init__(self) -> None:      # runs once, when an object is built
        self.count = 0               # self is "this object"; count is an attribute

    def click(self) -> None:         # a method: a function that belongs to the object
        self.count += 1

a = Counter()                        # one object
b = Counter()                        # another, with its own count
a.click()
a.click()
assert (a.count, b.count) == (2, 0)
```

`__init__` sets up a new object. `self` is how a method reaches the object it was called on, so `a.click()` changes `a` and not `b`. That is all the syntax this lesson needs.

## Encapsulation: the spot guards its own rule

The Monday bug happened because the data (the plate) and the rule that protects it (only park in a free spot) lived in different places. Encapsulation puts them together: the data becomes private to an object, and the only way to change it is through methods that check the rule.

A rule that must always be true, such as "a spot holds at most one car", has a name: an **invariant**. Encapsulation is how a class keeps its invariants true.

**Step 1: put the data inside a class and mark it private.** In Python, a leading underscore (`_plate`) means "private, do not touch from outside". It is a convention, not a lock.

**Step 2: change it only through methods that check the rule.**

**Step 3: let callers read it through a property with no setter.** `@property` makes `plate` look like an attribute to readers, but `spot.plate = "X"` raises an error because there is no setter.

```python
class Spot:
    def __init__(self, spot_id: str, size: int) -> None:
        self.spot_id = spot_id
        self.size = size
        self._plate: str | None = None       # private: change it only through park and leave

    @property
    def plate(self) -> str | None:            # read-only from outside
        return self._plate

    @property
    def free(self) -> bool:
        return self._plate is None

    def park(self, plate: str) -> None:
        if self._plate is not None:
            raise ValueError(f"spot {self.spot_id} already holds {self._plate}")
        self._plate = plate

    def leave(self) -> str:
        if self._plate is None:
            raise ValueError(f"spot {self.spot_id} is already empty")
        plate, self._plate = self._plate, None
        return plate

a2 = Spot("A2", 2)
a2.park("KA-07")
try:
    a2.park("KA-09")                          # the Monday bug, now refused
except ValueError as e:
    assert "already holds KA-07" in str(e)
assert a2.plate == "KA-07"
```

Step through it: watch the guard turn the second car away, then see what happens when code skips the methods.

```scene
oop-encapsulation
```

Notice two things. The rule lives in one place, so it cannot be forgotten by a second gate. And `leave()` checks a rule too (you cannot empty an empty spot), which the dict version never did.

## Abstraction: callers ask, the lot decides

The Wednesday problem was that every team knew the lot was "a list of dicts with a plate key". Abstraction hides that. Callers get a small set of methods that say **what** they can do (park, leave, count free spots) and nothing about **how** it is done.

The test of a good abstraction: can you change the inside without changing any caller? Here is a lot with a simple inside, a list of spots searched in order:

```python
class ParkingLot:
    def __init__(self, spots: list[Spot]) -> None:
        self._spots = spots                   # how spots are stored is the lot's business

    def park(self, plate: str, size_needed: int) -> str:
        for spot in self._spots:
            if spot.free and spot.size >= size_needed:
                spot.park(plate)
                return spot.spot_id
        raise ValueError("lot full")

    def free_count(self) -> int:
        return sum(1 for s in self._spots if s.free)

def city_park() -> list[Spot]:
    return [Spot("A1", 1), Spot("A2", 2), Spot("A3", 2), Spot("B1", 4)]

lot = ParkingLot(city_park())
assert lot.park("KA-01", 2) == "A2"
assert lot.free_count() == 3
```

Now CityPark grows to 2,000 spots and scanning the list gets slow. You replace the inside with a dict of free spots grouped by size. The caller's code below is identical, and its results are the same:

```python
class FasterParkingLot:
    """Same methods as ParkingLot; keeps free spots grouped by size instead of scanning them all."""

    def __init__(self, spots: list[Spot]) -> None:
        self._free: dict[int, list[Spot]] = {}
        for s in spots:
            self._free.setdefault(s.size, []).append(s)

    def park(self, plate: str, size_needed: int) -> str:
        for size in sorted(self._free):       # smallest spot that fits first
            if size >= size_needed and self._free[size]:
                spot = self._free[size].pop(0)
                spot.park(plate)
                return spot.spot_id
        raise ValueError("lot full")

    def free_count(self) -> int:
        return sum(len(group) for group in self._free.values())

lot = FasterParkingLot(city_park())
assert lot.park("KA-01", 2) == "A2"           # the caller did not change
assert lot.free_count() == 3
```

Encapsulation and abstraction are easy to mix up. Encapsulation protects an object's data from misuse. Abstraction gives callers a simple view so they do not depend on the details. A class usually does both at once, as `ParkingLot` does.

## Inheritance: a Car is a Vehicle

The Friday problem was the vehicle types. So far a vehicle is a string and the caller works out its size with `if/elif`. Let us give vehicles a class. Bikes, cars and trucks have something in common (every vehicle has a plate and a size), and each fills in its size differently. That shared shape is what inheritance is for.

**Step 1: write the parent with the shared part.** `Vehicle` holds the plate. It also promises that every vehicle can answer `size()`, without saying how. A method with no body that children must fill in is **abstract**, and a class with an abstract method cannot be built on its own.

**Step 2: write a child per kind.** `class Car(Vehicle)` means a Car **is a** Vehicle: it gets the plate for free and fills in `size()`.

```python
from abc import ABC, abstractmethod

class Vehicle(ABC):
    def __init__(self, plate: str) -> None:
        self.plate = plate

    @abstractmethod
    def size(self) -> int: ...                # every vehicle must say how much room it needs

class Bike(Vehicle):
    def size(self) -> int:
        return 1

class Car(Vehicle):
    def size(self) -> int:
        return 2

try:
    Vehicle("KA-00")                          # not allowed: Vehicle is abstract
except TypeError:
    pass
assert Car("KA-01").size() == 2 and Car("KA-01").plate == "KA-01"
```

Use inheritance only when "is a" is true and the child can be used anywhere the parent is. A Car is a Vehicle: good. Here is the classic misuse, which a fresher writes to save typing:

```python
class LazyLot(list):                          # "a lot is a list of spots", so inherit from list?
    pass

lazy = LazyLot(city_park())
lazy.append(Spot("X9", 2))                    # anyone can add spots
lazy.clear()                                  # or delete them all, with no rule checked
assert len(lazy) == 0
```

`LazyLot` inherited every list method, including `append`, `remove` and `clear`, so the encapsulation from the last section is gone. A parking lot **has** spots; it is not a list. When the honest sentence is "has a", hold the thing in an attribute instead (`self._spots`, as `ParkingLot` does). That idea is called composition, and it is the whole of the next lesson.

## Polymorphism: one call, many behaviours

Now the payoff. The lot no longer asks "what type is this vehicle?". It asks the vehicle for its size, and each kind of vehicle answers in its own way. One call, `vehicle.size()`, many behaviours: that is **polymorphism** (Greek for "many shapes").

```python
def spots_needed(vehicles: list[Vehicle]) -> int:
    return sum(v.size() for v in vehicles)    # no isinstance checks, no if/elif chain

class Truck(Vehicle):                         # added on Friday: a new class, nothing else edited
    def size(self) -> int:
        return 4

assert spots_needed([Bike("KA-01"), Car("KA-02"), Car("KA-03")]) == 5
assert spots_needed([Truck("KA-04")]) == 4
```

The Friday change is now one new class. `spots_needed` was not edited. Neither would the lot's `park` be, if it took a `Vehicle` and asked `vehicle.size()`. Python decides which `size()` to run by looking at the object's own class at the moment of the call, so the caller never checks types.

Step through one call to `spots_needed`, then add a Truck and see what the caller has to change.

```scene
oop-polymorphism
```

A chain of `if isinstance(v, Car) ... elif isinstance(v, Bike)` in code that uses vehicles is the classic smell interviewers look for. Every new type would mean editing that chain, in every place it was copied.

## All four together

Here is CityPark with all four pillars in about 30 lines, using the classes above. Read it and name the pillar at work on each marked line.

```python
class CityPark:
    def __init__(self, spots: list[Spot]) -> None:
        self._spots = spots                                  # encapsulation: callers never see the list
        self._where: dict[str, Spot] = {}                    # plate -> spot, for a fast exit

    def enter(self, vehicle: Vehicle) -> str:                # abstraction: callers say what, not how
        for spot in self._spots:
            if spot.free and spot.size >= vehicle.size():    # polymorphism: each vehicle answers
                spot.park(vehicle.plate)                     # encapsulation: the spot checks its rule
                self._where[vehicle.plate] = spot
                return spot.spot_id
        raise ValueError("lot full")

    def exit(self, plate: str) -> str:
        spot = self._where.pop(plate)
        spot.leave()
        return spot.spot_id

mall = CityPark(city_park())
assert mall.enter(Truck("KA-04")) == "B1"                    # inheritance: Truck is a Vehicle
assert mall.enter(Car("KA-02")) == "A2"
assert mall.exit("KA-04") == "B1"
assert mall.enter(Bike("KA-05")) == "A1"
```

:::qa
? Isn't all this more code than the dict version?
Yes, at first. The dict version was about 20 lines; this is about 60. You pay that once. The dict version charges you every time the code changes or someone new touches it, which in a real codebase is every week.
? Python doesn't really make `_plate` private. So what's the point?
The underscore is a contract between programmers: "this is not part of the public surface, do not rely on it". Linters and reviewers flag code that breaks it. Java's `private` is enforced by the compiler; in Python the discipline is yours. In an interview, say exactly that if asked.
? When should I use a class, and when is a function fine?
Use a class when some data and the rules about it belong together and must stay consistent (a spot and its "one car" rule). A pure calculation with no state to protect, such as adding up sizes, is fine as a function.
? Isn't abstraction the same as encapsulation?
They overlap but answer different questions. Encapsulation: can outsiders break my data? Abstraction: do callers need to know how I work inside? `FasterParkingLot` changed its inside without changing callers; that is abstraction. `Spot` refusing a second car is encapsulation.
? Should I always use inheritance when two classes share code?
No. Share code through inheritance only when "is a" is true and the child works anywhere the parent does. If the honest sentence is "has a" or "uses a", hold the other object in an attribute. `LazyLot(list)` showed what goes wrong.
? What does `ABC` add? Couldn't `Vehicle` be a plain class?
It could, but then `Vehicle("X")` would work and its `size()` would do nothing. With `ABC` and `@abstractmethod`, Python refuses to build a Vehicle that has not said its size, so a forgotten method fails loudly at the start, not quietly later.
:::

## When the pillars are overkill

A 50-line script that runs once does not need four classes. The pillars pay off when code lives long, changes often, or is touched by several people, which is exactly what an LLD interview asks you to design for. Their cost is more names and more files. Keep hierarchies shallow (one or two levels) and do not create a class for something that has no rule to protect and no behaviour of its own.

:::exercise Finish the ticket
CityPark needs a `Ticket`. Its invariant: a ticket is closed at most once, and its fee is only known after it is closed. Finish the class below so that the asserts pass. Do not let callers set `fee` directly.

The tests you are aiming for: closing with a fee of 100 sets `fee` to 100; closing again raises `ValueError`; `ticket.fee = 5` raises `AttributeError`.
--- starter python
```python
class Ticket:
    def __init__(self, plate: str, spot_id: str) -> None:
        self.plate = plate
        self.spot_id = spot_id
        self._fee: int | None = None

    @property
    def closed(self) -> bool:
        ...   # your code

    def close(self, fee: int) -> None:
        ...   # your code: refuse a negative fee, refuse a second close
```
--- examples
```python
def test_close_sets_the_fee():
    """Closing with a fee of 100 sets fee to 100"""
    t = Ticket("KA-01", "A2")
    t.close(100)
    assert t.closed and t.fee == 100
```
--- tests
```python
def test_a_new_ticket_is_open_with_no_fee():
    """A new ticket is open and has no fee yet"""
    t = Ticket("KA-01", "A2")
    assert not t.closed and t.fee is None

def test_a_second_close_is_refused():
    """Closing twice raises ValueError and keeps the first fee"""
    t = Ticket("KA-01", "A2")
    t.close(100)
    try:
        t.close(50)
    except ValueError:
        assert t.fee == 100
        return
    raise AssertionError("a second close must raise ValueError")

def test_a_negative_fee_is_refused():
    """A negative fee is refused and the ticket stays open"""
    t = Ticket("KA-01", "A2")
    try:
        t.close(-5)
    except ValueError:
        assert not t.closed
        return
    raise AssertionError("a negative fee must raise ValueError")

def test_fee_is_read_only():
    """Setting fee directly raises AttributeError"""
    t = Ticket("KA-01", "A2")
    try:
        t.fee = 5
    except AttributeError:
        return
    raise AssertionError("fee must be read-only")

def test_a_free_stay_still_closes():
    """A fee of 0 closes the ticket"""
    t = Ticket("KA-01", "A2")
    t.close(0)
    assert t.closed and t.fee == 0
```
--- checks
has-method Ticket close
--- hint
`closed` is true when `_fee` is not `None`. Which pillar keeps `fee` read-only?
--- hint
Add a `fee` property with no setter, the same way `Spot.plate` works.
--- answer
```python
class Ticket:
    def __init__(self, plate: str, spot_id: str) -> None:
        self.plate = plate
        self.spot_id = spot_id
        self._fee: int | None = None

    @property
    def closed(self) -> bool:
        return self._fee is not None

    @property
    def fee(self) -> int | None:
        return self._fee

    def close(self, fee: int) -> None:
        if fee < 0:
            raise ValueError("fee cannot be negative")
        if self.closed:
            raise ValueError("ticket already closed")
        self._fee = fee

t = Ticket("KA-01", "A2")
t.close(100)
assert t.closed and t.fee == 100
try:
    t.close(50)
    raise AssertionError("a second close must fail")
except ValueError:
    pass
try:
    t.fee = 5                                 # no setter
    raise AssertionError("fee must be read-only")
except AttributeError:
    pass
```
:::

:::exercise A new domain: the library
A small library lends books. Write it from scratch with the same four ideas. A `Book` has a title and a number of copies; you cannot borrow a book with no copies left, and you cannot return more copies than the library owns. Members are of two kinds: a `Student` may hold 2 books at once and a `Staff` member may hold 5. A `Library.lend(member, book)` refuses a loan over the member's limit. Adding a third member type later must not edit `Library`.

Fill in the classes in the editor; the tests call these names.
--- starter python
```python
class Book:
    def __init__(self, title: str, copies: int) -> None:
        ...   # your code

    @property
    def available(self) -> int:
        ...   # your code

    def take(self) -> None:
        ...   # your code: refuse when no copies are left

    def give_back(self) -> None:
        ...   # your code: refuse returning more copies than the library owns

class Member(ABC):
    def __init__(self, name: str) -> None:
        self.name = name
        self.books: list[Book] = []

    @abstractmethod
    def limit(self) -> int: ...

class Student(Member):
    ...   # your code: may hold 2 books

class Staff(Member):
    ...   # your code: may hold 5 books

class Library:
    def lend(self, member: Member, book: Book) -> None:
        ...   # your code: refuse a loan over the member's limit
```
--- examples
```python
def test_a_loan_takes_a_copy():
    """Lending a book takes one copy and gives it to the member"""
    sql, asha = Book("SQL basics", 2), Student("Asha")
    Library().lend(asha, sql)
    assert sql.available == 1 and asha.books == [sql]
```
--- tests
```python
def _refused(fn):
    try:
        fn()
    except ValueError:
        return True
    return False

def test_no_copies_left():
    """A book with no copies left cannot be lent"""
    lib, sql = Library(), Book("SQL basics", 1)
    lib.lend(Student("Asha"), sql)
    assert _refused(lambda: lib.lend(Staff("Ravi"), sql))

def test_student_limit_is_two():
    """A student may hold 2 books, not 3"""
    lib, asha = Library(), Student("Asha")
    lib.lend(asha, Book("A", 3))
    lib.lend(asha, Book("B", 3))
    third = Book("C", 3)
    assert _refused(lambda: lib.lend(asha, third))
    assert third.available == 3

def test_staff_limit_is_five():
    """Staff may hold 5 books, not 6"""
    lib, ravi = Library(), Staff("Ravi")
    for t in "ABCDE":
        lib.lend(ravi, Book(t, 1))
    assert _refused(lambda: lib.lend(ravi, Book("F", 1)))

def test_give_back_is_guarded():
    """A copy can come back, but not more copies than the library owns"""
    b = Book("Graphs", 1)
    b.take()
    b.give_back()
    assert b.available == 1
    assert _refused(b.give_back)

def test_available_is_read_only():
    """available cannot be set from outside"""
    b = Book("Graphs", 1)
    try:
        b.available = 9
    except AttributeError:
        return
    raise AssertionError("available must be read-only")
```
--- checks
implements Student Member
implements Staff Member
no-type-check Library
--- change
The library opens to visitors: a `Guest` member may hold 1 book. Add it without editing `Library`.
--- change tests
```python
def test_guest_holds_one():
    """A guest may hold 1 book, not 2"""
    lib, g = Library(), Guest("Visitor")
    lib.lend(g, Book("A", 1))
    try:
        lib.lend(g, Book("B", 1))
    except ValueError:
        return
    raise AssertionError("a guest may hold only 1 book")
```
--- change answer
```python
class Guest(Member):
    def limit(self) -> int:
        return 1
```
--- hint
`Book` guards copies (encapsulation). `Member` is an abstract class with `limit()`; `Student` and `Staff` fill it in (inheritance). `Library.lend` asks `member.limit()` and never checks the type (polymorphism).
--- answer
```python
class Book:
    def __init__(self, title: str, copies: int) -> None:
        self.title = title
        self._owned = copies
        self._available = copies

    @property
    def available(self) -> int:
        return self._available

    def take(self) -> None:
        if self._available == 0:
            raise ValueError(f"no copies of {self.title} left")
        self._available -= 1

    def give_back(self) -> None:
        if self._available == self._owned:
            raise ValueError(f"all copies of {self.title} are already in")
        self._available += 1

class Member(ABC):
    def __init__(self, name: str) -> None:
        self.name = name
        self.books: list[Book] = []

    @abstractmethod
    def limit(self) -> int: ...

class Student(Member):
    def limit(self) -> int:
        return 2

class Staff(Member):
    def limit(self) -> int:
        return 5

class Library:
    def lend(self, member: Member, book: Book) -> None:
        if len(member.books) >= member.limit():
            raise ValueError(f"{member.name} already has {member.limit()} books")
        book.take()
        member.books.append(book)

lib, sql = Library(), Book("SQL basics", 1)
asha = Student("Asha")
lib.lend(asha, sql)
assert sql.available == 0
try:
    lib.lend(Staff("Ravi"), sql)
    raise AssertionError("no copies are left")
except ValueError:
    pass
lib.lend(asha, Book("Graphs", 3))
try:
    lib.lend(asha, Book("Heaps", 3))
    raise AssertionError("a student may hold 2")
except ValueError:
    pass
```
:::

## Your design toolbox

Each LLD lesson adds a line or two. After this one:

- Keep data and the rules that protect it in the same class; change the data only through methods that check the rules.
- Give callers a small set of "what" methods, so the "how" can change freely.
- Inherit only for a true "is a". For "has a", hold the object in an attribute.
- Ask objects to do things in their own way instead of checking their type.

## Interview notes

An LLD round is graded on whether your classes are easy to change. Each pillar answers one question the interviewer asks while reading your code:

| Pillar | The question it answers |
| --- | --- |
| Encapsulation | Can something outside this class put it in a broken state? |
| Abstraction | Can a caller use this without knowing how it works? |
| Inheritance | Is this really an "is a" relationship, or just code reuse? |
| Polymorphism | Can I add a new kind of thing without editing the code that uses it? |

**Encapsulation:** keep data private, change it only through methods that check the invariant. Python's underscore is a convention and `@property` without a setter makes a field read-only; Java's `private` is enforced. Say so if asked.

**Abstraction:** `ParkingLot.park(vehicle) -> Ticket` is an abstraction; a caller that picks a floor, scans spots and sets flags is not using one. Test: could you swap a list of spots for a heap of free spots without changing any caller?

**Inheritance:** only for "is a", where the child works anywhere the parent does (the Liskov rule, in SOLID). Not for sharing a helper. `Vehicle(ABC)` with an `@abstractmethod` raises `TypeError` if built directly.

**Polymorphism:** the caller works with the base type and each subclass answers its own way. An `if isinstance(...) elif ...` chain in calling code is the smell interviewers look for.

| Idea | Python | Java |
| --- | --- | --- |
| Private field | `self._x` (convention) | `private int x;` (enforced) |
| Read-only field | `@property` with no setter | getter, no setter; or `final` |
| Abstract class | `class A(ABC)` with `@abstractmethod` | `abstract class A` |
| Interface | `ABC` or `typing.Protocol` | `interface` |
| Value object | `@dataclass(frozen=True)` | `record` (Java 16+) |

Check yourself: why is `spot._plate = "X"` from outside a design problem even though Python allows it? Give one case where inheritance is wrong and composition is right. Rewrite an `if/elif` on a type field into polymorphic classes.
