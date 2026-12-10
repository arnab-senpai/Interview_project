---
id: lld-strategy-observer
title: "Strategy and Observer, on CityPark's exit gate and display boards"
track: lld
kind: chapter
format: lesson
minutes: 45
summary: "The two behavioural patterns that show up in almost every LLD round. Strategy swaps a rule behind one interface; Observer lets one object announce events to listeners it does not know. Both learned by growing CityPark's pricing and its display boards."
sources:
  - { title: "Gamma, Helm, Johnson, Vlissides, Design Patterns (1994), Strategy and Observer" }
  - { title: "Python docs, typing.Protocol", url: "https://docs.python.org/3/library/typing.html#typing.Protocol" }
  - { title: "Eric Freeman and Elisabeth Robson, Head First Design Patterns (2nd ed., O'Reilly, 2020), for the teaching approach" }
lastVerified: 2026-12-09
---

## Before you start

You need week 1's composition ("has a" a part behind an interface) and week 2's open/closed principle. This lesson gives two famous names to things you have half-built already. Strategy is composition applied to a **rule**. Observer is a way to **announce** that something happened without knowing who cares.

Look at the LLD problems in this plan: parking lot (pricing), elevator (scheduling), Splitwise (split types), ride booking (matching), notifications (subscribers), pub-sub (topics). Nearly all of them have a rule that varies or an event several parts care about. Learn these two well and you will use them in most rounds.

## The situation: CityPark's exit gate

You are building the exit gate. A driver hands over a ticket, the gate works out the fee, and the barrier lifts. The first version is short, and it works:

```python
def parking_fee(vehicle: str, hours: int) -> int:
    if vehicle == "bike":
        return 20 * hours
    elif vehicle == "car":
        return 50 * hours
    raise ValueError(f"unknown vehicle {vehicle!r}")

assert parking_fee("car", 3) == 150
```

Nothing is wrong with this code yet. Remember that: patterns are not for code like this. They are for what happens next.

## The change requests

On Monday the owner says: "On weekends, charge 50% more." On Wednesday: "Members get 20% off." On Friday: "Night parking from 10 pm to 6 am is a flat 100 rupees."

:::think
Before you read on, where would you put the weekend rule? Write the one line you would add. Then think about Friday's night rule: does your line still work?
:::

## The obvious fix, and why it hurts

Most of us add a parameter and an `if`. That is what a working programmer does on a deadline, so let us do it honestly:

```python
def parking_fee_v2(vehicle: str, hours: int, is_weekend: bool, is_member: bool) -> int:
    if vehicle == "bike":
        fee = 20 * hours
    elif vehicle == "car":
        fee = 50 * hours
    else:
        raise ValueError(f"unknown vehicle {vehicle!r}")
    if is_weekend:
        fee = fee + fee // 2          # weekend: 50% more
    if is_member:
        fee = fee * 80 // 100         # members: 20% off
    return fee

assert parking_fee_v2("car", 3, is_weekend=True, is_member=True) == 180
```

It still works. Now count what Friday's night rule costs:

- A fourth parameter, so **every caller** changes, including the tests and the gate code that already works.
- A new `if` that must sit in the right place: should the member discount apply to the flat night rate? The order of the `if`s is now a business rule hidden in code layout.
- The function changes for three different reasons: vehicle prices, calendar rules and membership. That breaks the single responsibility principle from last week.
- To test the night rule alone, you still have to pass `is_weekend` and `is_member`.

The real problem is not the `if`. It is that **the part that keeps changing (how to price) is welded to the part that stays the same (taking a ticket and charging it).**

## Strategy: the idea

**Strategy: when one step of a job can be done in several interchangeable ways, put each way in its own small class behind one shared method, and let the object doing the job hold one of them.**

A real-world picture: a phone charger with swappable plug heads. The charger (the job) does not change when you travel; you click in the plug for the country (the strategy). Nobody rewires the charger for Japan.

Three words you will hear:

- **Context**: the object doing the job. Here, the exit gate's `Checkout`.
- **Strategy interface**: the one method every way must offer. Here, `fee(vehicle, hours)`.
- **Concrete strategy**: one way of doing it. Here, `HourlyRate`, `WeekendRate`, `FlatNightRate`.

## Strategy: the refactor, step by step

**Step 1: name the step that varies.** It is "turn a vehicle and hours into rupees". Write that as an interface. In Python a `Protocol` says "anything with this method fits", without subclassing:

```python
from typing import Protocol

class PricingRule(Protocol):
    def fee(self, vehicle: str, hours: int) -> int: ...
```

**Step 2: move each rule into its own class.** Each class knows one rule and nothing else:

```python
RATES = {"bike": 20, "car": 50}

class HourlyRate:
    def fee(self, vehicle: str, hours: int) -> int:
        return RATES[vehicle] * hours

class WeekendRate:
    def fee(self, vehicle: str, hours: int) -> int:
        base = RATES[vehicle] * hours
        return base + base // 2
```

**Step 3: give the context a rule instead of flags.** `Checkout` keeps what never changes (checking the input, charging) and asks its rule for the number:

```python
class Checkout:
    def __init__(self, rule: PricingRule) -> None:
        self.rule = rule                    # has a rule: chosen when built, swappable later

    def charge(self, vehicle: str, hours: int) -> int:
        if hours <= 0:
            raise ValueError("hours must be positive")
        return self.rule.fee(vehicle, hours)

assert Checkout(HourlyRate()).charge("car", 3) == 150
assert Checkout(WeekendRate()).charge("car", 3) == 225
```

Notice what `Checkout` does not contain: no `if weekend`, no `if member`. It cannot tell which rule it holds, and it does not need to.

Step through it: one charge with the hourly rule, then the weekend rule plugs in and the checkout stays untouched.

```scene
strategy-pricing
```

## Strategy: prove it with Friday's change

The night rule is one new class. Nothing that works today is edited:

```python
class FlatNightRate:
    def __init__(self, flat: int) -> None:
        self.flat = flat                    # a strategy can carry its own settings

    def fee(self, vehicle: str, hours: int) -> int:
        return self.flat

checkout = Checkout(HourlyRate())
assert checkout.charge("car", 9) == 450
checkout.rule = FlatNightRate(100)          # the gate switches rule at 10 pm
assert checkout.charge("car", 9) == 100
```

Compare with the obvious fix: no caller changed, no parameter was added, and the night rule can be tested alone. Who decides which rule is active? Not `Checkout`. Something outside it reads the clock and sets the rule: often a small factory, which you meet in the creational lesson this week.

And the member discount? It does not fit as a rival rule, because it applies **on top of** any rule. That is a wrapper around a strategy, the Decorator pattern in week 4. Noticing that something does not fit a pattern is a good interview moment.

## Observer: a new kind of problem

Strategy handled a rule that varies. The next request is different.

> "Every floor has a display board showing free spots. When a car parks or leaves, the boards must update. Oh, and the mobile app wants the same updates. And analytics."

The obvious fix is to call each one from the lot:

```python
class Board:
    def __init__(self) -> None:
        self.free = 0
    def show(self, free: int) -> None:
        self.free = free

class LotThatCallsEveryone:
    def __init__(self, capacity: int, board: Board) -> None:
        self.free, self.board = capacity, board
        self.app_messages: list[str] = []

    def park(self) -> None:
        self.free -= 1
        self.board.show(self.free)                        # the lot knows about the board
        self.app_messages.append(f"{self.free} free")     # and the app
        # and analytics next week, and SMS alerts after that...

lot = LotThatCallsEveryone(10, Board())
lot.park()
assert lot.board.free == 9
```

Every new listener edits the lot. The lot now depends on boards, apps and analytics, none of which are its business, so it changes for every team (single responsibility again), and a crash in the app code stops cars from parking.

:::think
Before reading on: the lot needs to tell "whoever cares" that a spot was taken, without knowing who they are. What is the smallest thing the lot could keep, so new listeners can join without editing it?
:::

## Observer: the idea

**Observer: an object (the subject) keeps a list of listeners (observers). When something happens, it calls each one with the news. It does not know what they do with it, so adding a listener never edits the subject.**

A real-world picture: a newspaper subscription. The paper does not know who you are or what you do with it; it keeps a list of addresses and delivers to each. Subscribe or cancel any time, and the newsroom changes nothing.

## Observer: the refactor, step by step

**Step 1: define what a listener must offer.** One method that receives the event.

**Step 2: the subject keeps a list, with subscribe and unsubscribe.**

**Step 3: on every event, call each listener.** Protect the subject: one broken listener must not stop the others or the parking itself.

```python
from typing import Callable

class SpotListener(Protocol):
    def on_change(self, free: int) -> None: ...

class ObservableLot:
    def __init__(self, capacity: int) -> None:
        self.free = capacity
        self._listeners: list[SpotListener] = []

    def subscribe(self, listener: SpotListener) -> Callable[[], None]:
        self._listeners.append(listener)
        return lambda: self._listeners.remove(listener)   # call it to unsubscribe

    def park(self) -> None:
        if self.free == 0:
            raise ValueError("lot full")
        self.free -= 1
        self._announce()

    def leave(self) -> None:
        self.free += 1
        self._announce()

    def _announce(self) -> None:
        for listener in list(self._listeners):     # copy: a listener may unsubscribe itself
            try:
                listener.on_change(self.free)
            except Exception:                      # one broken listener must not stop the rest
                pass                               # in real code: log it

class FloorBoard:
    def __init__(self) -> None:
        self.shown = 0
    def on_change(self, free: int) -> None:
        self.shown = free

class AppFeed:
    def __init__(self) -> None:
        self.messages: list[str] = []
    def on_change(self, free: int) -> None:
        self.messages.append(f"{free} spots free")

lot = ObservableLot(10)
board, app = FloorBoard(), AppFeed()
lot.subscribe(board)
stop_app = lot.subscribe(app)
lot.park()
assert board.shown == 9 and app.messages == ["9 spots free"]
stop_app()                                         # the app unsubscribes
lot.leave()
assert board.shown == 10 and app.messages == ["9 spots free"]
```

Step through it: one car parks and the news goes out to every listener, then a new listener joins without the lot changing.

```scene
observer-boards
```

## Observer: prove it

Analytics wants every change. One new class and one `subscribe` call; `ObservableLot` is not edited:

```python
class Analytics:
    def __init__(self) -> None:
        self.samples: list[int] = []
    def on_change(self, free: int) -> None:
        self.samples.append(free)

class BrokenListener:
    def on_change(self, free: int) -> None:
        raise RuntimeError("bug in someone else's code")

stats = Analytics()
lot.subscribe(BrokenListener())                    # subscribed before analytics, and it crashes
lot.subscribe(stats)
lot.park()
assert stats.samples == [9] and board.shown == 9   # the crash did not stop the others, or the parking
```

## Both together: the shape of many LLD answers

A parking lot uses a pricing **Strategy** and announces spot changes to **Observers** (boards, the app). An elevator system uses a scheduling Strategy and announces "floor reached". Splitwise uses a split Strategy. Writing these two seams early, even before the details, is what makes a design read as extensible. You will build both into the full parking lot problem at the end of this week.

:::qa
? Isn't Strategy just "composition over inheritance" again?
Yes. Strategy is composition applied to one rule or algorithm. The pattern name is useful because interviewers recognise it: "a pricing strategy" is four words that explain a whole design.
? Could each strategy just be a function?
In Python, yes: `Callable[[str, int], int]` works, and is fine for a rule with no settings. Use a class when the rule has settings (the flat 100) or more than one method.
? How is Strategy different from State?
Same shape on a diagram, different owner of the switch. A strategy is chosen from outside and stays put until someone changes it. A state object chooses the next state itself, as part of its work, as in last week's vending machine.
? Should the subject push the data, or just say "something changed"?
Above, the lot pushes the free count (push model). The alternative passes only "changed" and each observer reads what it needs from the subject (pull model). Push is simpler; pull avoids sending data nobody uses, and suits observers that need different things.
? What if a listener is slow?
Listeners run one after another on the subject's thread, so a slow one slows parking. If that matters, put events on a queue and let a worker thread deliver them. That step, from Observer to a queue, is week 8's pub-sub problem.
? Why return an unsubscribe function?
A listener that never unsubscribes stays in the list, and in memory, as long as the subject lives. Returning a handle makes cleanup easy and obvious.
:::

## When not to use them

**Strategy:** one or two rules that are unlikely to change? Keep the `if`. Strategy pays off at the second change request, not the first. **Observer:** one listener that will always be there? A direct call is clearer. Observer hides the flow ("who reacts to this?" is no longer visible in the subject's code), so do not use it for steps that must happen in a fixed order as part of one operation, such as charging a card before lifting the barrier.

:::exercise Add an early-bird rate
Cars entering before 8 am pay a flat 60; bikes pay the normal hourly rate. Finish `EarlyBirdRate` so that it fits the `PricingRule` interface, without editing `Checkout`.
--- starter python
```python
class EarlyBirdRate:
    def fee(self, vehicle: str, hours: int) -> int:
        ...   # your code
```
--- examples
```python
def test_car_before_8_pays_flat_60():
    """A car that enters before 8 am pays a flat 60"""
    assert Checkout(EarlyBirdRate()).charge("car", 10) == 60
```
--- tests
```python
def test_bike_pays_the_hourly_rate():
    """A bike still pays the normal hourly rate"""
    assert Checkout(EarlyBirdRate()).charge("bike", 2) == 40

def test_short_car_stay_is_still_flat():
    """A one-hour car stay is still the flat 60"""
    assert Checkout(EarlyBirdRate()).charge("car", 1) == 60

def test_checkout_still_refuses_zero_hours():
    """Checkout still refuses zero hours"""
    try:
        Checkout(EarlyBirdRate()).charge("car", 0)
    except ValueError:
        return
    raise AssertionError("Checkout should refuse 0 hours")
```
--- checks
implements EarlyBirdRate PricingRule
unchanged Checkout
unchanged HourlyRate
--- change
Festival nights are coming: every vehicle pays double the hourly rate. Add a `FestivalRate` without editing `EarlyBirdRate` or `Checkout`.
--- change tests
```python
def test_festival_car_pays_double():
    """A car on a festival night pays double the hourly rate"""
    assert Checkout(FestivalRate()).charge("car", 2) == 200

def test_festival_bike_pays_double():
    """A bike on a festival night pays double too"""
    assert Checkout(FestivalRate()).charge("bike", 3) == 120
```
--- change answer
```python
class FestivalRate:
    def __init__(self) -> None:
        self.hourly = HourlyRate()

    def fee(self, vehicle: str, hours: int) -> int:
        return 2 * self.hourly.fee(vehicle, hours)
```
--- hint
Which existing class can you reuse for bikes? You can hold one inside `EarlyBirdRate`.
--- answer
```python
class EarlyBirdRate:
    def __init__(self) -> None:
        self.hourly = HourlyRate()          # reuse an existing strategy for bikes

    def fee(self, vehicle: str, hours: int) -> int:
        if vehicle == "car":
            return 60
        return self.hourly.fee(vehicle, hours)

assert Checkout(EarlyBirdRate()).charge("car", 10) == 60
assert Checkout(EarlyBirdRate()).charge("bike", 2) == 40
```
:::

:::exercise A new domain: sorting restaurants, and a price-drop alert
A food app sorts restaurants by distance, by rating, or by delivery time. Write a `SortOrder` strategy with two implementations and a `RestaurantList` that holds one. Then add an Observer: when a restaurant's delivery fee drops, every subscribed user gets "fee dropped at NAME".

Fill in the classes in the editor; the tests call these names.
--- starter python
```python
from dataclasses import dataclass, field

@dataclass
class Restaurant:
    name: str
    km: float
    rating: float
    fee: int
    _subscribers: list = field(default_factory=list)

    def subscribe(self, notify) -> None:
        ...   # your code: remember the listener (any function that takes one string)

    def set_fee(self, fee: int) -> None:
        ...   # your code: when the fee goes down, tell every listener "fee dropped at NAME"

class Nearest:
    def arrange(self, items: list[Restaurant]) -> list[Restaurant]:
        ...   # your code: closest first

class BestRated:
    def arrange(self, items: list[Restaurant]) -> list[Restaurant]:
        ...   # your code: highest rating first

class RestaurantList:
    def __init__(self, items: list[Restaurant], order) -> None:
        ...   # your code: hold the restaurants and the sort order

    def names(self) -> list[str]:
        ...   # your code: the names, in the order's order
```
--- examples
```python
def test_nearest_first():
    """Sorted by distance, the closest comes first"""
    dosa, pizza = Restaurant("Dosa Hut", 1.2, 4.6, 40), Restaurant("Pizza Co", 0.5, 4.1, 30)
    assert RestaurantList([dosa, pizza], Nearest()).names() == ["Pizza Co", "Dosa Hut"]
```
--- tests
```python
def test_best_rated_first():
    """Sorted by rating, the best comes first"""
    dosa, pizza = Restaurant("Dosa Hut", 1.2, 4.6, 40), Restaurant("Pizza Co", 0.5, 4.1, 30)
    assert RestaurantList([pizza, dosa], BestRated()).names() == ["Dosa Hut", "Pizza Co"]

def test_a_fee_drop_tells_every_listener():
    """A fee drop reaches every subscriber"""
    dosa = Restaurant("Dosa Hut", 1.2, 4.6, 40)
    a, b = [], []
    dosa.subscribe(a.append)
    dosa.subscribe(b.append)
    dosa.set_fee(25)
    assert a == ["fee dropped at Dosa Hut"] and b == ["fee dropped at Dosa Hut"]
    assert dosa.fee == 25

def test_a_fee_rise_tells_nobody():
    """A fee rise is not announced, but the fee still changes"""
    dosa = Restaurant("Dosa Hut", 1.2, 4.6, 40)
    inbox = []
    dosa.subscribe(inbox.append)
    dosa.set_fee(50)
    assert inbox == [] and dosa.fee == 50

def test_sorting_leaves_the_list_alone():
    """Sorting does not reorder the restaurants you passed in"""
    dosa, pizza = Restaurant("Dosa Hut", 1.2, 4.6, 40), Restaurant("Pizza Co", 0.5, 4.1, 30)
    items = [dosa, pizza]
    RestaurantList(items, Nearest()).names()
    assert items == [dosa, pizza]
```
--- checks
has-method RestaurantList names
no-type-check RestaurantList
--- hint
A strategy can be as small as one method returning a sorted list. The restaurant is the subject: it keeps its subscribers and announces in `set_fee` only when the new fee is lower.
--- answer
```python
from dataclasses import dataclass, field

@dataclass
class Restaurant:
    name: str
    km: float
    rating: float
    fee: int
    _subscribers: list[Callable[[str], None]] = field(default_factory=list)

    def subscribe(self, notify: Callable[[str], None]) -> None:
        self._subscribers.append(notify)

    def set_fee(self, fee: int) -> None:
        dropped = fee < self.fee
        self.fee = fee
        if dropped:
            for notify in list(self._subscribers):
                notify(f"fee dropped at {self.name}")

class SortOrder(Protocol):
    def arrange(self, items: list[Restaurant]) -> list[Restaurant]: ...

class Nearest:
    def arrange(self, items: list[Restaurant]) -> list[Restaurant]:
        return sorted(items, key=lambda r: r.km)

class BestRated:
    def arrange(self, items: list[Restaurant]) -> list[Restaurant]:
        return sorted(items, key=lambda r: -r.rating)

class RestaurantList:
    def __init__(self, items: list[Restaurant], order: SortOrder) -> None:
        self.items, self.order = items, order
    def names(self) -> list[str]:
        return [r.name for r in self.order.arrange(self.items)]

dosa, pizza = Restaurant("Dosa Hut", 1.2, 4.6, 40), Restaurant("Pizza Co", 0.5, 4.1, 30)
listing = RestaurantList([dosa, pizza], Nearest())
assert listing.names() == ["Pizza Co", "Dosa Hut"]
listing.order = BestRated()
assert listing.names() == ["Dosa Hut", "Pizza Co"]

inbox: list[str] = []
dosa.subscribe(inbox.append)
dosa.set_fee(50)                                   # a rise: nobody is told
dosa.set_fee(20)
assert inbox == ["fee dropped at Dosa Hut"]
```

An observer does not have to be a class: here a plain function (`inbox.append`) is the listener.
:::

## Your design toolbox

Added in this lesson:

- Find what varies and pull it out from what stays the same; hold the varying part behind an interface so it can be swapped (Strategy).
- When several parts must react to an event, let the source announce it to a list of listeners it does not know (Observer).
- Protect the subject from its listeners: copy the list before looping, isolate failures, and offer unsubscribe.

## Interview notes

### Strategy: the rule that varies

You hear "pricing can be hourly, flat or weekend", "split equally, by exact amounts or by percent", "pick the nearest or the least busy elevator". Each rule is a class (or a function) behind one interface; the object that uses it holds one and calls it. Adding a rule never edits the caller.

```python
from dataclasses import dataclass
from typing import Protocol

@dataclass(frozen=True)
class Expense:
    paid_by: str
    amount_paise: int          # money in the smallest unit, never floats
    members: tuple[str, ...]

class SplitStrategy(Protocol):
    def split(self, expense: Expense) -> dict[str, int]: ...

class EqualSplit:
    def split(self, expense: Expense) -> dict[str, int]:
        share, extra = divmod(expense.amount_paise, len(expense.members))
        # the first `extra` members pay one paisa more, so the parts always add up
        return {m: share + (1 if i < extra else 0) for i, m in enumerate(expense.members)}

class PercentSplit:
    def __init__(self, percents: dict[str, int]) -> None:
        if sum(percents.values()) != 100:
            raise ValueError("percents must add up to 100")
        self.percents = percents

    def split(self, expense: Expense) -> dict[str, int]:
        parts = {m: expense.amount_paise * self.percents[m] // 100 for m in expense.members}
        parts[expense.members[0]] += expense.amount_paise - sum(parts.values())   # rounding remainder
        return parts

class Ledger:
    def __init__(self) -> None:
        self.balances: dict[str, int] = {}     # positive: others owe them

    def add(self, expense: Expense, strategy: SplitStrategy) -> None:
        for member, owed in strategy.split(expense).items():
            if member != expense.paid_by:
                self.balances[member] = self.balances.get(member, 0) - owed
                self.balances[expense.paid_by] = self.balances.get(expense.paid_by, 0) + owed

ledger = Ledger()
ledger.add(Expense("asha", 1000, ("asha", "ravi", "meera")), EqualSplit())
assert EqualSplit().split(Expense("asha", 1000, ("asha", "ravi", "meera"))) == {"asha": 334, "ravi": 333, "meera": 333}
assert ledger.balances == {"ravi": -333, "asha": 666, "meera": -333}
ledger.add(Expense("ravi", 2000, ("ravi", "meera")), PercentSplit({"ravi": 25, "meera": 75}))
assert ledger.balances["meera"] == -333 - 1500 and sum(ledger.balances.values()) == 0
```

Points to say out loud:

- `Protocol` means any class with a matching `split` method fits; no inheritance needed. An `ABC` works too and fails earlier if a method is missing. Either is fine; be consistent.
- In Python a strategy can simply be a function (`Callable[[Expense], dict[str, int]]`). Use a class when the strategy has its own settings (the percents above) or several methods.
- Strategy versus State (from the vending machine): a Strategy is chosen by the caller and does not change by itself; a State object changes the machine's next state as part of its work.
- Money in integer paise, and an explicit rule for the remainder. Interviewers notice floats in money.

### Observer: one event, many listeners

You hear "when an order ships, email the customer, update analytics and notify the warehouse", "when a spot frees up, update the display board". The subject keeps a list of observers and calls each one when something happens. It does not know what they do, so adding a new listener does not touch the subject.

```python
from collections import defaultdict
from typing import Callable

Handler = Callable[[dict], None]

class EventBus:
    """A small in-process subject: observers subscribe to an event name."""

    def __init__(self) -> None:
        self._subs: dict[str, list[Handler]] = defaultdict(list)

    def subscribe(self, event: str, handler: Handler) -> Callable[[], None]:
        self._subs[event].append(handler)
        return lambda: self._subs[event].remove(handler)      # call it to unsubscribe

    def publish(self, event: str, payload: dict) -> list[Exception]:
        errors = []
        for handler in list(self._subs[event]):    # copy: a handler may unsubscribe itself
            try:
                handler(payload)
            except Exception as exc:               # one broken listener must not stop the rest
                errors.append(exc)
        return errors

sent: list[str] = []
bus = EventBus()
stop_email = bus.subscribe("order_shipped", lambda p: sent.append(f"email {p['order']}"))
bus.subscribe("order_shipped", lambda p: sent.append(f"analytics {p['order']}"))
bus.subscribe("order_shipped", lambda p: 1 / 0)              # a buggy listener

errors = bus.publish("order_shipped", {"order": "A7"})
assert sent == ["email A7", "analytics A7"] and len(errors) == 1
stop_email()
bus.publish("order_shipped", {"order": "B2"})
assert sent[-1] == "analytics B2" and "email B2" not in sent
```

Points to say out loud:

- **Push or pull:** above, the subject pushes the data in the payload. The alternative passes only "something changed" and observers read what they need. Push is simpler; pull avoids sending data nobody uses.
- **Failure isolation:** one listener raising must not stop the others or the subject's own work. Collect or log errors.
- **Ordering and threads:** handlers run in subscription order on the publisher's thread. A slow handler slows the publisher. If that matters, hand events to a queue and process them on a worker: that is the step from Observer to pub-sub, which is week 8's problem.
- **Leaks:** a subscriber that never unsubscribes stays alive as long as the subject does. Return an unsubscribe handle, as above.

### Both together: the shape of many LLD answers

A parking lot uses a pricing Strategy and publishes "spot freed" to Observers (display boards). An elevator system uses a scheduling Strategy and publishes "floor reached". Writing the two seams early, even before the details, is what makes a design read as extensible.

### Drills (do them in your repo under lld/behavioural/)

- Add `ExactSplit` (amounts given per member) and refuse it when the amounts do not add up to the expense.
- Make `EventBus.publish` asynchronous with `queue.Queue` and one worker thread; keep the failure isolation.
- Write a test that proves adding a new split type did not change `Ledger`.

### In the interview

Say the variation first ("the split rule will change"), name the seam ("a SplitStrategy interface"), show one implementation, and mention the others by name. For events, say who publishes, who listens, and what happens when a listener fails.
