---
id: lld-wrappers
title: "Wrappers: Decorator, Adapter, Proxy and Facade, at CityPark's exit"
track: lld
kind: chapter
format: lesson
minutes: 60
summary: "Four patterns that all put one object in front of another, each for a different reason. Decorator adds behaviour, Adapter makes a foreign interface fit, Proxy controls access to a costly object, and Facade gives a tangle of parts one simple door. Learned by finishing CityPark's exit gate."
sources:
  - { title: "Gamma, Helm, Johnson, Vlissides, Design Patterns (1994): Decorator, Adapter, Proxy, Facade" }
  - { title: "Python docs, functools.wraps", url: "https://docs.python.org/3/library/functools.html#functools.wraps" }
  - { title: "Eric Freeman and Elisabeth Robson, Head First Design Patterns (2nd ed., O'Reilly, 2020), for the teaching approach" }
lastVerified: 2026-12-10
---

## Before you start

You need week 1's composition (an object holds a part behind an interface) and week 3's Strategy (CityPark's `Checkout` holds a `PricingRule`). Week 3 ended with a loose end: the member discount did not fit as a rival pricing rule, because it applies **on top of** any rule. This lesson ties that off.

All four patterns here draw the same picture: one object standing in front of another. What differs is **why** it stands there. Learn the why for each one; the picture you already know.

## The situation: the exit gate from week 3

Here is where week 3 left the gate. The checkout holds one pricing rule and asks it for the fee:

```python
from typing import Callable, Protocol

RATES = {"bike": 20, "car": 50}

class PricingRule(Protocol):
    def fee(self, vehicle: str, hours: int) -> int: ...

class HourlyRate:
    def fee(self, vehicle: str, hours: int) -> int:
        return RATES[vehicle] * hours

class WeekendRate:
    def fee(self, vehicle: str, hours: int) -> int:
        base = RATES[vehicle] * hours
        return base + base // 2

class Checkout:
    def __init__(self, rule: PricingRule) -> None:
        self.rule = rule

    def charge(self, vehicle: str, hours: int) -> int:
        if hours <= 0:
            raise ValueError("hours must be positive")
        return self.rule.fee(vehicle, hours)

assert Checkout(WeekendRate()).charge("car", 3) == 225
```

Four requests are waiting. Each one is solved by putting an object in front of another, and each for a different reason.

## Change request 1: members get 20% off, whatever the rule

> "Members get 20% off. On the hourly rate, the weekend rate, the night rate, all of them."

:::think
You may not edit `HourlyRate`, `WeekendRate` or `Checkout`: they work and they are tested. Where does the discount go? Sketch it before you read on. Then imagine next month's request, "add 18% GST to every bill". Does your idea still hold?
:::

## The obvious fix, and why it hurts

Inheritance looks natural: a member's weekend rate **is a** weekend rate, a bit cheaper.

```python
class MemberHourlyRate(HourlyRate):
    def fee(self, vehicle: str, hours: int) -> int:
        return super().fee(vehicle, hours) * 80 // 100

class MemberWeekendRate(WeekendRate):
    def fee(self, vehicle: str, hours: int) -> int:
        return super().fee(vehicle, hours) * 80 // 100

assert Checkout(MemberWeekendRate()).charge("car", 3) == 180
```

It works, so count what comes next:

- The same `* 80 // 100` line is copied into every subclass. Change the discount to 25% and you edit them all.
- The night rate from week 3 needs a `MemberFlatNightRate`. Every new rule needs its member twin.
- Then GST arrives: `GstHourlyRate`, `GstMemberHourlyRate`, `GstWeekendRate`, `GstMemberWeekendRate`... Three rules, two kinds of discount and two kinds of tax make twelve classes.

Each new feature **multiplies** the classes, because subclassing fixes a combination when you write the code. What we want is to combine features when the program runs, so that features **add** up.

## Decorator: the idea

**Decorator: wrap an object in another object that has the same interface. The wrapper does its one extra job and passes the rest of the work to the object inside. Because the wrapper looks exactly like what it wraps, you can wrap a wrapper.**

A real-world picture: a phone in a case, with a screen guard on top. It is still a phone, and you call people the same way. Each layer adds one thing (grip, scratch protection), you can add them in any order, and you can peel one off without touching the phone.

Three words you will hear:

- **Component**: the interface everyone shares. Here, `PricingRule`.
- **Concrete component**: the real thing at the centre. Here, `HourlyRate` or `WeekendRate`.
- **Decorator**: a wrapper that is a component and also holds one. Here, `MemberDiscount`.

## Decorator: the refactor, step by step

**Step 1: the wrapper holds an inner object of the same interface.** It does not know or care which rule is inside.

**Step 2: it offers the same method,** so the checkout cannot tell it apart from a plain rule.

**Step 3: the method calls the inner object and adds its one bit.**

```python
class MemberDiscount:
    def __init__(self, inner: PricingRule, percent_off: int = 20) -> None:
        self.inner, self.percent_off = inner, percent_off      # step 1: holds a rule

    def fee(self, vehicle: str, hours: int) -> int:            # step 2: same method
        full = self.inner.fee(vehicle, hours)                  # step 3: let the inner rule work,
        return full * (100 - self.percent_off) // 100          #         then add this wrapper's bit

assert Checkout(MemberDiscount(WeekendRate())).charge("car", 3) == 180
assert Checkout(MemberDiscount(HourlyRate())).charge("car", 3) == 120
```

One class replaced both subclasses, and it also works for rules nobody has written yet. `Checkout` did not change: it still calls `self.rule.fee(...)` and gets a number.

Step through one charge with the wrapper in place:

```scene
decorator-discount
```

## Decorator: prove it with a daily cap

The owner adds a rule: "No one pays more than 300 rupees for a day." That is one more wrapper. Nothing that works today is edited:

```python
class DailyCap:
    def __init__(self, inner: PricingRule, cap: int) -> None:
        self.inner, self.cap = inner, cap

    def fee(self, vehicle: str, hours: int) -> int:
        return min(self.inner.fee(vehicle, hours), self.cap)

# A member parks a car for 10 hours: 500 at the hourly rate.
assert Checkout(MemberDiscount(DailyCap(HourlyRate(), 300))).charge("car", 10) == 240   # cap, then 20% off
assert Checkout(DailyCap(MemberDiscount(HourlyRate()), 300)).charge("car", 10) == 300   # 20% off, then cap
```

Look at the last two lines. The **order** of the wrappers changes the price. The outer wrapper runs its bit last. Which order is right is a business question, not a coding one, so ask: "Is the cap before or after the member discount?" Asking it is a good interview moment.

## Change request 2: a new payment company

CityPark's code charges through its own small interface. Today a card machine sits behind it:

```python
class PaymentGateway(Protocol):
    def pay(self, amount_rupees: int, ref: str) -> bool: ...

class CardMachine:
    def __init__(self) -> None:
        self.charged: list[tuple[int, str]] = []

    def pay(self, amount_rupees: int, ref: str) -> bool:
        self.charged.append((amount_rupees, ref))
        return True
```

Finance signs with QuickPay, a UPI company. Their library is not ours and we cannot edit it. It speaks a different language: paise instead of rupees, a dictionary instead of a yes or no, and its own errors.

```python
class QuickPaySdk:                                  # the vendor's code: we cannot change it
    def __init__(self) -> None:
        self.txns: dict[str, int] = {}

    def create_txn(self, amount_paise: int, idempotency_key: str) -> dict:
        if amount_paise <= 0:
            raise RuntimeError("QP-400 invalid amount")
        self.txns.setdefault(idempotency_key, amount_paise)   # the same key twice is one payment
        return {"state": "CAPTURED", "paise": self.txns[idempotency_key]}
```

The obvious fix teaches every caller about QuickPay:

```python
def settle_v2(vendor: str, fee: int, ticket_id: str, card: CardMachine, sdk: QuickPaySdk) -> bool:
    if vendor == "card":
        return card.pay(fee, ticket_id)
    result = sdk.create_txn(fee * 100, idempotency_key=ticket_id)   # paise, their key name, their states
    return result["state"] == "CAPTURED"
```

Now the exit gate, the monthly-pass desk and the refund screen each contain this `if`, each with its own copy of "times 100" and "CAPTURED". When QuickPay renames a field, you hunt for every copy. When a second vendor arrives, every copy grows.

## Adapter: the idea

**Adapter: a small class that offers the interface your code expects, and does the work by calling the interface the other code offers. It translates; it adds no behaviour of its own.**

A real-world picture: an interpreter at a meeting. Neither side learns the other's language, and neither changes how it talks. The interpreter in the middle translates both ways, and nothing else.

```python
class PaymentFailed(Exception):
    pass

class QuickPayAdapter:
    def __init__(self, sdk: QuickPaySdk) -> None:
        self.sdk = sdk

    def pay(self, amount_rupees: int, ref: str) -> bool:          # our interface...
        try:
            result = self.sdk.create_txn(amount_rupees * 100, idempotency_key=ref)   # ...their call
        except RuntimeError as exc:
            raise PaymentFailed(str(exc)) from exc                  # their error becomes ours
        return result["state"] == "CAPTURED"                        # their status becomes our yes or no

def settle(gateway: PaymentGateway, fee: int, ticket_id: str) -> bool:
    return gateway.pay(fee, ticket_id)                              # knows nothing about vendors

sdk = QuickPaySdk()
assert settle(CardMachine(), 180, "T-1") and settle(QuickPayAdapter(sdk), 180, "T-2")
assert sdk.txns == {"T-2": 18000}                                   # 180 rupees went over as 18000 paise
try:
    QuickPayAdapter(sdk).pay(0, "T-3")
    raise AssertionError("a zero payment must fail")
except PaymentFailed:
    pass
```

Every conversion (rupees to paise, their status to a boolean, their exception to ours) lives inside the adapter. That is the whole point: when QuickPay changes, one class changes.

Adapter versus Decorator, in one line: **an adapter changes the interface and keeps the behaviour; a decorator keeps the interface and adds behaviour.**

## Change request 3: the number-plate camera is slow and costs money

The exit gate reads plates with a cloud service. Connecting to it is slow (it logs in first), and every call is billed. The gate takes two or three photos of each car, and often asks about the same photo twice.

```python
class PlateReader(Protocol):
    def read(self, photo_id: str) -> str: ...

class CloudPlateReader:
    connections = 0                                 # so the example can count logins

    def __init__(self) -> None:
        CloudPlateReader.connections += 1           # slow: opens a connection and logs in
        self.billed = 0

    def read(self, photo_id: str) -> str:
        self.billed += 1                            # every call costs money
        return "KA01-" + photo_id[-4:]              # stands in for the real recognition
```

Two wishes: don't connect at all until the first car of the day arrives, and never pay twice for the same photo. Both are about **access to one costly object**, not about new features of reading plates.

## Proxy: the idea

**Proxy: an object that stands in for one real object, with the same interface, and controls access to it. It might create the real object only when first needed, answer repeated questions itself, check permission, or reach the real object over a network.**

A real-world picture: a busy director's assistant. You talk to the assistant exactly as you would to the director. The assistant decides when to put you through, and answers the questions they have already heard without disturbing anyone.

```python
class PlateReaderProxy:
    def __init__(self, make_real: Callable[[], PlateReader]) -> None:
        self._make_real = make_real
        self._real: PlateReader | None = None      # not connected yet
        self._seen: dict[str, str] = {}

    def read(self, photo_id: str) -> str:
        if photo_id in self._seen:                 # asked before: answer it here, no bill
            return self._seen[photo_id]
        if self._real is None:                     # first real question: connect now
            self._real = self._make_real()
        plate = self._real.read(photo_id)
        self._seen[photo_id] = plate
        return plate

reader = PlateReaderProxy(CloudPlateReader)
assert CloudPlateReader.connections == 0           # building the proxy connected nothing
assert reader.read("photo-0042") == "KA01-0042"
assert reader.read("photo-0042") == "KA01-0042"    # the gate asks about the same photo again
assert CloudPlateReader.connections == 1 and reader._real.billed == 1
```

The gate code is given a `PlateReader` and never learns there is a proxy.

You may notice this proxy looks just like a decorator: same interface, holds the inner object, does a bit around the call. The code shape **is** the same. The difference is intent. A decorator adds a feature the caller chooses, and decorators are stacked freely. A proxy manages access to one particular real object, often creates that object itself, and the caller usually doesn't know it is there.

One flaw to remember: `_seen` grows forever. Bounding it to the most recent plates is this week's LRU cache problem.

## Change request 4: one button for the exit

Paying at the exit now touches five parts: the plate reader, the open tickets, the checkout, the payment gateway and the barrier. Here are the two small parts not built yet:

```python
class TicketStore:
    def __init__(self) -> None:
        self.open: dict[str, int] = {}             # plate -> hours parked (kept simple)

    def hours_for(self, plate: str) -> int:
        return self.open[plate]

    def close(self, plate: str) -> None:
        del self.open[plate]

class Barrier:
    def __init__(self) -> None:
        self.is_open = False

    def lift(self) -> None:
        self.is_open = True
```

The exit kiosk calls all five in order. So does the mobile app's "pay and leave" button, and the attendant's console. Each team wrote its own copy:

```python
def attendant_console_exit(reader: PlateReader, tickets: TicketStore, checkout: Checkout,
                           gateway: PaymentGateway, barrier: Barrier, photo_id: str) -> None:
    plate = reader.read(photo_id)
    fee = checkout.charge("car", tickets.hours_for(plate))
    barrier.lift()                                 # this copy lifts the barrier before paying
    gateway.pay(fee, plate)                        # and ignores a declined payment
    tickets.close(plate)
```

Three copies of the same steps, and one of them has the order wrong. Every caller has to know all five parts and the right order to call them in.

## Facade: the idea

**Facade: one simple class in front of a group of parts. It offers the few operations callers actually need and calls the parts in the right order. The parts still exist, and anyone who needs them can still use them directly.**

A real-world picture: a hotel's front desk. You ask one person for a room, a taxi or a wake-up call. Behind the desk are housekeeping, transport and the phone system, and you never need to know how they talk to each other.

```python
class ExitDesk:
    def __init__(self, reader: PlateReader, tickets: TicketStore, checkout: Checkout,
                 gateway: PaymentGateway, barrier: Barrier) -> None:
        self.reader, self.tickets, self.checkout = reader, tickets, checkout
        self.gateway, self.barrier = gateway, barrier

    def exit(self, photo_id: str, vehicle: str) -> str:
        plate = self.reader.read(photo_id)
        fee = self.checkout.charge(vehicle, self.tickets.hours_for(plate))
        if not self.gateway.pay(fee, plate):
            return f"{plate}: payment declined, barrier stays down"
        self.tickets.close(plate)
        self.barrier.lift()                        # only after the money is in
        return f"{plate} paid {fee}"

tickets = TicketStore()
tickets.open["KA01-0042"] = 3
barrier = Barrier()
desk = ExitDesk(PlateReaderProxy(CloudPlateReader), tickets,
                Checkout(MemberDiscount(WeekendRate())),       # a decorator
                QuickPayAdapter(QuickPaySdk()),                # an adapter
                barrier)
assert desk.exit("photo-0042", "car") == "KA01-0042 paid 180" and barrier.is_open

class DecliningGateway:
    def pay(self, amount_rupees: int, ref: str) -> bool:
        return False

tickets.open["KA01-0077"] = 2
strict = ExitDesk(PlateReaderProxy(CloudPlateReader), tickets, Checkout(HourlyRate()),
                  DecliningGateway(), closed := Barrier())
assert strict.exit("photo-0077", "car") == "KA01-0077: payment declined, barrier stays down"
assert not closed.is_open and "KA01-0077" in tickets.open
```

Read the construction of `desk` once more: a proxy, a decorator and an adapter, all hidden behind one facade. The kiosk, the app and the console now call `desk.exit(...)`, and the order of the steps lives in one place.

A facade holds **no business rules** of its own. Pricing lives in the rules and payment lives in the gateway. The facade only puts the calls in order. If you find yourself writing `if weekend` inside a facade, the rule has leaked into the wrong class.

## The four wrappers side by side

| Pattern | Same interface as what it wraps? | Why it stands in front | You hear |
| --- | --- | --- | --- |
| Decorator | Yes | To add a feature, stackable in any order | "add logging, retries, a discount, in any combination" |
| Adapter | No: it turns theirs into yours | To make a foreign interface fit | "we must use this vendor's SDK" |
| Proxy | Yes | To control access to one costly or remote object | "it's slow, it's remote, it costs per call, only some may use it" |
| Facade | No: it offers a new, smaller one | To give many parts one simple door | "callers keep making the same five calls" |

:::qa
? Is a Python `@decorator` the same as the Decorator pattern?
Same idea, different level. `@functools.lru_cache` wraps a **function** and returns one with the same call signature. The pattern wraps an **object** that has an interface. In an LLD round, when the thing you wrap is a class like `PaymentGateway`, they mean the class version. Use `functools.wraps` when you write function decorators, so the wrapped function keeps its name.
? Isn't a proxy just a decorator with a different name?
The code shape is the same. Say the intent: a decorator adds behaviour the caller asked for, and you stack several; a proxy guards access to one real object and often creates it. Interviewers care that you know why you wrapped, not which label you used.
? Could the adapter just inherit from QuickPaySdk instead of holding one?
That is a "class adapter", and it works. But then every QuickPay method leaks into your adapter, and callers can reach around your interface. Holding the SDK ("object adapter") exposes only what you chose. Prefer holding.
? Isn't a facade a god class in disguise?
Not if it stays thin. A facade calls other objects in order and returns a result. A god class does the work itself. If your facade grows rules, ifs about business cases or its own data, move those into the parts.
? How deep can decorators stack before it gets confusing?
Two or three is normal. Past that, debugging means peeling layers in your head. Build stacks in one place (a factory, from this week's creational lesson), so the order is written down once.
:::

## When not to use them

**Decorator:** one fixed extra that every caller always wants? Put it in the class. Decorators pay off when extras are optional and combine. **Adapter:** if you own both sides, change one to match the other instead. **Proxy:** caching or laziness that nobody measured is just more code; add a proxy when the cost is real (network, money, start-up time). **Facade:** a facade with one caller is a function in disguise; a facade over parts that are already simple adds a layer for nothing.

:::exercise Log every payment
Finance wants a log line for every payment, whichever company handles it: `"T-9: 50 ok"` or `"T-9: 50 declined"`. Finish `LoggedGateway` without editing `QuickPayAdapter` or `CardMachine`.
--- starter python
```python
class LoggedGateway:
    def __init__(self, inner: PaymentGateway, log: list[str]) -> None:
        ...   # your code

    def pay(self, amount_rupees: int, ref: str) -> bool:
        ...   # your code
```
--- examples
```python
def test_logs_ok_and_declined():
    """Both outcomes are logged in finance's format"""
    lines = []
    assert LoggedGateway(QuickPayAdapter(QuickPaySdk()), lines).pay(50, "T-9")
    assert not LoggedGateway(DecliningGateway(), lines).pay(50, "T-10")
    assert lines == ["T-9: 50 ok", "T-10: 50 declined"]
```
--- tests
```python
def test_the_answer_passes_through():
    """The wrapper returns exactly what the inner gateway returned"""
    card = CardMachine()
    assert LoggedGateway(card, []).pay(70, "T-1") is True
    assert card.charged == [(70, "T-1")]

def test_wrappers_stack():
    """A logged gateway can wrap another logged gateway"""
    a, b = [], []
    LoggedGateway(LoggedGateway(CardMachine(), a), b).pay(10, "T-2")
    assert a == ["T-2: 10 ok"] and b == ["T-2: 10 ok"]

def test_one_line_per_payment():
    """Each payment writes exactly one line"""
    lines = []
    g = LoggedGateway(CardMachine(), lines)
    g.pay(1, "A")
    g.pay(2, "B")
    assert lines == ["A: 1 ok", "B: 2 ok"]
```
--- checks
implements LoggedGateway PaymentGateway
unchanged QuickPayAdapter
unchanged CardMachine
--- change
QuickPay sometimes declines on the first try and accepts on the second. Add a `RetryingGateway(inner, tries)` that calls the inner gateway up to `tries` times until it succeeds. Do not edit `LoggedGateway`: stack the two, so finance still sees one line per payment.
--- change tests
```python
class _Flaky:
    def __init__(self, fails: int) -> None:
        self.fails, self.calls = fails, 0
    def pay(self, amount_rupees: int, ref: str) -> bool:
        self.calls += 1
        return self.calls > self.fails

def test_retry_until_ok():
    """A gateway that fails once succeeds on the second try"""
    flaky = _Flaky(1)
    assert RetryingGateway(flaky, 3).pay(10, "R-1") and flaky.calls == 2

def test_gives_up_after_tries():
    """After `tries` declines it gives up"""
    flaky = _Flaky(5)
    assert not RetryingGateway(flaky, 3).pay(10, "R-2") and flaky.calls == 3

def test_stacked_with_the_logger():
    """Logged around retrying: one line, ok"""
    lines = []
    assert LoggedGateway(RetryingGateway(_Flaky(1), 2), lines).pay(10, "R-3")
    assert lines == ["R-3: 10 ok"]
```
--- change answer
```python
class RetryingGateway:
    def __init__(self, inner: PaymentGateway, tries: int) -> None:
        self.inner, self.tries = inner, tries

    def pay(self, amount_rupees: int, ref: str) -> bool:
        for _ in range(self.tries):
            if self.inner.pay(amount_rupees, ref):
                return True
        return False
```
--- hint
It is a decorator: it is a `PaymentGateway` and holds one. Call the inner `pay`, then write the line.
--- answer
```python
class LoggedGateway:
    def __init__(self, inner: PaymentGateway, log: list[str]) -> None:
        self.inner, self.log = inner, log

    def pay(self, amount_rupees: int, ref: str) -> bool:
        ok = self.inner.pay(amount_rupees, ref)
        self.log.append(f"{ref}: {amount_rupees} {'ok' if ok else 'declined'}")
        return ok

lines: list[str] = []
assert LoggedGateway(QuickPayAdapter(QuickPaySdk()), lines).pay(50, "T-9")
assert not LoggedGateway(DecliningGateway(), lines).pay(50, "T-10")
assert lines == ["T-9: 50 ok", "T-10: 50 declined"]
```

Notice `LoggedGateway(QuickPayAdapter(...))`: a decorator wrapped around an adapter. They combine because both speak `PaymentGateway`.
:::

:::exercise A new domain: a weather widget
Your app expects `Thermometer.celsius(city: str) -> int`. The only weather feed you can buy offers `lookup(code: str) -> dict`, takes airport codes ("BLR", "BOM"), and answers `{"temp_f": 77}` in Fahrenheit. Each lookup is billed. Write an adapter for the feed, then a proxy that stops paying twice for the same city in one session.

The vendor's `WeatherFeed` is in the editor. Below it, write `FeedAdapter(feed)` and `CachedThermometer(real)`, each with `celsius(city)`. Cities: Bengaluru is BLR, Mumbai is BOM.
--- starter python
```python
class WeatherFeed:                                  # the vendor's code: do not change it
    def __init__(self) -> None:
        self.calls = 0
    def lookup(self, code: str) -> dict:
        self.calls += 1
        return {"BLR": {"temp_f": 77}, "BOM": {"temp_f": 95}}[code]

class FeedAdapter:
    def __init__(self, feed: WeatherFeed) -> None:
        ...   # your code

    def celsius(self, city: str) -> int:
        ...   # your code: city name to airport code, Fahrenheit to Celsius with (f - 32) * 5 // 9

class CachedThermometer:
    def __init__(self, real) -> None:
        ...   # your code

    def celsius(self, city: str) -> int:
        ...   # your code: ask the real thermometer only once per city
```
--- examples
```python
def test_adapter_converts():
    """The adapter turns the feed's Fahrenheit into Celsius"""
    assert FeedAdapter(WeatherFeed()).celsius("Bengaluru") == 25
```
--- tests
```python
def test_mumbai():
    """Mumbai is BOM, 95 F, so 35 C"""
    assert FeedAdapter(WeatherFeed()).celsius("Mumbai") == 35

def test_cache_pays_once_per_city():
    """Asking twice for a city costs one lookup"""
    feed = WeatherFeed()
    widget = CachedThermometer(FeedAdapter(feed))
    assert widget.celsius("Bengaluru") == 25 and widget.celsius("Bengaluru") == 25
    assert widget.celsius("Mumbai") == 35 and feed.calls == 2

def test_adapter_alone_does_not_cache():
    """Without the proxy, every call is a lookup"""
    feed = WeatherFeed()
    a = FeedAdapter(feed)
    a.celsius("Mumbai")
    a.celsius("Mumbai")
    assert feed.calls == 2

def test_proxy_wraps_any_thermometer():
    """The proxy works with any object that has celsius()"""
    class Fixed:
        def __init__(self) -> None:
            self.asked = 0
        def celsius(self, city: str) -> int:
            self.asked += 1
            return 30
    f = Fixed()
    c = CachedThermometer(f)
    assert c.celsius("Pune") == 30 and c.celsius("Pune") == 30 and f.asked == 1
```
--- checks
has-method FeedAdapter celsius
has-method CachedThermometer celsius
no-type-check CachedThermometer
--- hint
The adapter holds a small table from city name to code and does `(f - 32) * 5 // 9`. The proxy has the same `celsius` method and a dictionary of answers already fetched.
--- answer
```python
class Thermometer(Protocol):
    def celsius(self, city: str) -> int: ...

class FeedAdapter:
    CODES = {"Bengaluru": "BLR", "Mumbai": "BOM"}

    def __init__(self, feed: WeatherFeed) -> None:
        self.feed = feed

    def celsius(self, city: str) -> int:
        f = self.feed.lookup(self.CODES[city])["temp_f"]
        return (f - 32) * 5 // 9

class CachedThermometer:
    def __init__(self, real: Thermometer) -> None:
        self.real, self.seen = real, {}

    def celsius(self, city: str) -> int:
        if city not in self.seen:
            self.seen[city] = self.real.celsius(city)
        return self.seen[city]

feed = WeatherFeed()
widget = CachedThermometer(FeedAdapter(feed))
assert widget.celsius("Bengaluru") == 25 and widget.celsius("Bengaluru") == 25
assert widget.celsius("Mumbai") == 35 and feed.calls == 2
```
:::

## Your design toolbox

Added in this lesson:

- When features combine, wrap instead of subclassing, so features add up instead of multiplying (Decorator).
- Keep someone else's interface at the edge of your code: one class translates, and nothing else knows them (Adapter).
- Put cost and access rules (laziness, caching, permission) in front of the costly object, not in its callers (Proxy).
- When every caller repeats the same sequence of calls, give them one door that owns the order (Facade).

## Interview notes

### Decorator: wrap to add behaviour

A decorator has the same interface as the thing it wraps, does something extra, and delegates the rest. Wrappers stack in any order, which subclassing cannot do without a class for every combination (`RetryingLoggingCachingClient`...).

```python
class Fetcher(Protocol):
    def get(self, url: str) -> str: ...

class FlakyFetcher:
    """Stands in for a network client: fails the first `fails` calls."""
    def __init__(self, fails: int) -> None:
        self.fails, self.calls = fails, 0
    def get(self, url: str) -> str:
        self.calls += 1
        if self.calls <= self.fails:
            raise ConnectionError("timeout")
        return f"body of {url}"

class Retrying:
    def __init__(self, inner: Fetcher, attempts: int) -> None:
        self.inner, self.attempts = inner, attempts
    def get(self, url: str) -> str:
        for attempt in range(1, self.attempts + 1):
            try:
                return self.inner.get(url)
            except ConnectionError:
                if attempt == self.attempts:
                    raise
        raise AssertionError("unreachable")

class Caching:
    def __init__(self, inner: Fetcher) -> None:
        self.inner, self.cache = inner, {}
    def get(self, url: str) -> str:
        if url not in self.cache:
            self.cache[url] = self.inner.get(url)
        return self.cache[url]

raw = FlakyFetcher(fails=2)
client = Caching(Retrying(raw, attempts=3))       # cache outside, retries inside
assert client.get("/a") == "body of /a" and raw.calls == 3
assert client.get("/a") == "body of /a" and raw.calls == 3   # served from the cache
```

Python's `@decorator` syntax is the same idea for functions (use `functools.wraps`). Say which you mean: the class-level pattern is what an LLD round wants when the wrapped thing is an object with an interface. Wrapper order matters; say which runs first.

### Adapter: make a foreign interface fit

Your code talks to a `PaymentGateway` with `charge(paise, ref)`. A vendor SDK offers `make_payment(amount_in_rupees: float, idempotency_key)`. Write one small class that implements your interface by calling theirs.

```python
class ChargeGateway(Protocol):
    def charge(self, amount_paise: int, ref: str) -> bool: ...

class VendorSdk:                                   # not ours; we cannot change it
    def __init__(self) -> None:
        self.seen: dict[str, float] = {}
    def make_payment(self, amount_in_rupees: float, idempotency_key: str) -> dict:
        self.seen.setdefault(idempotency_key, amount_in_rupees)
        return {"status": "SUCCESS", "amount": self.seen[idempotency_key]}

class VendorAdapter:
    def __init__(self, sdk: VendorSdk) -> None:
        self.sdk = sdk
    def charge(self, amount_paise: int, ref: str) -> bool:
        result = self.sdk.make_payment(amount_paise / 100, idempotency_key=ref)
        return result["status"] == "SUCCESS"

gateway: ChargeGateway = VendorAdapter(VendorSdk())
assert gateway.charge(49_900, "order-17")
```

Keep conversions (units, status strings, their exceptions) inside the adapter: one place to change when the vendor changes. Prefer holding the SDK (object adapter) over inheriting from it (class adapter).

### Proxy and Facade

- **Proxy:** same interface as one real object; controls access to it. Kinds to name: virtual (create on first use), caching, protection (check permission), remote (the real object is across a network; an RPC client stub is a proxy). Same code shape as Decorator; the intent differs.
- **Facade:** a new, smaller interface over a group of parts, owning the order of calls (`ExitDesk.exit`, `OrderService.place_order`). It holds no business rules. Parts stay usable directly.

### Telling the four apart

Decorator keeps the interface and adds behaviour. Adapter changes the interface and keeps the behaviour. Proxy keeps the interface and controls access. Facade offers a new, simpler interface over many objects.

### Drills (do them in your repo under lld/patterns/)

- Add a `Logging` decorator to the fetcher and show both orders (logging outside or inside retries) and what each logs.
- Add a second payment vendor with its own adapter; show the exit code did not change.
- Add a protection proxy to the plate reader that refuses calls from devices not on an allow list.

### In the interview

Start from the need, name the pattern in one sentence, and show the smallest code. Interviewers mark you down for patterns with no need ("I wrapped it in a proxy for flexibility") and up for saying when not to use one.
