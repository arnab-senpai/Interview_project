---
id: lld-uml-class-diagrams
title: "UML class diagrams you can draw in five minutes"
track: lld
kind: chapter
minutes: 45
summary: "Classes, the four relationships, and multiplicity: enough UML to show a design before you code it."
sources:
  - { title: "Object Management Group, UML 2.5.1 specification", url: "https://www.omg.org/spec/UML/2.5.1" }
  - { title: "Mermaid docs, class diagrams (a quick way to draw them as text)", url: "https://mermaid.js.org/syntax/classDiagram.html" }
lastVerified: 2026-12-08
---

## What the interviewer wants from the diagram

The diagram is a map, not a specification. In 5 minutes it should show the main classes, what each one owns, and how they relate. That lets the interviewer agree with your shape before you spend 40 minutes coding it. Skip private helpers, getters and setters.

## One class

```text
+----------------------------+
| ParkingLot                 |
+----------------------------+
| - floors: list[Floor]      |
+----------------------------+
| + park(v: Vehicle): Ticket |
| + leave(t: Ticket): Money  |
+----------------------------+
```

`+` is public and `-` is private. Write an abstract class or method in italics, or add `<<abstract>>`; an interface gets `<<interface>>`.

## The relationships

| Relationship | Line | Read it as | Example |
| --- | --- | --- | --- |
| Inheritance (generalisation) | solid line, hollow triangle at the parent | "is a" | Car to Vehicle |
| Realisation | dashed line, hollow triangle at the interface | "implements" | EmailChannel to Channel |
| Composition | solid line, filled diamond at the owner | "owns, and the part dies with it" | ParkingLot to Floor |
| Aggregation | solid line, hollow diamond at the owner | "has, but the part lives on its own" | Team to Player |
| Association | plain solid line, arrow for direction | "uses or knows about" | Ticket to Vehicle |
| Dependency | dashed arrow | "uses briefly, such as a parameter" | Notifier to Message |

Inheritance, composition and association cover most interview diagrams. If unsure between composition and aggregation, ask: if the owner is deleted, is the part deleted too? Floors go with their parking lot, so composition. Players outlive a team, so aggregation.

## Multiplicity

Write it at the ends of a line: `1`, `0..1`, `*` (zero or more), `1..*`.

```text
ParkingLot 1 <filled diamond>---- 1..* Floor 1 <filled diamond>---- 1..* Spot
Spot 1 ---- 0..1 Vehicle            (a spot holds at most one vehicle)
```

## Sequence diagram, for one flow

Draw one when the order of calls matters (park a car, book a seat). Participants across the top, time going down, one arrow per call.

```text
Driver      ParkingLot      Floor        Spot
  | park(car)    |             |            |
  |------------->| find_spot(car.size)       |
  |              |------------>| take(car)  |
  |              |             |----------->|
  |              |<------------| spot       |
  |<-------------| Ticket      |            |
```

## Text tools

In a shared doc or a whiteboard tool you can type Mermaid instead of drawing boxes:

```text
classDiagram
  Vehicle <|-- Car
  Vehicle <|-- Bike
  ParkingLot "1" *-- "1..*" Floor
  Floor "1" *-- "1..*" Spot
  Spot "1" --> "0..1" Vehicle
```

## Practice

Draw the class diagram for a library: books, copies, members, loans. Decide composition or aggregation for each line, and write multiplicity on every end. Then check: can one copy be on two loans at once? Your diagram should say no.
