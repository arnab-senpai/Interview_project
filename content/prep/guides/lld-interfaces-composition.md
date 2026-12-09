---
id: lld-interfaces-composition
title: "Interfaces and composition over inheritance"
track: lld
kind: chapter
minutes: 45
summary: "Depend on small interfaces and plug parts together; use abc.ABC, Protocol and dataclass to show the contracts in Python."
sources:
  - { title: "Python docs, typing.Protocol", url: "https://docs.python.org/3/library/typing.html#typing.Protocol" }
  - { title: "Python docs, abc: abstract base classes", url: "https://docs.python.org/3/library/abc.html" }
  - { title: "Python docs, dataclasses", url: "https://docs.python.org/3/library/dataclasses.html" }
lastVerified: 2026-12-08
---

## The rule

Prefer "has a" (composition) to "is a" (inheritance) when you want to reuse behaviour or swap it later. Inheritance locks the behaviour in at class-definition time; composition lets you choose it when you build the object.

## The inheritance trap

Suppose notifications can go by email or SMS, and can be sent now or batched. With inheritance you get a class per combination: `EmailNow`, `EmailBatched`, `SmsNow`, `SmsBatched`. Add push notifications and there are six. Two independent choices multiply.

With composition there is one `Notifier` that has a channel and has a delivery policy, and the two are counted separately: 3 channels and 2 policies are 5 small parts, and 10 channels with 3 policies would be 13 parts instead of 30 combined classes. Each choice also changes on its own. (Below, the policy is a simple flag to keep the code short.)

```python
from abc import ABC, abstractmethod
from dataclasses import dataclass, field

class Channel(ABC):
    @abstractmethod
    def send(self, to: str, text: str) -> None: ...

class EmailChannel(Channel):
    def send(self, to: str, text: str) -> None:
        print(f"email to {to}: {text}")

class SmsChannel(Channel):
    def send(self, to: str, text: str) -> None:
        print(f"sms to {to}: {text}")

@dataclass
class Notifier:
    channel: Channel                       # has a channel: chosen when built
    outbox: list[tuple[str, str]] = field(default_factory=list)
    batch: bool = False

    def notify(self, to: str, text: str) -> None:
        if self.batch:
            self.outbox.append((to, text))
        else:
            self.channel.send(to, text)

    def flush(self) -> None:
        for to, text in self.outbox:
            self.channel.send(to, text)
        self.outbox.clear()
```

Swapping email for SMS is now `Notifier(SmsChannel())`. Nothing else changes, and a test can pass a fake channel.

Step through both designs: count the classes as channels are added, then swap the channel on a running Notifier.

```scene
composition-notifier
```

## ABC or Protocol?

Both describe a contract. They differ in whether the implementer must say so.

| | `abc.ABC` | `typing.Protocol` |
| --- | --- | --- |
| The implementer | must subclass it | just has the right methods ("duck typing", checked by a type checker) |
| Instantiating a class that misses a method | fails at runtime with `TypeError` | caught only by a type checker such as mypy |
| Best for | your own class families in an LLD answer | accepting third-party or built-in objects |
| Java equivalent | abstract class or interface | interface (Java checks it at compile time) |

In an interview, use `ABC` for the main contracts. It reads like a Java interface, and the interviewer sees it enforced.

```python
from typing import Protocol

class SupportsSend(Protocol):
    def send(self, to: str, text: str) -> None: ...

def broadcast(channel: SupportsSend, people: list[str], text: str) -> None:
    for p in people:
        channel.send(p, text)
```

## dataclass for plain data

Use `@dataclass` for things that are mostly data (a ticket, an order line, a money amount). You get `__init__`, `__repr__` and `__eq__` for free. Add `frozen=True` for value objects that must never change, which also makes them hashable.

```python
@dataclass(frozen=True)
class Money:
    amount_paise: int                      # store money as an integer, never a float
    currency: str = "INR"

    def __add__(self, other: "Money") -> "Money":
        if other.currency != self.currency:
            raise ValueError("currency mismatch")
        return Money(self.amount_paise + other.amount_paise, self.currency)
```

## When inheritance is still right

A real "is a" with shared behaviour that will not vary on its own: `Car` and `Bike` are `Vehicle`s, and every vehicle has a plate. Keep hierarchies shallow, one or two levels.

## Check yourself

- Draw the notification design with inheritance and with composition. Count the classes when a fourth channel arrives.
- Why is storing money as a float a bug?
- Write a `Clock` protocol so a rate limiter can be tested without sleeping.
