---
id: lld-solid
title: "SOLID, learned by refactoring CityPark's exit desk"
track: lld
kind: chapter
format: lesson
minutes: 90
summary: "Five rules for classes that are easy to change, plus coupling, cohesion, DRY, KISS and YAGNI, learned by taking one class that does everything and fixing it as five change requests arrive."
sources:
  - { title: "Robert C. Martin, Design Principles and Design Patterns (2000)" }
  - { title: "Barbara Liskov and Jeannette Wing, A Behavioral Notion of Subtyping (1994)", url: "https://dl.acm.org/doi/10.1145/197320.197383" }
  - { title: "Andrew Hunt and David Thomas, The Pragmatic Programmer (1999), for DRY" }
  - { title: "Eric Freeman and Elisabeth Robson, Head First Design Patterns (2nd ed., O'Reilly, 2020), for the teaching approach" }
lastVerified: 2026-12-09
---

## Before you start

You need week 1: classes, abstract classes with `ABC`, and passing parts in instead of building them inside ("has a"). This lesson is 90 minutes in two halves. **Part 1** covers S, O and L. **Part 2** covers I and D, then three short rules everyone quotes: DRY, KISS and YAGNI. Take a break between the halves if you need one.

SOLID is five rules of thumb for classes that stay easy to change. Nobody will ask you to recite them. You will be asked "what if we add X?", and a design that follows SOLID answers "one new class here", which is the answer interviewers want.

Two words come up in every LLD round and in this lesson:

- **Coupling** is how much one piece of code has to know about another. If changing class A forces you to edit class B, they are tightly coupled. Low coupling is good.
- **Cohesion** is how well the parts inside one class belong together. A class whose methods all serve one job has high cohesion. A class that prices tickets **and** formats emails **and** writes to a database has low cohesion. High cohesion is good.

Most of SOLID is a set of ways to get low coupling and high cohesion.

## The situation: one desk that does everything

CityPark's exit desk was written in a hurry. One class works out the fee, formats the receipt, emails it, and saves the ticket. It works:

```python
class SmtpMailer:
    """Stands in for a real email client. Building one would open a network connection."""
    sent: list[str] = []

    def send(self, to: str, text: str) -> None:
        SmtpMailer.sent.append(f"{to}: {text}")

class TicketDb:
    """Stands in for a real database table."""
    rows: dict[str, int] = {}

    def save(self, plate: str, fee: int) -> None:
        TicketDb.rows[plate] = fee

class ExitDesk:
    def __init__(self) -> None:
        self.mailer = SmtpMailer()                   # builds its own email client
        self.db = TicketDb()                         # and its own database

    def check_out(self, plate: str, vehicle: str, hours: int, weekend: bool, email: str) -> int:
        # 1. price
        if vehicle == "bike":
            fee = 20 * hours
        elif vehicle == "car":
            fee = 50 * hours
        else:
            raise ValueError(f"unknown vehicle {vehicle!r}")
        if weekend:
            fee += fee // 2
        # 2. receipt
        text = f"CityPark receipt\nPlate {plate}\n{hours} h\nRs {fee}"
        # 3. deliver and store
        self.mailer.send(email, text)
        self.db.save(plate, fee)
        return fee

desk = ExitDesk()
assert desk.check_out("KA-01", "car", 3, False, "asha@example.com") == 150
assert TicketDb.rows["KA-01"] == 150
```

Count the jobs in `check_out`: pricing, receipt text, email, storage. Four jobs in one method is the smell. It is not wrong today. It becomes wrong as soon as changes start arriving from four different directions.

## The change requests

Over one month, five requests arrive. Each one is a SOLID principle waiting to happen.

1. **Finance** changes the weekend surcharge, while the **design team** changes the receipt layout. Both edit `ExitDesk` the same week, and one breaks the other's work.
2. **Trucks** arrive, priced at 100 an hour.
3. **Monthly pass holders** leave for free. Someone writes a subclass whose pricing raises "pass holders don't pay".
4. The **entry kiosk** (no cash, no refunds) must implement the same `Terminal` interface as the staffed exit booth.
5. **QA** wants to test `check_out` without sending email or touching the database.

:::think
Before reading on: for each request, write the one line of `ExitDesk` you would have to edit. Which requests force you to edit the same method?
:::

The answer is unpleasant: requests 1, 2 and 5 all edit `check_out`, and request 5 cannot be done at all without editing `__init__`. Every request lands in the same 20 lines.

# Part 1: S, O and L

## S: single responsibility

**A class should have one reason to change.** "Reason to change" means one group of people who might ask for a change: finance changes prices, design changes receipts, IT changes email providers. If three groups can ask you to edit the same class, it has three responsibilities, and their changes will collide, which is exactly request 1.

The fix is to split by reason to change. Each part gets a clear name.

**Step 1: list the reasons.** Prices (finance), receipt text (design), delivery (IT), storage (IT).

**Step 2: move each into its own class.**

```python
class FeeCalculator:                                 # changes when finance changes prices
    def fee(self, vehicle: str, hours: int, weekend: bool) -> int:
        if vehicle == "bike":
            fee = 20 * hours
        elif vehicle == "car":
            fee = 50 * hours
        else:
            raise ValueError(f"unknown vehicle {vehicle!r}")
        return fee + fee // 2 if weekend else fee

class ReceiptFormatter:                              # changes when design changes the layout
    def text(self, plate: str, hours: int, fee: int) -> str:
        return f"CityPark receipt\nPlate {plate}\n{hours} h\nRs {fee}"
```

**Step 3: the desk now coordinates.** It asks each part to do its job and holds no business rules of its own.

```python
class ExitDeskV2:
    def __init__(self) -> None:
        self.calc = FeeCalculator()
        self.receipts = ReceiptFormatter()
        self.mailer = SmtpMailer()
        self.db = TicketDb()

    def check_out(self, plate: str, vehicle: str, hours: int, weekend: bool, email: str) -> int:
        fee = self.calc.fee(vehicle, hours, weekend)
        self.mailer.send(email, self.receipts.text(plate, hours, fee))
        self.db.save(plate, fee)
        return fee

assert ExitDeskV2().check_out("KA-02", "bike", 2, True, "ravi@example.com") == 60
```

Finance and design now edit different files. Their changes cannot collide. That is higher cohesion (each class has one job) and lower coupling (the receipt layout knows nothing about prices).

A trap: "one reason to change" does not mean "one method". `FeeCalculator` could have ten methods about pricing and still have one responsibility.

## O: open for extension, closed for modification

**Add new behaviour by adding code, not by editing code that already works.** Request 2 (trucks) means another `elif` in `FeeCalculator.fee`. Every edit to working code risks breaking bikes and cars, which were fine. Code that is "closed for modification" does not need editing for this kind of change; it is "open for extension" because new kinds plug in.

**Step 1: find the part that keeps growing.** The `if/elif` on vehicle type.

**Step 2: give each branch its own class behind one interface.**

**Step 3: look the class up instead of branching.**

```python
from abc import ABC, abstractmethod

class Rate(ABC):
    @abstractmethod
    def per_hour(self) -> int: ...

class BikeRate(Rate):
    def per_hour(self) -> int:
        return 20

class CarRate(Rate):
    def per_hour(self) -> int:
        return 50

class OpenFeeCalculator:
    def __init__(self, rates: dict[str, Rate]) -> None:
        self.rates = rates

    def fee(self, vehicle: str, hours: int, weekend: bool) -> int:
        rate = self.rates.get(vehicle)
        if rate is None:
            raise ValueError(f"unknown vehicle {vehicle!r}")
        fee = rate.per_hour() * hours
        return fee + fee // 2 if weekend else fee

rates: dict[str, Rate] = {"bike": BikeRate(), "car": CarRate()}
calc = OpenFeeCalculator(rates)
assert calc.fee("car", 3, False) == 150
```

Now prove it. Trucks are one new class and one new entry; `OpenFeeCalculator` was not edited:

```python
class TruckRate(Rate):
    def per_hour(self) -> int:
        return 100

rates["truck"] = TruckRate()
assert calc.fee("truck", 2, False) == 200
assert calc.fee("car", 3, False) == 150             # the old kinds are untouched
```

This is the polymorphism idea from week 1, used on purpose. Next week you will meet its name as a pattern: Strategy. Open/closed does not mean "never edit anything". It means: for the changes you expect (new vehicle types, here), the design should absorb them without edits.

## L: Liskov substitution

**Anything that works with a parent class must keep working when given a child class, with no surprises.** Named after Barbara Liskov, who stated it in 1987. It is the rule that keeps inheritance honest.

Request 3: pass holders leave free. Someone writes this:

```python
class PassHolderCalculator(OpenFeeCalculator):
    def fee(self, vehicle: str, hours: int, weekend: bool) -> int:
        raise ValueError("pass holders don't pay")

def nightly_total(calculator: OpenFeeCalculator, stays: list[tuple[str, int]]) -> int:
    return sum(calculator.fee(v, h, False) for v, h in stays)

assert nightly_total(calc, [("car", 2), ("bike", 1)]) == 120
try:
    nightly_total(PassHolderCalculator(rates), [("car", 2)])
    raise AssertionError("expected the substitution to break")
except ValueError:
    pass                                             # the report crashes on a perfectly valid input
```

`nightly_total` was written for any `OpenFeeCalculator` and was correct. Hand it the child, and it crashes. The child **accepted less** (refused to price anything) than the parent promised. That is a Liskov break, and it shows up far from where the bad subclass was written, which is why it is nasty.

The fix is to make the child keep the parent's promise: a pass holder's fee is a perfectly valid fee, it is just zero.

```python
class PassHolderCalculatorFixed(OpenFeeCalculator):
    def fee(self, vehicle: str, hours: int, weekend: bool) -> int:
        super().fee(vehicle, hours, weekend)        # still rejects an unknown vehicle, as the parent does
        return 0

assert nightly_total(PassHolderCalculatorFixed(rates), [("car", 2)]) == 0
```

Rule of thumb: **a child may accept more and promise more, never accept less or promise less.** Signs of a Liskov break: a child method that raises `NotImplementedError` or "not supported", a child that ignores an argument the parent honours, or calling code full of `isinstance` checks to avoid one child.

The classic textbook example is `Square(Rectangle)`. Code that sets width 5 and height 4 and expects area 20 gets 16 from a square that keeps its sides equal. A square is a rectangle in maths, but not in code where width and height can be set separately.

Step through the substitution: the report sums fees from a calculator, then the pass holder's subclass is handed in.

```scene
solid-liskov
```

# Part 2: I and D

## I: interface segregation

**Do not force a class to implement methods it does not need.** Request 4: CityPark has one `Terminal` interface for every machine. The staffed exit booth can do everything. The entry kiosk cannot take cash or give refunds, but the interface makes it write those methods anyway:

```python
class Terminal(ABC):
    @abstractmethod
    def print_ticket(self, plate: str) -> str: ...
    @abstractmethod
    def take_cash(self, rupees: int) -> None: ...
    @abstractmethod
    def refund(self, rupees: int) -> None: ...

class EntryKiosk(Terminal):
    def print_ticket(self, plate: str) -> str:
        return f"ticket for {plate}"

    def take_cash(self, rupees: int) -> None:
        raise NotImplementedError("the kiosk has no cash drawer")   # forced to exist

    def refund(self, rupees: int) -> None:
        raise NotImplementedError("the kiosk cannot refund")         # forced to exist
```

Two methods that only raise, which is also a Liskov break: code that takes any `Terminal` and calls `take_cash` crashes on a kiosk. A fat interface tends to produce exactly that.

The fix: small interfaces that each describe one ability. A machine implements the ones it really has.

```python
class TicketPrinter(ABC):
    @abstractmethod
    def print_ticket(self, plate: str) -> str: ...

class CashDrawer(ABC):
    @abstractmethod
    def take_cash(self, rupees: int) -> None: ...
    @abstractmethod
    def refund(self, rupees: int) -> None: ...

class Kiosk(TicketPrinter):                          # only what it can do
    def print_ticket(self, plate: str) -> str:
        return f"ticket for {plate}"

class ExitBooth(TicketPrinter, CashDrawer):          # a class may implement several small interfaces
    def __init__(self) -> None:
        self.cash = 0

    def print_ticket(self, plate: str) -> str:
        return f"exit ticket for {plate}"

    def take_cash(self, rupees: int) -> None:
        self.cash += rupees

    def refund(self, rupees: int) -> None:
        if rupees > self.cash:
            raise ValueError("not enough cash in the drawer")
        self.cash -= rupees

def end_of_day(drawers: list[CashDrawer]) -> None:  # asks only for the ability it needs
    for d in drawers:
        d.refund(0)

booth = ExitBooth()
booth.take_cash(150)
end_of_day([booth])                                  # a Kiosk cannot even be passed here: the bug is gone
assert Kiosk().print_ticket("KA-01") == "ticket for KA-01"
```

Functions now ask for the smallest interface they need (`end_of_day` wants a `CashDrawer`, nothing more), so they work with more classes and break less.

## D: dependency inversion

**High-level code (the business flow) should depend on interfaces, not on concrete low-level classes (email clients, databases). The concrete parts are passed in.** Request 5: QA cannot test `check_out`, because `ExitDeskV2.__init__` builds a real `SmtpMailer` and a real `TicketDb` itself. The desk is welded to them.

"Inversion" refers to the direction of the dependency. Before, the important class (the desk) depended on the details (SMTP, the database). After, both depend on a small interface that the desk owns, and the details are plugged in from outside.

**Step 1: write interfaces for what the desk needs**, in the desk's own words: "something that can deliver a receipt", "something that can store a ticket".

**Step 2: take them as constructor arguments** instead of building them.

**Step 3: production passes the real ones; tests pass fakes.**

```python
class Delivery(ABC):
    @abstractmethod
    def send(self, to: str, text: str) -> None: ...

class TicketStore(ABC):
    @abstractmethod
    def save(self, plate: str, fee: int) -> None: ...

class ExitDeskV3:
    def __init__(self, calc: OpenFeeCalculator, receipts: ReceiptFormatter,
                 delivery: Delivery, store: TicketStore) -> None:
        self.calc, self.receipts, self.delivery, self.store = calc, receipts, delivery, store

    def check_out(self, plate: str, vehicle: str, hours: int, weekend: bool, email: str) -> int:
        fee = self.calc.fee(vehicle, hours, weekend)
        self.delivery.send(email, self.receipts.text(plate, hours, fee))
        self.store.save(plate, fee)
        return fee

class FakeDelivery(Delivery):
    def __init__(self) -> None:
        self.sent: list[tuple[str, str]] = []
    def send(self, to: str, text: str) -> None:
        self.sent.append((to, text))

class MemoryStore(TicketStore):
    def __init__(self) -> None:
        self.rows: dict[str, int] = {}
    def save(self, plate: str, fee: int) -> None:
        self.rows[plate] = fee

fake, store = FakeDelivery(), MemoryStore()
desk = ExitDeskV3(calc, ReceiptFormatter(), fake, store)
assert desk.check_out("KA-03", "truck", 1, False, "meera@example.com") == 100
assert store.rows == {"KA-03": 100} and fake.sent[0][0] == "meera@example.com"
```

The test ran without email or a database. In production you would write `class SmtpDelivery(Delivery)` and `class PostgresStore(TicketStore)` and pass those in. The desk does not change. This is the dependency injection you met in week 1, now with its principle's name.

## DRY, KISS and YAGNI

Three short rules that interviewers quote alongside SOLID. Each one also stops SOLID from being overdone.

**DRY: don't repeat yourself.** Every rule should live in one place. The weekend surcharge `fee + fee // 2` appears in two of our calculators above. If finance changes it to 40%, you must find both. The fix is one function or one class that owns the rule. DRY is about **knowledge**, not text: two lines that look alike but mean different things (a weekend surcharge and a late-night surcharge that happen to both be 50% today) should stay separate, because they will change for different reasons.

**KISS: keep it simple.** Choose the simplest design that meets today's requirements and the changes you can actually see coming. A dict of rates is simpler than a plugin system that loads rate classes from files.

**YAGNI: you aren't gonna need it.** Do not build for a change nobody asked for. If CityPark has never mentioned helicopters, do not design a `LandingPad` interface. In an interview, the requirements you agreed in step 1 tell you which changes to design for; mention others as extensions instead of building them.

Notice the tension: open/closed says "make room for change", YAGNI says "only for change you expect". In a round, design the seams for the changes the interviewer has already hinted at, and say out loud which ones you are deliberately not building.

:::qa
? Do I need all five principles in every design?
No. They are tools for spotting problems, not a checklist to satisfy. In a typical LLD answer you will lean on S, O and D all the time, and mention L and I when a subclass or an interface looks wrong.
? Isn't splitting into many classes against KISS?
Sometimes. Splitting is worth it when the parts change for different reasons or must be tested apart. Splitting a 10-line class into five 2-line classes "for SOLID" makes the code harder to follow. If you cannot name a reason to change for each part, do not split.
? What is the difference between dependency inversion and dependency injection?
Inversion is the principle: depend on interfaces, not on concrete details. Injection is the technique: pass the concrete parts in from outside, usually through the constructor. You use injection to achieve inversion.
? How do I spot a Liskov break quickly?
Look for a subclass method that raises "not supported", ignores its input, or returns something the parent never would. Or for calling code that checks `isinstance` to avoid one particular child. Each means the child cannot really stand in for the parent.
? Is interface segregation only about abstract classes?
It is about any contract. A function that takes a whole `ParkingLot` but only reads `free_count()` is also asking for more than it needs; giving it a small interface (or just the number) is the same idea.
? Which principle matters most in interviews?
Open/closed, because the interviewer's favourite question is "what if we add X?". But it only works if the other four are in place: one responsibility per class, honest subclasses, small interfaces and injected parts.
:::

## When not to apply SOLID

On a 30-line script, a prototype, or a rule that has not changed in years, the "before" code is the better code: shorter and obvious. SOLID pays off where requirements keep moving and several people touch the code. The cost is more classes and more indirection, so a reader has to jump between files. Apply a principle when you can name the change it protects against.

:::exercise Finish the signup service
CityPark's app has a `SignupService` that validates an email, saves the user to a file, and sends a welcome email, all inside one method, building its own file writer and mailer. Finish the refactor below: split validation into `EmailValidator`, inject a `UserStore` and a `Delivery`, and keep `SignupService.signup` as a short coordinator. The asserts must pass with the fakes given.

Test with a `MemoryUsers(UserStore)` that keeps a list, and the `FakeDelivery` from the D section.
--- starter python
```python
class UserStore(ABC):
    @abstractmethod
    def add(self, email: str) -> None: ...

class EmailValidator:
    def check(self, email: str) -> None:
        ...   # your code: raise ValueError unless there is exactly one "@" and a "." after it

class SignupService:
    def __init__(self, validator: EmailValidator, store: UserStore, delivery: Delivery) -> None:
        ...   # your code

    def signup(self, email: str) -> None:
        ...   # your code: validate, store, then send "Welcome to CityPark"
```
--- examples
```python
class _Users(UserStore):
    def __init__(self) -> None:
        self.emails = []
    def add(self, email: str) -> None:
        self.emails.append(email)

def test_signup_stores_and_welcomes():
    """A good email is stored, then welcomed"""
    users, mail = _Users(), FakeDelivery()
    SignupService(EmailValidator(), users, mail).signup("asha@example.com")
    assert users.emails == ["asha@example.com"]
    assert mail.sent == [("asha@example.com", "Welcome to CityPark")]
```
--- tests
```python
def test_bad_emails_are_refused():
    """Emails without one @, a name, or a dot after the @ are refused"""
    for bad in ("not-an-email", "a@@b.com", "@example.com", "asha@example", "a@b@c.com"):
        try:
            EmailValidator().check(bad)
        except ValueError:
            continue
        raise AssertionError(f"{bad!r} should be refused")

def test_good_email_passes_the_validator():
    """A normal address passes the validator"""
    EmailValidator().check("ravi.k@city.park.in")

def test_nothing_is_stored_or_sent_for_a_bad_email():
    """A refused email is neither stored nor welcomed"""
    users, mail = _Users(), FakeDelivery()
    try:
        SignupService(EmailValidator(), users, mail).signup("nope")
    except ValueError:
        pass
    else:
        raise AssertionError("signup should raise ValueError")
    assert users.emails == [] and mail.sent == []

def test_parts_are_injected():
    """SignupService uses the store and delivery it was given"""
    class Spy(UserStore):
        def __init__(self) -> None:
            self.calls = 0
        def add(self, email: str) -> None:
            self.calls += 1
    spy = Spy()
    SignupService(EmailValidator(), spy, FakeDelivery()).signup("x@y.io")
    assert spy.calls == 1
```
--- checks
has-method EmailValidator check
max-method-lines SignupService 6
--- hint
`check` can split on "@": `name, _, domain = email.partition("@")`, then require `name`, a `"."` in `domain`, and `email.count("@") == 1`.
--- hint
`SignupService.__init__` stores the three parts. `signup` is three lines: one call to each part, in order. Which principle does each part satisfy?
--- answer
```python
class EmailValidator:
    def check(self, email: str) -> None:
        name, _, domain = email.partition("@")
        if email.count("@") != 1 or not name or "." not in domain:
            raise ValueError(f"not an email address: {email!r}")

class SignupService:
    def __init__(self, validator: EmailValidator, store: UserStore, delivery: Delivery) -> None:
        self.validator, self.store, self.delivery = validator, store, delivery

    def signup(self, email: str) -> None:
        self.validator.check(email)                  # S: validation has its own reason to change
        self.store.add(email)                        # D: storage is injected
        self.delivery.send(email, "Welcome to CityPark")

class MemoryUsers(UserStore):
    def __init__(self) -> None:
        self.emails: list[str] = []
    def add(self, email: str) -> None:
        self.emails.append(email)

users, mail = MemoryUsers(), FakeDelivery()
svc = SignupService(EmailValidator(), users, mail)
svc.signup("asha@example.com")
assert users.emails == ["asha@example.com"] and mail.sent == [("asha@example.com", "Welcome to CityPark")]
try:
    svc.signup("not-an-email")
    raise AssertionError("must be refused")
except ValueError:
    pass
assert users.emails == ["asha@example.com"]          # nothing stored for the bad one
```
:::

:::exercise A new domain: birds that cannot fly
A zoo app has `class Bird` with `fly()`, and `class Penguin(Bird)` whose `fly()` raises. A function `migrate(birds)` calls `fly()` on each. Name the principle that is broken, then redesign the classes so that `migrate` can only ever be given birds that fly, and a `Penguin` can still be a `Bird` (every bird can `eat()`).

The editor holds the broken first draft. Fix the design; the tests call `Bird`, `Flyer`, `Sparrow`, `Penguin` and `migrate`.
--- starter python
```python
class Bird(ABC):
    def eat(self) -> str:
        return "eating"

class Sparrow(Bird):
    def fly(self) -> str:
        return "sparrow flying"

class Penguin(Bird):
    def fly(self) -> str:
        raise NotImplementedError("penguins cannot fly")

    def swim(self) -> str:
        return "penguin swimming"

def migrate(birds: list[Bird]) -> list[str]:
    return [b.fly() for b in birds]
```
--- examples
```python
def test_sparrows_migrate():
    """A sparrow flies when it migrates"""
    assert migrate([Sparrow()]) == ["sparrow flying"]
```
--- tests
```python
def test_flyer_is_its_own_interface():
    """Flying is its own interface, and a sparrow has it"""
    assert issubclass(Sparrow, Flyer) and issubclass(Sparrow, Bird)

def test_a_penguin_is_a_bird_but_not_a_flyer():
    """A penguin is a bird that eats and swims, and is not a flyer"""
    p = Penguin()
    assert isinstance(p, Bird) and not isinstance(p, Flyer)
    assert p.eat() == "eating" and p.swim() == "penguin swimming"

def test_no_fake_fly_on_penguins():
    """A penguin has no fly() that only raises"""
    assert not hasattr(Penguin(), "fly")
```
--- checks
abstract Flyer
implements Sparrow Flyer
implements Penguin Bird
--- hint
This is a Liskov break, and the fix looks like interface segregation: which ability do not all birds share?
--- answer
```python
class Bird(ABC):
    def eat(self) -> str:
        return "eating"

class Flyer(ABC):
    @abstractmethod
    def fly(self) -> str: ...

class Sparrow(Bird, Flyer):
    def fly(self) -> str:
        return "sparrow flying"

class Penguin(Bird):                                 # a Bird, but not a Flyer: no fake fly()
    def swim(self) -> str:
        return "penguin swimming"

def migrate(flyers: list[Flyer]) -> list[str]:
    return [f.fly() for f in flyers]

assert migrate([Sparrow()]) == ["sparrow flying"]
assert Penguin().eat() == "eating" and not isinstance(Penguin(), Flyer)
```

`Penguin(Bird)` with a raising `fly()` broke Liskov: code written for any `Bird` crashed on it. Flying is an ability not all birds have, so it gets its own small interface (interface segregation), and `migrate` asks only for that interface.
:::

## Your design toolbox

Added in this lesson:

- One reason to change per class: split by who asks for the change.
- For changes you expect, add a class instead of editing an if/elif.
- A subclass must keep every promise its parent makes; "not supported" in a child is a design bug.
- Ask for the smallest interface you need.
- Business code depends on interfaces it owns; concrete details are passed in.
- Say which changes you are not designing for (YAGNI), and why.

## Interview notes

You will not be asked to recite SOLID. You will be asked "what if we add X?". A design that follows SOLID answers "a new class here". Name the principle as you use it ("I'm keeping pricing separate so the ticket class has one reason to change"); it shows judgement, which is what the round grades.

- **S, single responsibility:** one reason to change. An `Invoice` that totals, renders a PDF and emails it changes for three teams; split into `Invoice`, `InvoiceRenderer`, `InvoiceMailer`.
- **O, open/closed:** add behaviour by adding code. Replace `price(vehicle_type, hours)` with an `if/elif` per type by a `PricingRule` per type and a registry; a truck is a new class and one entry.
- **L, Liskov substitution:** anything that works with the parent works with the child. `Square(Rectangle)` breaks area code; `ReadOnlyAccount(Account)` that raises on `deposit` breaks deposit code. A child may accept more and promise more, never accept less or promise less.
- **I, interface segregation:** no class implements methods it does not need. Split a `Machine` with `print`, `scan`, `fax` into `Printer`, `Scanner`, `Fax`.
- **D, dependency inversion:** high-level policy depends on abstractions; inject the concrete parts. `OrderService(store: OrderStore)` instead of `self.db = PostgresOrders()` inside.
- **Coupling and cohesion:** aim for low coupling between classes and high cohesion inside each.
- **DRY, KISS, YAGNI:** one home per rule; the simplest design that fits; no seams for changes nobody asked for.

Drills (in your repo under `lld/solid/`): split a `User` that validates, saves to a file and emails (S, D); replace a `shipping_cost(country)` if/elif (O); fix `Penguin(Bird)` with `fly()` (L); split a `Worker` with `work()` and `eat()` so a `Robot` does not eat (I).
