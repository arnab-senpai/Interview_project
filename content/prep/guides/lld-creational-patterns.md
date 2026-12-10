---
id: lld-creational-patterns
title: "Creational patterns: factory, builder, singleton (and prototype)"
track: lld
kind: chapter
format: lesson
minutes: 60
summary: "Three ways to control how objects get made, each learned from a CityPark bug: a factory so new kinds are added in one place, a builder for objects with many optional parts and rules, and a singleton (used rarely) for one shared instance, with injection as the better default."
sources:
  - { title: "Gamma, Helm, Johnson, Vlissides, Design Patterns (1994), chapter 3: creational patterns" }
  - { title: "Joshua Bloch, Effective Java (3rd ed.), items 1 to 3: static factories, builders, singletons" }
  - { title: "Python docs, dataclasses", url: "https://docs.python.org/3/library/dataclasses.html" }
  - { title: "Python docs, copy: shallow and deep copy", url: "https://docs.python.org/3/library/copy.html" }
lastVerified: 2026-12-09
---

## Before you start

Every design creates objects, and so far we have written `EmailChannel()` or `Spot("A1", 2)` wherever we needed one. That is fine until creation itself gets complicated: the class to create depends on input, the object has many optional parts, or there must be only one of something. The three **creational patterns** in this lesson are each a fix for one of those problems.

As always, each one starts as a CityPark bug. If you only remember one sentence: say the problem first, then the pattern.

## Problem 1: "which class?" is decided everywhere

CityPark sends receipts by email or SMS (week 1). Three places create the channel: the exit gate, the mobile app, and the monthly billing job. Each has its own copy of the choice:

```python
from abc import ABC, abstractmethod

class Notifier(ABC):
    @abstractmethod
    def send(self, to: str, text: str) -> str: ...

class EmailNotifier(Notifier):
    def send(self, to: str, text: str) -> str:
        return f"email to {to}: {text}"

class SmsNotifier(Notifier):
    def send(self, to: str, text: str) -> str:
        return f"sms to {to}: {text[:160]}"

def exit_gate_receipt(channel: str, to: str) -> str:
    if channel == "email":
        n: Notifier = EmailNotifier()
    elif channel == "sms":
        n = SmsNotifier()
    else:
        raise ValueError(channel)
    return n.send(to, "Rs 150")

def billing_job_receipt(channel: str, to: str) -> str:
    n = EmailNotifier() if channel == "email" else SmsNotifier()   # a second copy, already different
    return n.send(to, "monthly pass Rs 2000")

assert exit_gate_receipt("sms", "KA-01").startswith("sms")
assert billing_job_receipt("whatsapp", "KA-02").startswith("sms")  # a silent bug: unknown becomes SMS
```

:::think
WhatsApp is coming. Before reading on: how many places must you edit, and which of them will you forget? Look closely at `billing_job_receipt`: what does it do today for "whatsapp"?
:::

Three places to edit, and the copies have already drifted: the billing job quietly sends SMS for any unknown channel. The decision "which class for this name" is knowledge, and per DRY it should live in exactly one place.

## Factory: one place decides which class

**Factory: put the decision "which class to create for this input" in one place. Callers ask for what they want ("a notifier for sms") and never name the concrete class.**

A real-world picture: a restaurant kitchen. You order "the thali"; you do not walk in and pick which cook and which pans. The kitchen decides, and when the menu changes, only the kitchen changes.

**Step 1: one function or class owns the choice.** **Step 2: use a registry (a dict from name to class) so a new kind is one new entry, not a new `elif`.** **Step 3: unknown names fail loudly, in one place.**

```python
class NotifierFactory:
    _registry: dict[str, type[Notifier]] = {"email": EmailNotifier, "sms": SmsNotifier}

    @classmethod
    def register(cls, channel: str, notifier: type[Notifier]) -> None:
        cls._registry[channel] = notifier

    @classmethod
    def create(cls, channel: str) -> Notifier:
        try:
            return cls._registry[channel]()
        except KeyError:
            raise ValueError(f"unknown channel {channel!r}") from None

def exit_gate_receipt_v2(channel: str, to: str) -> str:
    return NotifierFactory.create(channel).send(to, "Rs 150")

class WhatsAppNotifier(Notifier):             # the new kind: one class and one registration
    def send(self, to: str, text: str) -> str:
        return f"whatsapp to {to}: {text}"

NotifierFactory.register("whatsapp", WhatsAppNotifier)
assert exit_gate_receipt_v2("whatsapp", "KA-01") == "whatsapp to KA-01: Rs 150"
try:
    NotifierFactory.create("pigeon")
    raise AssertionError("unknown channels must fail")
except ValueError:
    pass
```

Every caller now goes through the factory, so WhatsApp was one class and one line, and an unknown channel fails the same way everywhere. This is open/closed from week 2, applied to creation.

## Problem 2: a constructor with nine arguments

CityPark adds premium options to a booking: a reserved spot, EV charging, valet parking, a corporate account, a discount code. A booking now looks like this:

```python
from dataclasses import dataclass

@dataclass(frozen=True)
class Booking:
    plate: str
    vehicle: str
    hours: int
    reserved_spot: str | None
    ev_charging: bool
    valet: bool
    valet_phone: str | None
    corporate_account: str | None
    discount_code: str | None

b = Booking("KA-01", "car", 3, None, False, True, None, None, "DIWALI")
assert b.valet and b.valet_phone is None      # valet with no phone to call: a broken booking, accepted
```

Two problems. Nobody can read `Booking("KA-01", "car", 3, None, False, True, None, None, "DIWALI")`: which `None` is which? And the rules **between** fields (valet needs a phone number; EV charging only for cars) are checked nowhere, so broken bookings get created.

:::think
Before reading on: where would you put the rule "valet needs a phone number"? In every caller, in the `Booking` class, or somewhere else? What goes wrong with each?
:::

## Builder: many optional parts, built step by step

**Builder: a separate object collects the parts one named step at a time, then `build()` checks all the rules once and returns a finished, valid object.**

A real-world picture: ordering at a sandwich counter. You say "wheat bread", "add paneer", "no onions", "toasted", in any order, and only at the till is the order checked and made. You never hold half a sandwich.

```python
class BookingBuilder:
    def __init__(self, plate: str, vehicle: str, hours: int) -> None:   # the required parts
        self._plate, self._vehicle, self._hours = plate, vehicle, hours
        self._reserved: str | None = None
        self._ev = False
        self._valet_phone: str | None = None
        self._valet = False
        self._corporate: str | None = None
        self._discount: str | None = None

    def reserve(self, spot: str) -> "BookingBuilder":
        self._reserved = spot
        return self                            # returning self lets the calls chain

    def ev_charging(self) -> "BookingBuilder":
        self._ev = True
        return self

    def valet(self, phone: str) -> "BookingBuilder":
        self._valet, self._valet_phone = True, phone   # one step sets both fields together
        return self

    def discount(self, code: str) -> "BookingBuilder":
        self._discount = code
        return self

    def build(self) -> Booking:
        if self._hours <= 0:
            raise ValueError("hours must be positive")
        if self._ev and self._vehicle != "car":
            raise ValueError("EV charging is for cars only")
        return Booking(self._plate, self._vehicle, self._hours, self._reserved, self._ev,
                       self._valet, self._valet_phone, self._corporate, self._discount)

booking = BookingBuilder("KA-01", "car", 3).valet("98450 12345").discount("DIWALI").build()
assert booking.valet_phone == "98450 12345" and booking.reserved_spot is None
try:
    BookingBuilder("KA-02", "bike", 1).ev_charging().build()
    raise AssertionError("bikes cannot book EV charging")
except ValueError:
    pass
```

Read the first call out loud: it says exactly what was booked. And "valet without a phone" can no longer be expressed, because the only way to ask for valet is `valet(phone)`. A good builder makes wrong states impossible to write, and checks the remaining rules in `build()`.

The Python shortcut: for a simple object, a `@dataclass` with keyword arguments and defaults already reads like a builder (`Booking(plate="KA-01", valet=True, ...)`), and `__post_init__` can check the rules. Reach for a real builder when construction has steps, rules across fields, or one step that fills several parts, like `valet(phone)` above.

## Problem 3: two counters, duplicate tickets

Both gates print ticket numbers. Each gate builds its own counter, so both start at 1:

```python
class TicketCounter:
    def __init__(self) -> None:
        self._next = 0
    def next_id(self) -> int:
        self._next += 1
        return self._next

north_gate, south_gate = TicketCounter(), TicketCounter()
assert north_gate.next_id() == 1 and south_gate.next_id() == 1   # two different cars, ticket 1 twice
```

There must be exactly one counter. There are two ways to get that.

## Singleton, and the better default

**Singleton: a class that allows only one instance, and gives everyone a global way to reach it.** In Python, the class can hand back the same object every time it is called:

```python
import threading

class SharedCounter:
    _instance: "SharedCounter | None" = None
    _lock = threading.Lock()

    def __new__(cls) -> "SharedCounter":
        with cls._lock:                        # two threads must not both create the first one
            if cls._instance is None:
                inst = super().__new__(cls)
                inst._next = 0
                cls._instance = inst
        return cls._instance

    def next_id(self) -> int:
        with SharedCounter._lock:
            self._next += 1
            return self._next

assert SharedCounter() is SharedCounter()
assert SharedCounter().next_id() == 1 and SharedCounter().next_id() == 2
```

It works, and it is the pattern interviewers most like to question. A singleton is **global state**: any code anywhere can reach it, so you cannot see from a class's constructor what it depends on, and every test shares the same counter, so test order changes results.

The better default is plain dependency injection: create **one** ordinary counter at startup and hand the same object to both gates. "Only one" is then a decision made in one place, not a rule baked into the class:

```python
class Gate:
    def __init__(self, name: str, counter: TicketCounter) -> None:
        self.name, self.counter = name, counter
    def issue(self) -> str:
        return f"{self.name}-{self.counter.next_id()}"

shared = TicketCounter()                       # one instance, created once, at startup
north, south = Gate("N", shared), Gate("S", shared)
assert [north.issue(), south.issue(), north.issue()] == ["N-1", "S-2", "N-3"]
assert Gate("N", TicketCounter()).issue() == "N-1"   # a test gets its own fresh counter
```

In an interview: say the testing cost of a singleton first, offer injection, and write the singleton only if asked. In Python a module is already a singleton (it is imported once), so a module-level instance is often the honest answer.

## Prototype, in one paragraph

**Prototype: make new objects by copying a configured example instead of building from scratch.** CityPark's new floors all share a layout of 40 spots with sizes and labels. Set up one floor template and copy it, changing only the floor number. In Python this is `copy.deepcopy`; deep, because a shallow copy would share the same spot objects between floors.

```python
import copy

template = {"floor": 0, "spots": [{"id": f"{i}", "size": 2 if i % 4 else 4, "plate": None} for i in range(40)]}
floor_3 = copy.deepcopy(template)
floor_3["floor"] = 3
floor_3["spots"][0]["plate"] = "KA-09"
assert template["spots"][0]["plate"] is None    # the template is untouched: deep copy, not shared spots
```

## Look-alikes, and choosing

| You hear | Reach for | Not when |
| --- | --- | --- |
| "Support email, SMS, and later more" | Factory with a registry | Only one or two fixed classes |
| "Booking has many optional parts, with rules between them" | Builder, or a dataclass with `__post_init__` checks | Three required fields: a constructor is fine |
| "There must be exactly one X" | One instance passed in; a singleton only if asked | You need separate instances in tests |
| "Make many similar objects from a configured example" | Prototype (`copy.deepcopy`) | The objects are cheap to build directly |

Names you will hear: a **simple factory** is the registry above. The GoF **factory method** lets a subclass decide what to create (an `Exporter` base with `make_writer()` overridden by `CsvExporter`). An **abstract factory** creates a family of related objects together (a UI kit making a matching button, checkbox and menu for one theme). A **builder** is about **how** one complex object is assembled; a factory is about **which** class to create.

:::qa
? Isn't a factory just a function with an if/elif?
The smallest one is, and that is fine. The point is that the if/elif exists once. A registry is a bonus: new kinds register themselves without editing the factory.
? When is a dataclass enough instead of a builder?
When every field can be given by keyword, defaults make sense, and the rules can be checked in `__post_init__`. Use a builder when building has steps, or one step sets several fields at once (`valet(phone)`), or you want to make wrong combinations impossible to write.
? Why is singleton called an anti-pattern?
Because it is global state with a nice name: it hides dependencies and couples tests together. It is not always wrong (a logging registry, a hardware handle), but inject the one instance where you can.
? Does the singleton need the lock in Python?
Without it, two threads creating the first instance at the same moment could each make one. The lock makes "check, then create" one step. In Java you would use an `enum` with one value or a static holder class instead.
? Which of these come up most in interviews?
Factory, in almost every problem with "types" of something (vehicles, payments, notifications). Builder when an object has many options (orders, requests, bookings). Singleton mostly as a question to discuss, not to write.
:::

## When not to use them

A factory for two classes that will never grow is indirection for nothing: call the constructor. A builder for an object with three required fields is ceremony. A singleton when one instance passed in would do is a testing problem waiting to happen. Creational patterns earn their place when creation itself is the thing that keeps changing or keeps going wrong.

:::exercise Register a fake for tests
Write a test helper: a `RecordingNotifier` that records what it was asked to send, register it in `NotifierFactory` under "test", and prove that `exit_gate_receipt_v2("test", "KA-07")` sent "Rs 150" to KA-07, all without editing the factory.

Write the registration line in the editor too.
--- starter python
```python
class RecordingNotifier(Notifier):
    sent: list[tuple[str, str]] = []

    def send(self, to: str, text: str) -> str:
        ...   # your code
```
--- examples
```python
def test_the_gate_sends_through_the_fake():
    """The exit gate sends Rs 150 through the registered fake"""
    RecordingNotifier.sent.clear()
    assert exit_gate_receipt_v2("test", "KA-07") == "recorded"
    assert RecordingNotifier.sent == [("KA-07", "Rs 150")]
```
--- tests
```python
def test_every_send_is_recorded_in_order():
    """Two sends are both recorded, in order"""
    RecordingNotifier.sent.clear()
    exit_gate_receipt_v2("test", "KA-01")
    exit_gate_receipt_v2("test", "KA-02")
    assert RecordingNotifier.sent == [("KA-01", "Rs 150"), ("KA-02", "Rs 150")]

def test_factory_makes_the_fake():
    """The factory builds a RecordingNotifier for the "test" channel"""
    assert isinstance(NotifierFactory.create("test"), RecordingNotifier)

def test_real_channels_still_work():
    """Email still works after the fake is registered"""
    assert exit_gate_receipt_v2("email", "KA-03").startswith("email")
```
--- checks
implements RecordingNotifier Notifier
unchanged NotifierFactory
unchanged exit_gate_receipt_v2
--- hint
The factory creates a new instance each time, so keep the record on the class (a class attribute), not on the instance.
--- answer
```python
class RecordingNotifier(Notifier):
    sent: list[tuple[str, str]] = []

    def send(self, to: str, text: str) -> str:
        RecordingNotifier.sent.append((to, text))
        return "recorded"

NotifierFactory.register("test", RecordingNotifier)
assert exit_gate_receipt_v2("test", "KA-07") == "recorded"
assert RecordingNotifier.sent == [("KA-07", "Rs 150")]
```

This is also why a registry beats a hard-coded if/elif: tests can plug in their own kinds.
:::

:::exercise A new domain: a pizza order builder
Write a `PizzaBuilder` for a `Pizza` with size (S, M or L, required), crust (thin or regular, default regular), a list of toppings (at most 5), and extra cheese. Rules: thin crust is not available in S, and a pizza with extra cheese and more than 3 toppings is refused as "too heavy". Make the calls chain.

Fill in the builder in the editor; the tests call these methods.
--- starter python
```python
@dataclass(frozen=True)
class Pizza:
    size: str
    crust: str
    toppings: tuple[str, ...]
    extra_cheese: bool

class PizzaBuilder:
    def __init__(self, size: str) -> None:
        ...   # your code: size is required (S, M or L); the crust starts as "regular"

    def thin(self) -> "PizzaBuilder":
        ...   # your code

    def add(self, topping: str) -> "PizzaBuilder":
        ...   # your code

    def extra_cheese(self) -> "PizzaBuilder":
        ...   # your code

    def build(self) -> Pizza:
        ...   # your code: check the rules, then return a Pizza
```
--- examples
```python
def test_chained_order():
    """The calls chain and build a pizza"""
    p = PizzaBuilder("L").thin().add("paneer").add("onion").extra_cheese().build()
    assert p == Pizza("L", "thin", ("paneer", "onion"), True)
```
--- tests
```python
def _refused(make):
    try:
        make()
    except ValueError:
        return True
    return False

def test_defaults():
    """Without choices, the crust is regular and there is no extra cheese"""
    assert PizzaBuilder("M").build() == Pizza("M", "regular", (), False)

def test_unknown_size_is_refused():
    """A size other than S, M or L is refused"""
    assert _refused(lambda: PizzaBuilder("XL").build())

def test_no_thin_crust_in_small():
    """Thin crust is not available in S"""
    assert _refused(lambda: PizzaBuilder("S").thin().build())

def test_at_most_five_toppings():
    """Six toppings are refused"""
    b = PizzaBuilder("L")
    for t in "abcdef":
        b.add(t)
    assert _refused(b.build)

def test_extra_cheese_with_many_toppings_is_too_heavy():
    """Extra cheese with 4 toppings is refused; with 3 it is fine"""
    heavy = PizzaBuilder("M").add("a").add("b").add("c").add("d").extra_cheese()
    assert _refused(heavy.build)
    assert PizzaBuilder("M").add("a").add("b").add("c").extra_cheese().build().extra_cheese

def test_toppings_cannot_change_after_build():
    """The built pizza keeps its toppings in a tuple"""
    b = PizzaBuilder("M").add("corn")
    p = b.build()
    b.add("olive")
    assert p.toppings == ("corn",)
```
--- checks
class PizzaBuilder
has-method PizzaBuilder build
--- hint
`add(topping)` appends; `build()` checks the three rules and returns a frozen dataclass with a tuple of toppings, so the pizza cannot change after it is built.
--- answer
```python
@dataclass(frozen=True)
class Pizza:
    size: str
    crust: str
    toppings: tuple[str, ...]
    extra_cheese: bool

class PizzaBuilder:
    def __init__(self, size: str) -> None:
        if size not in ("S", "M", "L"):
            raise ValueError("size must be S, M or L")
        self._size, self._crust, self._toppings, self._cheese = size, "regular", [], False

    def thin(self) -> "PizzaBuilder":
        self._crust = "thin"
        return self

    def add(self, topping: str) -> "PizzaBuilder":
        self._toppings.append(topping)
        return self

    def extra_cheese(self) -> "PizzaBuilder":
        self._cheese = True
        return self

    def build(self) -> Pizza:
        if self._crust == "thin" and self._size == "S":
            raise ValueError("no thin crust in S")
        if len(self._toppings) > 5:
            raise ValueError("at most 5 toppings")
        if self._cheese and len(self._toppings) > 3:
            raise ValueError("too heavy")
        return Pizza(self._size, self._crust, tuple(self._toppings), self._cheese)

p = PizzaBuilder("L").thin().add("paneer").add("onion").extra_cheese().build()
assert p == Pizza("L", "thin", ("paneer", "onion"), True)
for bad in (PizzaBuilder("S").thin(), PizzaBuilder("M").add("a").add("b").add("c").add("d").extra_cheese()):
    try:
        bad.build()
        raise AssertionError("must be refused")
    except ValueError:
        pass
```
:::

## Your design toolbox

Added in this lesson:

- Decide "which class" in one place; let new kinds register themselves.
- For objects with many options, build step by step and check the rules once, so a broken object never exists.
- "Exactly one" is usually a decision at startup, passed in, not a rule inside the class.

## Interview notes

### Why these come up in LLD rounds

Every design creates objects. The interviewer is listening for whether creation is in one place you can change, or scattered as `if kind == ...: X()` across the code. You need to know what each pattern solves, when not to use it, and how it looks in plain Python. Python first: several of these patterns shrink to a few lines because functions and classes are values.

### Factory: one place decides which class

Use a factory when the caller knows what it wants ("a payment for UPI") but should not know which class implements it. Adding a new kind then means one new class and one registry entry, not edits across the codebase. This is the open/closed principle from week 2 in practice.

```python
from abc import ABC, abstractmethod

class Notifier(ABC):
    @abstractmethod
    def send(self, to: str, text: str) -> str: ...

class EmailNotifier(Notifier):
    def send(self, to: str, text: str) -> str:
        return f"email to {to}: {text}"

class SmsNotifier(Notifier):
    def send(self, to: str, text: str) -> str:
        return f"sms to {to}: {text[:160]}"

class NotifierFactory:
    _registry: dict[str, type[Notifier]] = {"email": EmailNotifier, "sms": SmsNotifier}

    @classmethod
    def register(cls, channel: str, notifier: type[Notifier]) -> None:
        cls._registry[channel] = notifier

    @classmethod
    def create(cls, channel: str) -> Notifier:
        try:
            return cls._registry[channel]()
        except KeyError:
            raise ValueError(f"unknown channel {channel!r}") from None

class PushNotifier(Notifier):                  # a new channel: no edits to the factory
    def send(self, to: str, text: str) -> str:
        return f"push to {to}: {text}"

NotifierFactory.register("push", PushNotifier)
assert NotifierFactory.create("push").send("u1", "hi") == "push to u1: hi"
assert isinstance(NotifierFactory.create("email"), EmailNotifier)
```

Names you will hear: a **simple factory** is the one above (one method picks the class). The GoF **factory method** lets a subclass decide what to create (an `Exporter` base with `make_writer()` overridden by `CsvExporter`). An **abstract factory** creates a family of related objects together (a UI kit that makes a matching button, checkbox and menu for one theme). In an interview, say "a factory with a registry" unless the problem really has families.

When not to: if there are two classes and no sign of a third, a plain constructor call is clearer.

### Builder: many optional parts, built step by step

Use a builder when an object has many optional fields, must be valid as a whole, and you want readable construction instead of a constructor with ten positional arguments. The builder collects the parts, then `build()` checks the rules once and returns a frozen object (its fields cannot be reassigned; it gets its own copy of the headers).

```python
from dataclasses import dataclass

@dataclass(frozen=True)
class HttpRequest:
    method: str
    url: str
    headers: dict[str, str]
    body: str | None
    timeout_s: float

class HttpRequestBuilder:
    def __init__(self, method: str, url: str) -> None:
        self._method, self._url = method.upper(), url
        self._headers: dict[str, str] = {}
        self._body: str | None = None
        self._timeout_s = 10.0

    def header(self, name: str, value: str) -> "HttpRequestBuilder":
        self._headers[name] = value
        return self                              # returning self allows chaining

    def json(self, body: str) -> "HttpRequestBuilder":
        self._body = body
        return self.header("Content-Type", "application/json")

    def timeout(self, seconds: float) -> "HttpRequestBuilder":
        self._timeout_s = seconds
        return self

    def build(self) -> HttpRequest:
        if self._method in ("GET", "HEAD") and self._body is not None:
            raise ValueError(f"{self._method} must not have a body")
        if self._timeout_s <= 0:
            raise ValueError("timeout must be positive")
        return HttpRequest(self._method, self._url, dict(self._headers), self._body, self._timeout_s)

req = HttpRequestBuilder("post", "/orders").json('{"sku": "A1"}').timeout(2).build()
assert req.method == "POST" and req.headers["Content-Type"] == "application/json" and req.timeout_s == 2
try:
    HttpRequestBuilder("get", "/orders").json("{}").build()
    raise AssertionError("a GET with a body should be refused")
except ValueError:
    pass
```

The Python shortcut: for a simple object, a `@dataclass` with keyword arguments and defaults already reads like a builder (`Pizza(size="L", cheese=True)`), and `__post_init__` can validate. Reach for a real builder when construction has steps, rules across fields, or several ways to fill a part (the `json()` method above sets a body and a header together).

### Singleton: one shared instance (use sparingly)

A singleton guarantees one instance and a global way to reach it: a configuration object, a connection pool, an ID generator. It is also the pattern interviewers most like to question, because it is global state: it hides dependencies and makes tests share data. Say that before you write one.

In Python, a module is already a singleton (it is imported once), so the honest answer is often "a module-level instance". If the interviewer wants a class, make construction thread-safe:

```python
import threading

class IdGenerator:
    _instance: "IdGenerator | None" = None
    _lock = threading.Lock()

    def __new__(cls) -> "IdGenerator":
        if cls._instance is None:                 # fast path, no lock once created
            with cls._lock:
                if cls._instance is None:         # check again inside the lock
                    inst = super().__new__(cls)
                    inst._next = 0
                    inst._counter_lock = threading.Lock()
                    cls._instance = inst
        return cls._instance

    def next_id(self) -> int:
        with self._counter_lock:
            self._next += 1
            return self._next

a, b = IdGenerator(), IdGenerator()
assert a is b and a.next_id() == 1 and b.next_id() == 2

ids: list[int] = []
threads = [threading.Thread(target=lambda: ids.extend(IdGenerator().next_id() for _ in range(1000))) for _ in range(4)]
for t in threads:
    t.start()
for t in threads:
    t.join()
assert len(set(ids)) == 4000                      # no duplicates across threads
```

The better design in most interviews: create one instance at startup and pass it to the classes that need it (dependency injection). You keep "only one" without the hidden global, and tests can pass a fake. In Java the idiomatic singleton is an `enum` with one value or a static holder class; mention it if the interviewer works in Java.

### Choosing, in one table

| You hear | Reach for | Not when |
| --- | --- | --- |
| "Support email, SMS, and later push" | Factory with a registry | Only one or two fixed classes |
| "Order has 12 optional fields and rules between them" | Builder (or a dataclass with validation) | Three required fields: a constructor is fine |
| "There must be exactly one X" | Pass one instance in; a singleton only if asked | You need different instances in tests |

### Drills (do them in your repo under lld/creational/)

- Add a `WhatsAppNotifier` without editing `NotifierFactory`. Then write a test that registers a fake notifier.
- Add a `retries(n)` step to the request builder and refuse `n > 5` in `build()`.
- Rewrite `IdGenerator` as a plain class passed into two services, and test each service with its own instance.

### In the interview

Name the pattern only after you have said the problem it solves: "payment methods will grow, so creation goes through one factory". Then show the smallest version. For singletons, lead with the testing cost and offer injection first.
