---
id: lld-strategy-observer
title: "Strategy and Observer"
track: lld
kind: chapter
minutes: 45
summary: "The two behavioural patterns that show up in almost every LLD round: Strategy swaps an algorithm behind one interface, Observer lets one object announce changes to many listeners without knowing them."
sources:
  - { title: "Gamma, Helm, Johnson, Vlissides, Design Patterns (1994), Strategy and Observer" }
  - { title: "Python docs, typing.Protocol", url: "https://docs.python.org/3/library/typing.html#typing.Protocol" }
lastVerified: 2026-12-08
---

## Why these two

Look at the LLD problems in this plan: parking lot (pricing rules), elevator (scheduling), Splitwise (split types), ride booking (matching), notifications (subscribers), pub-sub (topics). Nearly all of them have a rule that varies (Strategy) or an event several parts care about (Observer). Learn these two well and you will use them in most rounds.

## Strategy: the rule that varies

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

## Observer: one event, many listeners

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

## Both together: the shape of many LLD answers

A parking lot uses a pricing Strategy and publishes "spot freed" to Observers (display boards). An elevator system uses a scheduling Strategy and publishes "floor reached". Writing the two seams early, even before the details, is what makes a design read as extensible.

## Drills (do them in your repo under lld/behavioural/)

- Add `ExactSplit` (amounts given per member) and refuse it when the amounts do not add up to the expense.
- Make `EventBus.publish` asynchronous with `queue.Queue` and one worker thread; keep the failure isolation.
- Write a test that proves adding a new split type did not change `Ledger`.

## In the interview

Say the variation first ("the split rule will change"), name the seam ("a SplitStrategy interface"), show one implementation, and mention the others by name. For events, say who publishes, who listens, and what happens when a listener fails.
