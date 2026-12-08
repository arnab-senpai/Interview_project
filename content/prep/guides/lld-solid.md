---
id: lld-solid
title: "SOLID, with one refactoring drill per principle"
track: lld
kind: chapter
minutes: 90
summary: "Five rules for classes that are easy to change, each shown as a before-and-after in Python."
sources:
  - { title: "Robert C. Martin, Design Principles and Design Patterns (2000)" }
  - { title: "Barbara Liskov and Jeannette Wing, A Behavioral Notion of Subtyping (1994)", url: "https://dl.acm.org/doi/10.1145/197320.197383" }
lastVerified: 2026-12-08
---

## How to use this chapter

For each principle: read the "before", spot the problem yourself, then write the "after" before reading it. Name the principle out loud in your LLD answers ("I am keeping pricing separate so the ticket class has one reason to change"). It shows judgement, which is what the round grades.

## S: Single responsibility

A class should have one reason to change.

Before: `Invoice` computes totals, formats a PDF and emails it. A new email provider, a new PDF layout and a new tax rule all edit the same class.

```python
from dataclasses import dataclass

@dataclass
class Line:
    name: str
    price_paise: int
    qty: int

@dataclass
class Invoice:                       # after: data and its own arithmetic only
    lines: list[Line]

    def total(self) -> int:
        return sum(l.price_paise * l.qty for l in self.lines)

class InvoiceRenderer:               # formatting changes here
    def render(self, inv: Invoice) -> str:
        return "\n".join(f"{l.name} x{l.qty}" for l in inv.lines) + f"\nTotal {inv.total() / 100:.2f}"

class InvoiceMailer:                 # delivery changes here
    def __init__(self, send) -> None:
        self._send = send
    def mail(self, to: str, text: str) -> None:
        self._send(to, text)
```

## O: Open for extension, closed for modification

Add behaviour by adding code, not by editing working code.

Before: `price(vehicle_type, hours)` with an `if/elif` per vehicle type. Every new type edits the function.

```python
from abc import ABC, abstractmethod

class PricingRule(ABC):
    @abstractmethod
    def price(self, hours: int) -> int: ...

class BikePricing(PricingRule):
    def price(self, hours: int) -> int:
        return 20 * hours

class CarPricing(PricingRule):
    def price(self, hours: int) -> int:
        return 40 + 30 * max(0, hours - 1)   # first hour 40, then 30 an hour

RULES: dict[str, PricingRule] = {"bike": BikePricing(), "car": CarPricing()}
# A truck is a new class and one new entry; nothing that works today is edited.
```

## L: Liskov substitution

Anything that works with the parent must work with the child, without surprises.

The classic break: `Square(Rectangle)`. Code that sets width 5 and height 4 and expects area 20 gets 16 from a square that keeps its sides equal. A square is a rectangle in maths, not in this code.

LLD version: `ReadOnlyAccount(Account)` that raises on `deposit`. Any code that deposits into an `Account` now breaks. Fix it by splitting the contract: a `Readable` base, and `Account` adds `deposit`.

Rule of thumb: a child may accept more and promise more, never accept less or promise less.

## I: Interface segregation

Do not force a class to implement methods it does not need.

Before: one `Machine` interface with `print`, `scan` and `fax`. A basic printer must write `scan` and `fax` that raise. After: three small interfaces, and a device implements the ones it supports.

```python
class Printer(ABC):
    @abstractmethod
    def print_doc(self, doc: str) -> None: ...

class Scanner(ABC):
    @abstractmethod
    def scan(self) -> str: ...

class OfficeMachine(Printer, Scanner):
    def print_doc(self, doc: str) -> None:
        print(doc)
    def scan(self) -> str:
        return "scanned"
```

## D: Dependency inversion

High-level policy should depend on an abstraction, not on a concrete low-level class. Pass the dependency in.

Before: `OrderService.__init__` does `self.db = PostgresOrders()`. You cannot test it without a database, and you cannot switch stores.

```python
class OrderStore(ABC):
    @abstractmethod
    def save(self, order_id: str, total: int) -> None: ...

class InMemoryOrders(OrderStore):
    def __init__(self) -> None:
        self.rows: dict[str, int] = {}
    def save(self, order_id: str, total: int) -> None:
        self.rows[order_id] = total

class OrderService:
    def __init__(self, store: OrderStore) -> None:   # injected, not created here
        self._store = store
    def place(self, order_id: str, total: int) -> None:
        if total <= 0:
            raise ValueError("empty order")
        self._store.save(order_id, total)
```

## Drills (do them in your repo under lld/solid/)

1. Split a `User` class that validates, saves to a file and sends a welcome email. (S, D)
2. Replace a `shipping_cost(country)` if/elif with rules you can add to. (O)
3. Find the Liskov break in `Penguin(Bird)` where `Bird.fly()` exists, and fix the hierarchy. (L)
4. Split a `Worker` interface with `work()` and `eat()` so a `Robot` is not forced to eat. (I)

## In the interview

You will not be asked to recite SOLID. You will be asked "what if we add X?". A design that follows SOLID answers that with "a new class here", which is the answer they want.
