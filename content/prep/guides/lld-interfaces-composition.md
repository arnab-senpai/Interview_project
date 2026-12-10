---
id: lld-interfaces-composition
title: "Interfaces and composition over inheritance"
track: lld
kind: chapter
format: lesson
minutes: 45
summary: "What an interface is, why \"has a\" usually beats \"is a\", and the Python tools that express it (abc.ABC, Protocol, dataclass), learned by fixing CityPark's receipt sender."
sources:
  - { title: "Python docs, typing.Protocol", url: "https://docs.python.org/3/library/typing.html#typing.Protocol" }
  - { title: "Python docs, abc: abstract base classes", url: "https://docs.python.org/3/library/abc.html" }
  - { title: "Python docs, dataclasses", url: "https://docs.python.org/3/library/dataclasses.html" }
  - { title: "Gamma, Helm, Johnson, Vlissides, Design Patterns (1994), introduction: favour object composition over class inheritance" }
lastVerified: 2026-12-09
---

## Before you start

You need the OOP pillars lesson: classes, `self`, abstract classes with `ABC`, and the idea that a parking lot **has** spots rather than **is** a list. This lesson turns that last idea into the most used rule in LLD: prefer composition to inheritance.

Two new words first, because every interviewer uses them:

- An **interface** is a promise about what an object can do: a list of method names and what they take and return, with no code inside. "Anything that can `send(to, text)`" is an interface.
- **Composition** means building an object out of other objects it holds in attributes. A `Notifier` that holds a channel is composed. The opposite, getting behaviour by being a subclass, is inheritance.

## The situation: CityPark sends receipts

When a car leaves CityPark, the driver gets a receipt. The first version sends it by email. It is one small class, and it is fine:

```python
class EmailReceipt:
    def send(self, to: str, text: str) -> str:
        return f"email to {to}: {text}"

assert EmailReceipt().send("KA-01", "Rs 150") == "email to KA-01: Rs 150"
```

(Our classes return the message instead of really sending it, so the code runs anywhere and the asserts can check it.)

## The change requests

Then the requests arrive, one a week:

1. Some drivers want SMS instead of email.
2. Corporate fleet accounts want all their receipts **batched**, sent together at the end of the day, not one by one.
3. The new CityPark app wants **push** notifications.

:::think
You already know inheritance. Before reading on, sketch the classes you would write for requests 1 and 2 using inheritance only. How many classes do you have? How many after request 3?
:::

## The obvious fix, and why it hurts

Most people reach for inheritance, because it is the tool they know. A base class, and a subclass per kind:

```python
class Notification:
    def __init__(self) -> None:
        self.outbox: list[str] = []

class EmailNow(Notification):
    def send(self, to: str, text: str) -> str:
        return f"email to {to}: {text}"

class EmailBatched(Notification):
    def send(self, to: str, text: str) -> str:
        self.outbox.append(f"email to {to}: {text}")
        return "queued"

class SmsNow(Notification):
    def send(self, to: str, text: str) -> str:
        return f"sms to {to}: {text}"

class SmsBatched(Notification):
    def send(self, to: str, text: str) -> str:
        self.outbox.append(f"sms to {to}: {text}")
        return "queued"
```

Four classes for two channels and two delivery policies. Request 3 adds `PushNow` and `PushBatched`: six classes. Look at what is wrong, in order of how much it will hurt:

- **The classes multiply.** Two independent choices (which channel, and now or batched) are welded into one class name. 3 channels times 2 policies is 6 classes; add a "send at 9 am" policy and it is 9. Each new choice multiplies, it does not add.
- **The batching logic is copied.** `outbox.append(...)` appears in every Batched class. Fix a batching bug and you fix it three times, or forget one.
- **A driver cannot switch.** A driver who moves from email to SMS needs a different object of a different class, built somewhere else, because the channel was fixed when the class was written.
- **Tests send real messages.** Nothing in `EmailNow` can be replaced with a fake for a test; the email code is the class.

The root cause: inheritance decides behaviour when you **write** the class. Here the behaviour (which channel) needs to be decided when you **build** the object, or even later.

## The idea: has a, not is a

**Composition over inheritance: when a behaviour can vary, put it in its own object behind an interface, and let the main object hold one.** The main object says "I have a channel" instead of "I am an email notifier".

A picture from real life: a desk lamp and a bulb. The lamp does not come in "lamp with 40 W bulb" and "lamp with LED bulb" models. It has a socket (the interface), and you screw in whichever bulb (the part) you want, and change it later.

## The refactor, step by step

**Step 1: find the choices that vary on their own.** There are two: the channel (email, SMS, push) and the delivery policy (now or batched). Each becomes its own part.

**Step 2: write the interface for the channel.** An abstract class with one abstract method. This is our socket.

```python
from abc import ABC, abstractmethod

class Channel(ABC):
    @abstractmethod
    def send(self, to: str, text: str) -> str: ...

class EmailChannel(Channel):
    def send(self, to: str, text: str) -> str:
        return f"email to {to}: {text}"

class SmsChannel(Channel):
    def send(self, to: str, text: str) -> str:
        return f"sms to {to}: {text[:160]}"        # SMS has a length limit; only SMS knows that
```

**Step 3: write one Notifier that has a channel.** The channel is passed in when the Notifier is built. Batching lives here once, whatever the channel. (We keep the policy as a simple flag to keep the code short; the first exercise makes it a part too.)

```python
from dataclasses import dataclass, field

@dataclass
class Notifier:
    channel: Channel                              # has a channel: chosen when built
    batch: bool = False
    outbox: list[tuple[str, str]] = field(default_factory=list)

    def notify(self, to: str, text: str) -> str:
        if self.batch:
            self.outbox.append((to, text))
            return "queued"
        return self.channel.send(to, text)

    def flush(self) -> list[str]:
        sent = [self.channel.send(to, text) for to, text in self.outbox]
        self.outbox.clear()
        return sent

n = Notifier(EmailChannel())
assert n.notify("KA-01", "Rs 150") == "email to KA-01: Rs 150"
fleet = Notifier(SmsChannel(), batch=True)
assert fleet.notify("KA-02", "Rs 90") == "queued"
assert fleet.flush() == ["sms to KA-02: Rs 90"]
```

`@dataclass` writes the `__init__` for you from the fields listed, so `Notifier(EmailChannel())` sets `channel` and leaves `batch` and `outbox` at their defaults. `field(default_factory=list)` gives each Notifier its own fresh list.

Step through both designs: count the classes as channels are added, then swap the channel on a Notifier.

```scene
composition-notifier
```

## Prove it: the same requests, again

Push notifications are one new class. Nothing that works today is edited:

```python
class PushChannel(Channel):
    def send(self, to: str, text: str) -> str:
        return f"push to {to}: {text}"

assert Notifier(PushChannel()).notify("KA-03", "Rs 40") == "push to KA-03: Rs 40"
```

Count the parts now: 3 channels plus 1 Notifier with 2 policies. With 10 channels and 3 policies, composition needs 13 small parts where inheritance needed 30 combined classes, because choices **add** instead of multiplying.

A driver who switches to SMS is one assignment on the object they already have:

```python
n.channel = SmsChannel()
assert n.notify("KA-01", "Rs 150") == "sms to KA-01: Rs 150"
```

And a test no longer sends anything real. It passes in a fake channel that just remembers what it was asked to send:

```python
class FakeChannel(Channel):
    def __init__(self) -> None:
        self.sent: list[tuple[str, str]] = []

    def send(self, to: str, text: str) -> str:
        self.sent.append((to, text))
        return "ok"

fake = FakeChannel()
Notifier(fake, batch=True).notify("KA-04", "Rs 60")      # batched: nothing sent yet
assert fake.sent == []
```

Handing an object the parts it needs, instead of letting it build them itself, is called **dependency injection**. You just used it. It comes back in SOLID as the D.

## Python tools for interfaces

Python gives you two ways to write an interface. Both describe a promise; they differ in whether the implementer must say "I implement this".

| | `abc.ABC` | `typing.Protocol` |
| --- | --- | --- |
| The implementer | must subclass it (`class EmailChannel(Channel)`) | just has the right methods; no subclassing |
| A class that forgets a method | fails when you build it, with `TypeError` | caught only by a type checker such as mypy |
| Best for | your own families of classes in an LLD answer | accepting objects you did not write |
| Java equivalent | abstract class or interface | interface (checked at compile time) |

In an interview, use `ABC` for your main interfaces: it reads like a Java interface, and the interviewer sees it enforced. Use `Protocol` when you want to accept anything with the right shape:

```python
from typing import Protocol

class SupportsSend(Protocol):
    def send(self, to: str, text: str) -> str: ...

def broadcast(channel: SupportsSend, drivers: list[str], text: str) -> list[str]:
    return [channel.send(d, text) for d in drivers]

assert broadcast(EmailChannel(), ["KA-01", "KA-02"], "Lot closes at 11 pm")[1] == "email to KA-02: Lot closes at 11 pm"
```

Use `@dataclass` for things that are mostly data, such as a receipt or an amount of money. Add `frozen=True` for **value objects**, small objects defined only by their values that must never change. Frozen dataclasses can also be dictionary keys.

```python
@dataclass(frozen=True)
class Money:
    paise: int                                    # money as an integer in the smallest unit, never a float
    currency: str = "INR"

    def __add__(self, other: "Money") -> "Money":
        if other.currency != self.currency:
            raise ValueError("currency mismatch")
        return Money(self.paise + other.paise, self.currency)

assert Money(15000) + Money(500) == Money(15500)
```

Why not a float for money: `0.1 + 0.2` is `0.30000000000000004` in binary floating point, and those tiny errors add up across thousands of receipts. Interviewers notice.

## When inheritance is still right

Composition is the default, not a ban on inheritance. Inheritance is right when all three hold: the child truly **is a** kind of the parent, it works anywhere the parent is expected, and the shared behaviour does not vary on its own. `Car` and `Bike` are `Vehicle`s and every vehicle has a plate: inheritance. `EmailChannel` is a `Channel`: inheritance from an interface, which is also fine, because that is how a part plugs into the socket. What composition replaces is inheriting **behaviour** that should have been swappable. Keep any hierarchy to one or two levels.

:::qa
? If inheritance is so risky, why do languages have it?
It is the right tool for a real "is a" with behaviour that does not vary, and for implementing an interface. The trouble only starts when inheritance is used to mix several independent choices into one class, as the receipt classes did.
? Isn't `EmailChannel(Channel)` inheritance too?
Yes, from an interface. That is the good kind: the child promises to provide `send`, and inherits no behaviour that could get in the way. Composition is about the Notifier holding a Channel, not about never writing a subclass.
? What is the difference between an interface and an abstract class?
In Java they are two keywords: an interface has only method signatures (plus default methods), an abstract class can also hold fields and shared code. In Python, an `ABC` with only abstract methods is an interface; add normal methods and fields and it is an abstract class. Interviewers accept either word for an `ABC` with only abstract methods.
? Should every class get an interface, just in case?
No. Add an interface where something really varies or must be faked in tests: channels, pricing rules, storage. A `Money` value object needs none.
? Composition or dependency injection: are they the same?
Related, not the same. Composition is holding parts in attributes. Dependency injection is who provides those parts: the caller passes them in, instead of the object creating them itself. `Notifier(EmailChannel())` is both.
:::

## When not to bother

With one channel that will never change, `EmailReceipt` on its own is the honest design. Composition pays off at the second variation, not the first. Its cost is one more name (the interface) and one more object to pass around. Its look-alike is the Strategy pattern in week 3, which is composition applied to a rule or an algorithm.

:::exercise Make the policy a part too
The flag `batch` is still a choice welded into `Notifier`. Finish the version below so that delivery is its own part: an `Immediate` policy sends at once, a `Batched` policy keeps an outbox. `NotifierV2` holds a channel and a policy and contains no `if`.

Aim for: `NotifierV2(EmailChannel(), Immediate()).notify("KA-01", "hi")` returns the email text; with `Batched()` it returns `"queued"` and a later `flush` sends it.
--- starter python
```python
class Delivery(ABC):
    @abstractmethod
    def deliver(self, channel: Channel, to: str, text: str) -> str: ...

    def flush(self, channel: Channel) -> list[str]:
        return []

class Immediate(Delivery):
    ...   # your code

class Batched(Delivery):
    ...   # your code

@dataclass
class NotifierV2:
    channel: Channel
    delivery: Delivery

    def notify(self, to: str, text: str) -> str:
        ...   # your code
```
--- examples
```python
def test_immediate_sends_at_once():
    """With Immediate, notify sends the email at once"""
    assert NotifierV2(EmailChannel(), Immediate()).notify("KA-01", "hi") == "email to KA-01: hi"
```
--- tests
```python
def test_batched_queues_then_flushes():
    """With Batched, notify queues and flush sends"""
    later = NotifierV2(SmsChannel(), Batched())
    assert later.notify("KA-02", "hi") == "queued"
    assert later.flush() == ["sms to KA-02: hi"]

def test_flush_sends_in_order_and_empties():
    """Flush sends in the order queued, and a second flush sends nothing"""
    later = NotifierV2(EmailChannel(), Batched())
    later.notify("A", "1")
    later.notify("B", "2")
    assert later.flush() == ["email to A: 1", "email to B: 2"]
    assert later.flush() == []

def test_immediate_has_nothing_to_flush():
    """Flushing an Immediate notifier sends nothing"""
    now = NotifierV2(EmailChannel(), Immediate())
    now.notify("A", "1")
    assert now.flush() == []

def test_two_batched_notifiers_do_not_share_an_outbox():
    """Each Batched policy has its own outbox"""
    a, b = NotifierV2(SmsChannel(), Batched()), NotifierV2(SmsChannel(), Batched())
    a.notify("A", "1")
    assert b.flush() == []
```
--- checks
implements Immediate Delivery
implements Batched Delivery
has-method NotifierV2 flush
!no-if NotifierV2
--- change
A third policy: `Capped(limit)` sends at once until it has sent `limit` messages, then answers `"dropped"` for the rest. Add it without editing `NotifierV2`, `Immediate` or `Batched`.
--- change tests
```python
def test_capped_drops_after_the_limit():
    """Capped(2) sends two messages, then drops the third"""
    n = NotifierV2(SmsChannel(), Capped(2))
    assert [n.notify("A", str(i)) for i in range(3)] == ["sms to A: 0", "sms to A: 1", "dropped"]

def test_each_capped_policy_counts_alone():
    """Two Capped policies keep separate counts"""
    a, b = NotifierV2(SmsChannel(), Capped(1)), NotifierV2(SmsChannel(), Capped(1))
    a.notify("A", "x")
    assert b.notify("B", "y") == "sms to B: y"
```
--- change answer
```python
class Capped(Delivery):
    def __init__(self, limit: int) -> None:
        self.limit, self.sent = limit, 0

    def deliver(self, channel: Channel, to: str, text: str) -> str:
        if self.sent >= self.limit:
            return "dropped"
        self.sent += 1
        return channel.send(to, text)
```
--- hint
`Immediate.deliver` just calls `channel.send`. `Batched` needs its own list in `__init__`.
--- hint
`NotifierV2.notify` is one line: `return self.delivery.deliver(self.channel, to, text)`. Add a `flush` that asks the delivery part to flush through the channel.
--- answer
```python
class Immediate(Delivery):
    def deliver(self, channel: Channel, to: str, text: str) -> str:
        return channel.send(to, text)

class Batched(Delivery):
    def __init__(self) -> None:
        self.outbox: list[tuple[str, str]] = []

    def deliver(self, channel: Channel, to: str, text: str) -> str:
        self.outbox.append((to, text))
        return "queued"

    def flush(self, channel: Channel) -> list[str]:
        sent = [channel.send(to, text) for to, text in self.outbox]
        self.outbox.clear()
        return sent

@dataclass
class NotifierV2:
    channel: Channel
    delivery: Delivery

    def notify(self, to: str, text: str) -> str:
        return self.delivery.deliver(self.channel, to, text)

    def flush(self) -> list[str]:
        return self.delivery.flush(self.channel)

assert NotifierV2(EmailChannel(), Immediate()).notify("KA-01", "hi") == "email to KA-01: hi"
later = NotifierV2(SmsChannel(), Batched())
assert later.notify("KA-02", "hi") == "queued" and later.flush() == ["sms to KA-02: hi"]
```

Now 3 channels and 2 policies are 5 small classes, and a third policy is one more.
:::

:::exercise A new domain: the music player
A music player plays a playlist through an output (speaker, headphones or Bluetooth) in an order (as listed, or shuffled with a fixed seed so tests are repeatable). A first draft had `SpeakerShuffle`, `HeadphonesInOrder` and so on. Write the composed version: `Output` and `Order` interfaces, two of each, and a `Player` that holds one of each. `Player.play(songs)` returns what each output line would say.

Fill in the classes in the editor; the tests call these names.
--- starter python
```python
import random

class Output(ABC):
    @abstractmethod
    def play(self, song: str) -> str: ...

class Order(ABC):
    @abstractmethod
    def arrange(self, songs: list[str]) -> list[str]: ...

class Speaker(Output):
    ...   # your code: play returns "speaker: SONG"

class Headphones(Output):
    ...   # your code: play returns "headphones: SONG"

class AsListed(Order):
    ...   # your code

class Shuffled(Order):
    def __init__(self, seed: int) -> None:
        ...   # your code: the same seed must always give the same order

@dataclass
class Player:
    output: Output
    order: Order

    def play(self, songs: list[str]) -> list[str]:
        ...   # your code
```
--- examples
```python
def test_speaker_as_listed():
    """The speaker plays the songs as listed"""
    assert Player(Speaker(), AsListed()).play(["a", "b"]) == ["speaker: a", "speaker: b"]
```
--- tests
```python
def test_shuffle_plays_every_song_once():
    """A shuffle plays each song exactly once"""
    out = Player(Headphones(), Shuffled(seed=7)).play(["a", "b", "c", "d"])
    assert sorted(out) == ["headphones: a", "headphones: b", "headphones: c", "headphones: d"]

def test_same_seed_same_order():
    """The same seed gives the same order every time"""
    songs = [str(i) for i in range(10)]
    assert Player(Speaker(), Shuffled(3)).play(songs) == Player(Speaker(), Shuffled(3)).play(songs)

def test_the_playlist_is_not_changed():
    """Playing does not reorder the caller's playlist"""
    songs = ["a", "b", "c", "d", "e"]
    Player(Speaker(), Shuffled(1)).play(songs)
    assert songs == ["a", "b", "c", "d", "e"]

def test_outputs_and_orders_are_interfaces():
    """Every output is an Output and every order is an Order"""
    assert issubclass(Speaker, Output) and issubclass(Headphones, Output)
    assert issubclass(AsListed, Order) and issubclass(Shuffled, Order)
```
--- checks
no-if Player
no-type-check Player
--- change
The car app needs two more: a `Bluetooth(device)` output that plays `"bt DEVICE: SONG"`, and a `Reversed` order that plays the list backwards. Add both without editing `Player`.
--- change tests
```python
def test_bluetooth_reversed():
    """A Bluetooth output with a reversed order"""
    assert Player(Bluetooth("car"), Reversed()).play(["a", "b"]) == ["bt car: b", "bt car: a"]

def test_new_parts_mix_with_old_ones():
    """New parts combine with old ones"""
    assert Player(Speaker(), Reversed()).play(["x", "y"]) == ["speaker: y", "speaker: x"]
```
--- change answer
```python
class Bluetooth(Output):
    def __init__(self, device: str) -> None:
        self.device = device

    def play(self, song: str) -> str:
        return f"bt {self.device}: {song}"

class Reversed(Order):
    def arrange(self, songs: list[str]) -> list[str]:
        return list(reversed(songs))
```
--- hint
`Order` has one method, `arrange(songs) -> list[str]`. `Output` has `play(song) -> str`. The player arranges first, then plays each song through its output.
--- answer
```python
import random

class Output(ABC):
    @abstractmethod
    def play(self, song: str) -> str: ...

class Speaker(Output):
    def play(self, song: str) -> str:
        return f"speaker: {song}"

class Headphones(Output):
    def play(self, song: str) -> str:
        return f"headphones: {song}"

class Order(ABC):
    @abstractmethod
    def arrange(self, songs: list[str]) -> list[str]: ...

class AsListed(Order):
    def arrange(self, songs: list[str]) -> list[str]:
        return list(songs)

class Shuffled(Order):
    def __init__(self, seed: int) -> None:
        self.seed = seed

    def arrange(self, songs: list[str]) -> list[str]:
        out = list(songs)
        random.Random(self.seed).shuffle(out)
        return out

@dataclass
class Player:
    output: Output
    order: Order

    def play(self, songs: list[str]) -> list[str]:
        return [self.output.play(s) for s in self.order.arrange(songs)]

assert Player(Speaker(), AsListed()).play(["a", "b"]) == ["speaker: a", "speaker: b"]
shuffled = Player(Headphones(), Shuffled(seed=7)).play(["a", "b", "c"])
assert sorted(shuffled) == ["headphones: a", "headphones: b", "headphones: c"]
```
:::

## Your design toolbox

Added in this lesson:

- Prefer "has a" to "is a" when a behaviour can vary: hold it in an attribute behind an interface.
- Independent choices should add, not multiply. If class names combine two words of choice (`SmsBatched`), split them.
- Pass parts in (dependency injection), so tests can pass fakes.
- Money is an integer in the smallest unit.

## Interview notes

**The rule:** prefer composition ("has a") to inheritance ("is a") when behaviour must vary or be swapped. Inheritance fixes behaviour when the class is written; composition chooses it when the object is built.

**The trap to name:** two independent choices modelled with inheritance multiply (`EmailNow`, `EmailBatched`, `SmsNow`, `SmsBatched`: 2 x 2 classes; 10 channels x 3 policies = 30). Composed, they add: 10 + 3 = 13 parts, and the batching code exists once.

**The shape:** `Notifier(channel: Channel)`; swap with `Notifier(SmsChannel())`; tests pass a `FakeChannel`. Say "dependency injection" when you pass parts in.

**ABC or Protocol:** `ABC` needs subclassing and fails at build time with `TypeError` if a method is missing; `Protocol` accepts anything with the right methods and is checked only by a type checker. Use `ABC` for your own contracts in a round.

**dataclass:** `@dataclass` for plain data; `frozen=True` for value objects (hashable, cannot change). Money as integer paise, never float.

**When inheritance is right:** a real "is a", usable anywhere the parent is, with behaviour that does not vary on its own (`Car` is a `Vehicle`). Keep hierarchies to one or two levels.

Check yourself: draw the receipt design both ways and count classes when a fourth channel arrives. Why is a float wrong for money? Write a `Clock` protocol so a rate limiter can be tested without sleeping.
