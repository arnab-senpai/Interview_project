---
id: lld-uml-class-diagrams
title: "UML class diagrams: from requirements to a picture"
track: lld
kind: chapter
format: lesson
minutes: 45
summary: "Read and draw the class diagrams an LLD round expects: one class box, the six relationship lines and the Python that makes each, multiplicity, and a worked CityPark diagram built in three passes."
sources:
  - { title: "OMG Unified Modeling Language specification 2.5.1", url: "https://www.omg.org/spec/UML/2.5.1" }
  - { title: "Martin Fowler, UML Distilled (3rd ed., Addison-Wesley, 2003)" }
  - { title: "Mermaid docs, class diagrams", url: "https://mermaid.js.org/syntax/classDiagram.html" }
lastVerified: 2026-12-09
---

## Before you start

You need the two earlier lessons: classes and inheritance from the OOP pillars, and "has a" from interfaces and composition. This lesson teaches you to draw those ideas as a picture, which is how every LLD round starts.

You will not learn all of UML. UML has 14 kinds of diagram; an interview uses two of them, a little: the **class diagram** (what classes exist and how they relate) and the **sequence diagram** (the order of calls in one flow). Everything here is in service of those two.

## The situation: explain CityPark in two minutes

Picture minute 10 of an LLD round. You have agreed the requirements for CityPark and you start explaining your design out loud: "There's a parking lot, it has floors, each floor has spots, a spot can hold one vehicle, vehicles are bikes, cars or trucks, when a vehicle enters we create a ticket that points at the spot, and receipts go out through a notifier that has a channel..."

By the fifth "has" the interviewer has lost track, and so have you. They say: "Can you draw it?"

:::think
Before reading on: on paper, draw CityPark from the paragraph above any way you like, in two minutes. Keep it. At the end of the lesson, compare it with the worked diagram.
:::

A class diagram is that drawing with agreed symbols, so the interviewer reads it the same way you meant it. Its job in the round is to let them agree with your shape **before** you spend 40 minutes coding it. It is a map, not a specification: main classes, what each owns, how they connect. No getters, setters or private helpers.

## One class box

A class is a box with three parts: the name, the attributes, and the methods. Here is the `Spot` class from the pillars lesson, and the box it becomes:

```python
class Spot:
    def __init__(self, spot_id: str, size: int) -> None:
        self.spot_id = spot_id
        self.size = size
        self._plate: str | None = None

    def park(self, plate: str) -> None:
        if self._plate is not None:
            raise ValueError("spot taken")
        self._plate = plate

    def leave(self) -> str:
        plate, self._plate = self._plate, None
        return plate or ""

s = Spot("A2", 2)
s.park("KA-01")
assert s.leave() == "KA-01"
```

```text
+-----------------------------+
| Spot                        |
+-----------------------------+
| + spot_id: str              |
| + size: int                 |
| - plate: str | None         |
+-----------------------------+
| + park(plate: str)          |
| + leave(): str              |
+-----------------------------+
```

`+` means public and `-` means private (our `_plate`). Write `name: type` for attributes and `name(params): return type` for methods. Mark an abstract class or method in italics, or write `<<abstract>>` above the name; an interface gets `<<interface>>`. In an interview, list only the attributes and methods that explain the design.

## The six relationship lines, from code

Every line on a class diagram is a sentence about the code. Learn each one from the Python that makes it, and you will never mix them up. All six in one runnable file:

```python
from abc import ABC, abstractmethod

# 1. Inheritance: Car IS A Vehicle.
class Vehicle(ABC):
    def __init__(self, plate: str) -> None:
        self.plate = plate

    @abstractmethod
    def size(self) -> int: ...

class Car(Vehicle):
    def size(self) -> int:
        return 2

# 2. Realisation: EmailChannel IMPLEMENTS the Channel interface.
class Channel(ABC):
    @abstractmethod
    def send(self, to: str, text: str) -> str: ...

class EmailChannel(Channel):
    def send(self, to: str, text: str) -> str:
        return f"email to {to}: {text}"

# 3. Composition: a Floor OWNS its spots. It creates them, and they go when it goes.
class Floor:
    def __init__(self, number: int, sizes: list[int]) -> None:
        self.number = number
        self.spots = [Spot(f"{number}-{i}", size) for i, size in enumerate(sizes)]

# 4. Aggregation: a Notifier HAS a channel it was given. The channel lives on without it.
class Notifier:
    def __init__(self, channel: Channel) -> None:
        self.channel = channel

# 5. Association: a Ticket KNOWS its spot, but neither owns the other.
class Ticket:
    def __init__(self, plate: str, spot: Spot) -> None:
        self.plate = plate
        self.spot = spot

# 6. Dependency: a FeeCalculator USES a Ticket only during one call. No attribute holds it.
class FeeCalculator:
    def fee(self, ticket: Ticket, hours: int) -> int:
        return 50 * hours if ticket.spot.size >= 2 else 20 * hours

floor = Floor(0, [1, 2, 2])
email = EmailChannel()
a, b = Notifier(email), Notifier(email)          # one channel shared by two notifiers
t = Ticket("KA-01", floor.spots[1])
assert FeeCalculator().fee(t, 3) == 150 and a.channel is b.channel
```

And the lines they become:

| # | Relationship | How the line looks | Read it as | The code that makes it |
| --- | --- | --- | --- | --- |
| 1 | Inheritance | solid line, hollow triangle at the parent | "is a" | `class Car(Vehicle)` |
| 2 | Realisation | dashed line, hollow triangle at the interface | "implements" | `class EmailChannel(Channel)` where Channel is all abstract |
| 3 | Composition | solid line, filled diamond at the owner | "owns; the part dies with it" | the owner **creates** the part in `__init__` |
| 4 | Aggregation | solid line, hollow diamond at the owner | "has; the part lives on its own" | the part is **passed in** and may be shared |
| 5 | Association | plain solid line, arrow shows who knows whom | "knows about" | an attribute pointing at another object it does not own |
| 6 | Dependency | dashed arrow | "uses for a moment" | a method parameter or local variable only |

Inheritance, composition and association cover most interview diagrams. The pair that confuses everyone is composition versus aggregation.

:::think
Before reading on: if CityPark is closed and its `ParkingLot` object is deleted, what happens to its floors? And if a `Notifier` is deleted, what happens to the email channel it held? Which of the two is composition?
:::

The test is the life cycle. Floors are created by their parking lot and mean nothing without it: delete the lot and the floors go too, so **composition** (filled diamond). The email channel was built outside, may be shared by other notifiers, and survives when one notifier is deleted, so **aggregation** (hollow diamond). The code tells you: who called the constructor?

## Multiplicity: how many on each end

Each end of a line can carry a number that says how many objects take part:

| Write | Means | In code it is usually |
| --- | --- | --- |
| `1` | exactly one | a required attribute |
| `0..1` | none or one | an attribute that may be `None` |
| `*` or `0..*` | any number, maybe none | a list or dict that may be empty |
| `1..*` | at least one | a list that must not be empty |

Read a line from one end to the other: "a `Floor` has `1..*` spots; a spot is on exactly `1` floor".

```text
ParkingLot 1 <filled diamond>---- 1..* Floor 1 <filled diamond>---- 1..* Spot
Spot 1 ---- 0..1 Vehicle            (a spot holds at most one vehicle)
```

Multiplicity is where diagrams catch real bugs. `Spot 1 ---- 0..1 Vehicle` says a spot never holds two vehicles, the same invariant `Spot.park` enforces in code. If the diagram said `*`, the interviewer would ask why.

## Worked example: CityPark in three passes

Nobody draws the final diagram in one go. Here is the habit to copy: three quick passes, each one adding a layer. The requirements we agreed:

> A multi-floor lot. Vehicles (bikes, cars, trucks) enter at a gate, get a ticket naming their spot, and pay by the hour on exit. A spot fits one vehicle of its size or smaller. Drivers get a receipt by email or SMS.

**Pass 1: nouns become candidates, then cut.** Underline every noun, then decide what each one is.

| Noun | Decision | Why |
| --- | --- | --- |
| lot | class `ParkingLot` | has behaviour: enter, exit |
| floor | class `Floor` | owns spots, has a number |
| vehicle, bike, car, truck | `Vehicle` with 3 subclasses | each answers its own size |
| gate | drop for now | no rule of its own yet; a method `enter()` is enough |
| ticket | class `Ticket` | ties a plate, a spot and times together |
| spot | class `Spot` | guards "one vehicle" |
| size | attribute of `Spot`, method of `Vehicle` | a number, not a thing with behaviour |
| hour | attribute of `Ticket` (entry and exit times) | data |
| receipt | `Notifier` with a `Channel` | the composition from last lesson |
| email, SMS | `EmailChannel`, `SmsChannel` | implement `Channel` |

Verbs become methods: "enter" becomes `ParkingLot.enter(vehicle)`, "pay" becomes `ParkingLot.exit(ticket)`, "fits" becomes a check inside `Spot.park`.

**Pass 2: draw the relationships.** For each pair that talks, ask the questions from the table: is a, owns, has, knows, or uses.

**Pass 3: add multiplicity and the few methods that matter.**

```text
Legend:  ◆── composition   ◇── aggregation   ──> ▲ ▼ association (arrow points at the one that is known)
         △ hollow triangle on a solid line: inheritance;  ◁┄┄ dashed: realisation

                  <<abstract>> Vehicle
                  + plate: str
                  + size(): int
                    △       △       △
                    │       │       │
                  Bike     Car    Truck

ParkingLot 1 ◆──── 1..* Floor 1 ◆──── 1..* Spot 1 ────> 0..1 Vehicle
+ enter(v): Ticket                         + park(plate)
+ exit(t): int                             + leave(): str
   │ 1                                        ▲ 1
   │ issues                                   │ is for
   ▼ *                                        │
Ticket * ─────────────────────────────────────┘
+ plate, entered, exited

Notifier 1 ◇──── 1 <<interface>> Channel ◁┄┄┄ EmailChannel, SmsChannel
+ notify(to, text)   + send(to, text)
```

Compare it with the sketch you drew at the start. The usual differences: a gate drawn as a class with nothing to do, sizes drawn as classes, and no multiplicity. All three are fine on a first pass, which is the point of doing passes.

## Sequence diagram: one flow, in order

A class diagram shows **who** is connected. A sequence diagram shows **when** each call happens in one flow. Draw one when order matters: park a car, book a seat, pay. Objects go across the top, time runs down, one arrow per call, and the return comes back as a dashed or plain arrow.

```text
Driver        ParkingLot          Floor            Spot
  | enter(car)     |                 |                |
  |--------------->|                 |                |
  |                | find(size=2)    |                |
  |                |---------------->|                |
  |                |                 | park("KA-01")  |
  |                |                 |--------------->|
  |                |                 |<---------------|
  |                |<----------------| spot 0-1       |
  |<---------------| Ticket(KA-01, 0-1)               |
```

Reading it top to bottom tells the story: the lot asks a floor for a fitting spot, the floor asks the spot to take the car (and the spot checks its rule), and the ticket goes back to the driver. If two gates can run this at once, the sequence diagram is where you point and say "these two steps must happen as one; I will lock here".

## Typing diagrams instead of drawing them

In a shared doc or an online whiteboard you can type Mermaid, which many tools draw for you. The same CityPark core:

```text
classDiagram
  Vehicle <|-- Car
  Vehicle <|-- Bike
  Vehicle <|-- Truck
  ParkingLot "1" *-- "1..*" Floor
  Floor "1" *-- "1..*" Spot
  Spot "1" --> "0..1" Vehicle
  Ticket "*" --> "1" Spot
  Notifier o-- Channel
  Channel <|.. EmailChannel
```

`<|--` is inheritance, `<|..` realisation, `*--` composition, `o--` aggregation, `-->` association and `..>` dependency.

:::qa
? Do interviewers really check whether my diamond is filled or hollow?
Rarely as a test of notation. They check whether you know who owns what, because ownership decides who creates and deletes objects, and where locks go. Saying "the lot owns its floors" out loud matters more than the diamond.
? Composition here is not the same as "composition over inheritance" from the last lesson?
Close cousins. "Composition over inheritance" means building behaviour by holding parts. On a class diagram, "composition" is the strong kind of holding, where the owner creates the part and the part dies with it. The Notifier holding a passed-in channel is composition in the first sense and aggregation on the diagram.
? Association or dependency: how do I choose?
Look for an attribute. If the class keeps a reference in an attribute (`self.spot`), it is an association. If it only receives the object as a parameter and forgets it after the call, it is a dependency.
? How detailed should my diagram be?
Five to ten classes, their key methods and the lines between them, in five to seven minutes. If you are past minute 30 and still drawing, stop and code the main flow; working code beats a perfect diagram.
? Do I have to draw a sequence diagram?
Only when the order of calls is the point: concurrent booking, a payment flow, a request passing through several handlers. One flow is enough.
:::

## When not to draw

Skip private helpers, getters and setters, and plain data such as sizes and timestamps: they hide the shape. Do not draw every class you will write, only the ones that explain the design. Do not draw a sequence diagram for a flow with one call. The diagram's look-alike is the code itself: once the interviewer has agreed the shape, move on to code and keep the diagram as your map.

:::exercise Finish the payment lines
CityPark adds payments. Decide the relationship type and the multiplicity for each line. Use the code to decide, as in the six-lines table.

```python
class PaymentMethod(ABC):
    @abstractmethod
    def charge(self, paise: int) -> bool: ...

class Upi(PaymentMethod):
    def charge(self, paise: int) -> bool:
        return paise > 0

class Payment:
    def __init__(self, ticket: Ticket, method: PaymentMethod, paise: int) -> None:
        self.ticket = ticket
        self.method = method
        self.paise = paise

class Till:
    def __init__(self) -> None:
        self.payments: list[Payment] = []

    def take(self, ticket: Ticket, method: PaymentMethod, paise: int) -> Payment:
        p = Payment(ticket, method, paise)
        if not method.charge(paise):
            raise ValueError("payment refused")
        self.payments.append(p)
        return p

till = Till()
till.take(Ticket("KA-01", Floor(0, [2]).spots[0]), Upi(), 15000)
assert len(till.payments) == 1
```

Fill in: Upi to PaymentMethod; Till to Payment; Payment to Ticket; Payment to PaymentMethod. A ticket may be paid at most once.
--- hint
Who creates the `Payment` objects, and do they make sense without the till? Is `PaymentMethod` all abstract?
--- answer
| Line | Relationship | Multiplicity | Why |
| --- | --- | --- | --- |
| Upi to PaymentMethod | realisation (dashed, hollow triangle) | none | `PaymentMethod` is all abstract; Upi implements it |
| Till to Payment | composition (filled diamond at Till) | `1` till, `*` payments | the till creates each payment and keeps it in its own list |
| Payment to Ticket | association | `0..1` payment for `1` ticket | a payment knows its ticket; a ticket is paid at most once |
| Payment to PaymentMethod | association | `*` payments use `1` method | the method was passed in and is shared by many payments |
:::

:::exercise A new domain: the library
Draw the class diagram for a library: books, copies of each book, members, and loans. Use the three passes: nouns, relationships, multiplicity. Then check one rule against your diagram: can one copy be on two active loans at once? Your diagram should say no.
--- hint
A book (the title) is not the same as a copy (the thing on the shelf). Which one does a loan point at?
--- answer
```text
classDiagram
  Library "1" *-- "*" Book
  Book "1" *-- "1..*" Copy
  Library "1" o-- "*" Member
  Loan "*" --> "1" Member
  Loan "0..1" --> "1" Copy
  class Loan {
    +due: date
    +returned: bool
  }
```

The library owns its books, and a book owns its copies (composition: copies mean nothing without the book). Members are aggregated: they exist as people beyond the library's records. A loan is an association to one member and one copy. The `0..1` at the loan end of Loan to Copy says a copy is on at most one active loan, which answers the check.
:::

## Your design toolbox

Added in this lesson:

- Draw before you code, in passes: nouns, then relationships, then multiplicity.
- Decide ownership by asking who creates the object and whether it dies with its owner.
- Put your invariants on the diagram as multiplicity (`0..1` vehicle per spot).

## Interview notes

The diagram is a map, not a specification: main classes, what each owns, how they relate, in about 5 minutes, so the interviewer agrees with the shape before you code. Skip private helpers, getters and setters.

**One class:** name, attributes, methods; `+` public, `-` private; `<<abstract>>` or italics for abstract, `<<interface>>` for interfaces.

| Relationship | Line | Read it as | Example |
| --- | --- | --- | --- |
| Inheritance | solid line, hollow triangle at the parent | "is a" | Car to Vehicle |
| Realisation | dashed line, hollow triangle at the interface | "implements" | EmailChannel to Channel |
| Composition | solid line, filled diamond at the owner | "owns, and the part dies with it" | ParkingLot to Floor |
| Aggregation | solid line, hollow diamond at the owner | "has, but the part lives on its own" | Notifier to Channel |
| Association | plain solid line, arrow for direction | "knows about" | Ticket to Spot |
| Dependency | dashed arrow | "uses briefly, such as a parameter" | FeeCalculator to Ticket |

Composition or aggregation: if the owner is deleted, is the part deleted too? Who called the constructor?

**Multiplicity:** `1`, `0..1`, `*`, `1..*` at the line ends. `Spot 1 ---- 0..1 Vehicle` states the one-vehicle invariant.

**Sequence diagram:** one flow where order matters; objects across the top, time down, one arrow per call. Point at it to say where a lock goes.

**Mermaid:** `<|--` inheritance, `<|..` realisation, `*--` composition, `o--` aggregation, `-->` association, `..>` dependency.

Practice: draw a library (books, copies, members, loans) with multiplicity on every end, and check that one copy cannot be on two loans at once.
