---
id: lld-vending-machine
title: "LLD problem: vending machine (and the State pattern)"
track: lld
kind: problem
format: lesson
minutes: 75
summary: "A machine that behaves differently depending on its mode. Starts from an if/else on a mode string, shows why it breaks when a mode is added, then teaches the State pattern and builds the reference design with change-making."
sources:
  - { title: "Gamma, Helm, Johnson, Vlissides, Design Patterns (1994), the State pattern" }
  - { title: "Python docs, enum", url: "https://docs.python.org/3/library/enum.html" }
  - { title: "Eric Freeman and Elisabeth Robson, Head First Design Patterns (2nd ed., O'Reilly, 2020), for the teaching approach" }
lastVerified: 2026-12-09
---

## The ask, and try it first

> "Design a vending machine."

CityPark's lobby has one, so it is our machine. Give it 25 minutes with the seven-step template before reading on. This problem teaches a pattern you have not met yet, **State**, so expect to get stuck on the shape of the code. That is the point: the walkthrough will show you why a plain if/else gets messy, and what to do about it.

## Step 1: requirements, as a conversation

- **You:** What does it sell, and how is it organised?
- **Interviewer:** Slots, each with one product, a price and a count.
- **You:** How do people pay? Coins, notes, cards?
- **Interviewer:** Coins and notes. Cards later, maybe.
- **You:** What happens step by step for a customer?
- **Interviewer:** Insert money, pick a slot, get the item and change. They can cancel and get their money back.
- **You:** What if the item is sold out, or they have not paid enough?
- **Interviewer:** Tell them, and keep their money in the machine so they can pick something else.
- **You:** Does the machine have its own coins for change? What if it cannot make exact change?
- **Interviewer:** It has a coin box. If it cannot make change, refuse the sale and refund.
- **You:** Can an operator restock or take cash out? Several customers at once?
- **Interviewer:** Restock, yes. One customer at a time.

Agreed:

- Slots hold one product each, with a price and a count.
- Insert money, select a slot, get the item and change; cancel refunds the inserted money.
- Sold out or not enough paid: say so and keep the inserted money.
- Change comes from the coins the machine holds; if exact change is impossible, refuse the sale and refund.
- The operator can restock. Out of scope: card payments (an extension), several customers at once.

## Steps 2 to 4: nouns to classes

| Noun | Becomes | Why |
| --- | --- | --- |
| machine | class `VendingMachine` | the object customers talk to |
| slot, product, price, count | class `Slot` (product is just a name) | data plus a count that changes |
| coins, notes, coin box | class `CoinBox` (count per denomination) | owns the rule for making change |
| customer, operator | not classes | actors who call methods |
| money inserted | field on the machine | belongs to the current customer |

Verbs: insert, select, cancel, restock. And one hidden noun the requirements never say aloud: the machine's **mode**. "Insert money first" only makes sense when no money is in; "cancel" only does something when money is in. What the machine does depends on what has already happened.

## Version 1: a mode string and if/else

The natural first version keeps the mode in a string and checks it in every method:

```python
class SimpleMachine:
    def __init__(self, price: int, count: int) -> None:
        self.price, self.count = price, count
        self.mode = "idle"                           # "idle" or "has_money"
        self.paid = 0

    def insert(self, amount: int) -> None:
        if self.mode == "idle":
            self.paid = amount
            self.mode = "has_money"
        elif self.mode == "has_money":
            self.paid += amount

    def select(self) -> int:
        if self.mode == "idle":
            raise ValueError("insert money first")
        elif self.mode == "has_money":
            if self.count == 0:
                raise ValueError("sold out")
            if self.paid < self.price:
                raise ValueError(f"insert {self.price - self.paid} more")
            change, self.paid = self.paid - self.price, 0
            self.count -= 1
            self.mode = "idle"
            return change
        raise AssertionError("unknown mode")

    def cancel(self) -> int:
        if self.mode == "has_money":
            refund, self.paid = self.paid, 0
            self.mode = "idle"
            return refund
        return 0

m = SimpleMachine(price=20, count=1)
m.insert(50)
assert m.select() == 30 and m.mode == "idle"
```

It works for two modes. Look at its shape: every method is an `if` over the modes. Put the modes and actions in a table and you see the real design hiding inside:

| Mode | insert | select | cancel |
| --- | --- | --- | --- |
| idle | keep money, go to has_money | "insert money first" | nothing |
| has_money | add to money | sell, give change, go to idle | refund, go to idle |

## The change request: a maintenance mode

> "When the operator opens the machine, every customer action must say 'out of service'."

:::think
Before reading on: count how many places in `SimpleMachine` you would edit to add a "maintenance" mode. Which method is the easiest to forget?
:::

Three methods, one new branch each, plus the operator's own methods. And `cancel` is the easy one to forget: it has no `elif` for unknown modes, so a forgotten branch silently returns 0 and keeps the customer's money. With 4 modes and 5 actions, the table has 20 cells scattered across 5 methods. Every new mode is an edit in every method, which is the open/closed problem again, and the rules for one mode are spread across the whole class, which is low cohesion.

## The idea: the State pattern

**State: when an object's behaviour depends on its mode, make each mode a class with the same methods. The object holds its current mode object and passes every call to it. Each mode decides what to do, and which mode comes next.**

A real-life picture: the same button on a phone. When the phone is ringing, it answers; during a call, it hangs up; when idle, it wakes the screen. The button does not check a mode string; the phone's current mode decides what the press means.

Read the table above by rows instead of columns: each row becomes one class. The machine stops branching and just forwards.

```text
            insert(coin)                 select() succeeds / cancel()
  [Idle] ------------------> [HasMoney] ------------------------------> [Idle]
                              |    ^
                              +----+  insert(coin): add to money
  operator open() from any state --> [Maintenance] -- operator close() --> [Idle]
```

## The refactor, step by step

**Step 1: write the interface every state must answer.** One method per customer action. Each takes the machine, so the state can read and change it.

**Step 2: one class per row of the table.** `Idle.select` raises "insert money first"; `HasMoney.select` sells. Each class holds only its own row's rules.

**Step 3: the machine forwards every call** to `self.state`, and a state moves the machine on by setting `m.state = Idle()`.

**Step 4: put change-making in its own class,** `CoinBox`, because it has its own rule (greedy, below) and its own reason to change.

Here is the full reference design. Read `State`, `Idle` and `HasMoney` first: they are the table, one row per class.

```python
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass

DENOMS = (500, 200, 100, 50, 20, 10, 5, 2, 1)   # rupees, largest first


@dataclass
class Slot:
    code: str
    product: str
    price: int
    count: int


class CoinBox:
    def __init__(self, stock: dict[int, int] | None = None) -> None:
        self.stock: dict[int, int] = {d: 0 for d in DENOMS}
        for d, n in (stock or {}).items():
            self.stock[d] += n

    def add(self, coins: dict[int, int]) -> None:
        for d, n in coins.items():
            self.stock[d] += n

    def remove(self, coins: dict[int, int]) -> None:
        for d, n in coins.items():
            self.stock[d] -= n

    def take_change(self, amount: int) -> dict[int, int] | None:
        """Greedy with the coins on hand; None (and nothing taken) if exact change is impossible."""
        plan: dict[int, int] = {}
        left = amount
        for d in DENOMS:
            use = min(left // d, self.stock[d])
            if use:
                plan[d] = use
                left -= use * d
        if left:
            return None
        for d, n in plan.items():
            self.stock[d] -= n
        return plan


class State(ABC):
    @abstractmethod
    def insert(self, m: VendingMachine, denom: int) -> None: ...
    @abstractmethod
    def select(self, m: VendingMachine, code: str) -> tuple[str, dict[int, int]]: ...
    @abstractmethod
    def cancel(self, m: VendingMachine) -> dict[int, int]: ...


class Idle(State):
    def insert(self, m: VendingMachine, denom: int) -> None:
        m.inserted[denom] = m.inserted.get(denom, 0) + 1
        m.state = HasMoney()

    def select(self, m: VendingMachine, code: str) -> tuple[str, dict[int, int]]:
        raise ValueError("insert money first")

    def cancel(self, m: VendingMachine) -> dict[int, int]:
        return {}


class HasMoney(State):
    def insert(self, m: VendingMachine, denom: int) -> None:
        m.inserted[denom] = m.inserted.get(denom, 0) + 1

    def select(self, m: VendingMachine, code: str) -> tuple[str, dict[int, int]]:
        slot = m.slots.get(code)
        if slot is None:
            raise ValueError(f"no slot {code}")
        if slot.count == 0:
            raise ValueError(f"{slot.product} is sold out")
        paid = sum(d * n for d, n in m.inserted.items())
        if paid < slot.price:
            raise ValueError(f"insert {slot.price - paid} more")
        m.box.add(m.inserted)                       # the inserted money now counts as change stock
        change = m.box.take_change(paid - slot.price)
        if change is None:
            m.box.remove(m.inserted)                # cannot make change: give back the very coins inserted
            refund, m.inserted = m.inserted, {}
            m.state = Idle()
            raise ValueError(f"no exact change; refunded {sum(d * n for d, n in refund.items())}")
        slot.count -= 1
        m.inserted = {}
        m.state = Idle()
        return slot.product, change

    def cancel(self, m: VendingMachine) -> dict[int, int]:
        refund, m.inserted = m.inserted, {}
        m.state = Idle()
        return refund


class VendingMachine:
    def __init__(self, slots: list[Slot], box: CoinBox) -> None:
        self.slots = {s.code: s for s in slots}
        self.box = box
        self.inserted: dict[int, int] = {}
        self.state: State = Idle()

    def insert(self, denom: int) -> None:
        if denom not in DENOMS:
            raise ValueError(f"cannot accept {denom}")
        self.state.insert(self, denom)

    def select(self, code: str) -> tuple[str, dict[int, int]]:
        return self.state.select(self, code)

    def cancel(self) -> dict[int, int]:
        return self.state.cancel(self)

    def restock(self, code: str, count: int) -> None:
        self.slots[code].count += count
```

A test of the main flow and two failure paths:

```python
def test_vending() -> None:
    vm = VendingMachine([Slot("A1", "Water", 20, 1)], CoinBox({10: 2, 5: 2}))
    vm.insert(50)
    item, change = vm.select("A1")
    assert item == "Water" and change == {10: 2, 5: 2}   # 30 back: no 20s in the box, so 10+10+5+5
    vm.insert(20)
    try:
        vm.select("A1")
        raise AssertionError("should be sold out")
    except ValueError as e:
        assert "sold out" in str(e)
    assert vm.cancel() == {20: 1}
    # No exact change: a 500 note for a 20 item with an empty box is refused and refunded.
    vm2 = VendingMachine([Slot("B1", "Chips", 20, 5)], CoinBox())
    vm2.insert(500)
    try:
        vm2.select("B1")
        raise AssertionError("should refuse")
    except ValueError as e:
        assert "refunded 500" in str(e)
    assert vm2.box.stock[500] == 0 and vm2.slots["B1"].count == 5

test_vending()
```


## Change-making, explained

`CoinBox.take_change` is **greedy**: it takes as many of the largest coin as fit, then the next, and so on. Greedy gives the fewest coins for Indian denominations (1, 2, 5, 10, 20, 50, 100, 200, 500), because they form a "canonical" coin system. Say two things out loud in the round:

- Greedy is not optimal for every coin system. With coins 1, 3 and 4, greedy pays 6 as 4 + 1 + 1, but 3 + 3 is fewer.
- With a **limited** stock of coins, greedy can fail when another mix would succeed. Suppose the box holds one 50 and three 20s, and the change due is 60. Greedy takes the 50, then needs a 10 it does not have, and refuses the sale; yet 20 + 20 + 20 would have worked. The fix is a small coin-change search over the coins on hand, at a higher cost.

Note also the order inside `HasMoney.select`: the inserted money is added to the box **before** computing change, because the customer's own coins can be used as change. If change fails, exactly those coins come back out.

## Mistakes reviewers see

- **A sold-out state for the whole machine.** Sold out is a property of one slot, not of the machine; the other slots still sell.
- **Floats for money.** Use whole rupees or paise.
- **Change computed before the inserted money is counted.** You refuse sales you could have made.
- **States that hold customer data.** Keep money inserted on the machine; states should be stateless rules, which is why `Idle()` can be created freely.
- **Strategy where State is needed.** Next week you will meet Strategy, which looks the same on a diagram. The difference: a strategy is chosen by the caller and stays put; a state chooses the **next** state itself.

:::qa
? Isn't an enum and a match statement enough?
For two modes and three actions, yes, and it is easier to read. State pays off when modes and actions grow, or when each mode has real logic. Say that trade-off in the round instead of always reaching for the pattern.
? Why does every state method take the machine `m`?
So the state can read the slots and the coin box, and move the machine to the next state. The alternative is to give each state a reference to the machine when it is built; both are fine.
? Why are `Idle()` and `HasMoney()` created again each time?
They hold no data of their own, so a new one costs nothing and cannot carry stale values. You could also keep one shared instance of each.
? Where would card payments go?
Not in the states. Payment is a separate choice: a `PaymentMethod` interface with `Cash` and `Card`. The state machine stays the same; only what counts as "paid" changes. That is composition from week 1.
? Is `assert` inside `test_vending` how I should test in the round?
Plain asserts in a function are fine in a round, and quick to write. In your repo, the same function runs under pytest without changes.
:::

:::exercise Add the maintenance state
Finish `Maintenance`: every customer action raises "out of service", and the machine gets `open_for_service()` and `close_service()` for the operator. Opening refunds any money a customer had inserted. Check that `Idle` and `HasMoney` did not need any edits.
--- starter python
```python
class Maintenance(State):
    def insert(self, m: VendingMachine, denom: int) -> None:
        ...   # your code

    def select(self, m: VendingMachine, code: str) -> tuple[str, dict[int, int]]:
        ...   # your code

    def cancel(self, m: VendingMachine) -> dict[int, int]:
        ...   # your code

class ServicedMachine(VendingMachine):
    def open_for_service(self) -> dict[int, int]:
        ...   # your code: refund what was inserted, then switch to Maintenance

    def close_service(self) -> None:
        ...   # your code
```
--- examples
```python
def test_opening_refunds_the_customer():
    """Opening for service refunds the coins a customer had inserted"""
    vm = ServicedMachine([Slot("A1", "Water", 20, 3)], CoinBox())
    vm.insert(10)
    assert vm.open_for_service() == {10: 1}
```
--- tests
```python
def _out_of_service(fn):
    try:
        fn()
    except ValueError as e:
        return "out of service" in str(e)
    return False

def test_customers_are_refused_in_maintenance():
    """Insert, select and cancel all say out of service"""
    vm = ServicedMachine([Slot("A1", "Water", 20, 3)], CoinBox())
    vm.open_for_service()
    assert _out_of_service(lambda: vm.insert(10))
    assert _out_of_service(lambda: vm.select("A1"))
    assert _out_of_service(vm.cancel)

def test_closing_returns_to_normal():
    """After closing, the machine sells again"""
    vm = ServicedMachine([Slot("A1", "Water", 20, 3)], CoinBox())
    vm.open_for_service()
    vm.close_service()
    vm.insert(20)
    assert vm.select("A1") == ("Water", {})

def test_opening_with_no_money_refunds_nothing():
    """Opening with nothing inserted refunds nothing"""
    vm = ServicedMachine([Slot("A1", "Water", 20, 3)], CoinBox())
    assert vm.open_for_service() == {}
```
--- checks
implements Maintenance State
unchanged Idle
unchanged HasMoney
unchanged VendingMachine
--- hint
All three methods raise the same `ValueError`. The operator methods live on a small subclass of `VendingMachine` (or on the machine itself) and set `self.state`.
--- answer
```python
class Maintenance(State):
    def insert(self, m: VendingMachine, denom: int) -> None:
        raise ValueError("out of service")

    def select(self, m: VendingMachine, code: str) -> tuple[str, dict[int, int]]:
        raise ValueError("out of service")

    def cancel(self, m: VendingMachine) -> dict[int, int]:
        raise ValueError("out of service")

class ServicedMachine(VendingMachine):
    def open_for_service(self) -> dict[int, int]:
        refund, self.inserted = self.inserted, {}   # whoever was mid-purchase gets their money back
        self.state = Maintenance()
        return refund

    def close_service(self) -> None:
        self.state = Idle()

vm = ServicedMachine([Slot("A1", "Water", 20, 3)], CoinBox())
vm.insert(10)
assert vm.open_for_service() == {10: 1}
try:
    vm.insert(10)
    raise AssertionError("must be out of service")
except ValueError as e:
    assert "out of service" in str(e)
vm.restock("A1", 5)
vm.close_service()
vm.insert(20)
assert vm.select("A1") == ("Water", {})
```

`Idle` and `HasMoney` were not edited. The new mode is one class, and all of its rules are in one place.
:::

:::exercise A new domain: a document workflow
An article moves Draft, then In review, then Published. `submit()` moves Draft to In review; `approve()` moves In review to Published; `reject()` sends In review back to Draft; `edit(text)` is allowed only in Draft. Any other action raises. Write it with the State pattern and draw the state diagram first.

Fill in the classes in the editor; the tests read `doc.state.name` and `doc.text`.
--- starter python
```python
class DocState(ABC):
    name = "?"
    # your code: submit, approve, reject and edit(text); by default each one raises ValueError

class Draft(DocState):
    name = "draft"
    # your code: the moves a draft allows

class InReview(DocState):
    name = "in review"
    # your code

class Published(DocState):
    name = "published"

class Doc:
    def __init__(self) -> None:
        self.text, self.state = "", Draft()

    def submit(self) -> None: ...
    def approve(self) -> None: ...
    def reject(self) -> None: ...
    def edit(self, text: str) -> None: ...
```
--- examples
```python
def test_draft_to_published():
    """Edit, submit and approve publish the document"""
    doc = Doc()
    doc.edit("v1")
    doc.submit()
    doc.approve()
    assert doc.state.name == "published" and doc.text == "v1"
```
--- tests
```python
def _refused(fn):
    try:
        fn()
    except ValueError:
        return True
    return False

def test_no_edits_in_review():
    """Editing in review is refused and keeps the text"""
    doc = Doc()
    doc.edit("v1")
    doc.submit()
    assert _refused(lambda: doc.edit("sneaky")) and doc.text == "v1"

def test_reject_sends_back_to_draft():
    """Reject returns the document to draft, where it can be edited again"""
    doc = Doc()
    doc.submit()
    doc.reject()
    doc.edit("v2")
    assert doc.state.name == "draft" and doc.text == "v2"

def test_drafts_cannot_be_approved_or_rejected():
    """A draft cannot be approved or rejected"""
    doc = Doc()
    assert _refused(doc.approve) and _refused(doc.reject)
    assert doc.state.name == "draft"

def test_published_refuses_everything():
    """A published document refuses every action"""
    doc = Doc()
    doc.submit()
    doc.approve()
    assert all(_refused(f) for f in (doc.submit, doc.approve, doc.reject, lambda: doc.edit("x")))
```
--- checks
no-if Doc
no-type-check Doc
--- hint
Three state classes with the same four methods. Most methods raise; each class allows one or two moves.
--- answer
```python
class DocState(ABC):
    def submit(self, d: "Doc") -> None:
        raise ValueError(f"cannot submit while {self.name}")
    def approve(self, d: "Doc") -> None:
        raise ValueError(f"cannot approve while {self.name}")
    def reject(self, d: "Doc") -> None:
        raise ValueError(f"cannot reject while {self.name}")
    def edit(self, d: "Doc", text: str) -> None:
        raise ValueError(f"cannot edit while {self.name}")
    name = "?"

class Draft(DocState):
    name = "draft"
    def submit(self, d: "Doc") -> None:
        d.state = InReview()
    def edit(self, d: "Doc", text: str) -> None:
        d.text = text

class InReview(DocState):
    name = "in review"
    def approve(self, d: "Doc") -> None:
        d.state = Published()
    def reject(self, d: "Doc") -> None:
        d.state = Draft()

class Published(DocState):
    name = "published"

class Doc:
    def __init__(self) -> None:
        self.text, self.state = "", Draft()
    def submit(self) -> None: self.state.submit(self)
    def approve(self) -> None: self.state.approve(self)
    def reject(self) -> None: self.state.reject(self)
    def edit(self, text: str) -> None: self.state.edit(self, text)

doc = Doc()
doc.edit("v1")
doc.submit()
try:
    doc.edit("sneaky")
    raise AssertionError("no edits in review")
except ValueError:
    pass
doc.reject(); doc.edit("v2"); doc.submit(); doc.approve()
assert doc.state.name == "published" and doc.text == "v2"
```

Putting the "raise" defaults in the base class keeps each state short: it only overrides the moves it allows.
:::

## Interview notes

**Requirements:** slots with product, price, count; insert, select, cancel; sold out or underpaid keeps the money; change from the coin box, refuse and refund if impossible; restock. Out of scope: cards, several customers.

**Classes:** `Slot`, `CoinBox` (stock per denomination, greedy `take_change`), `VendingMachine` (slots, box, inserted money, current state), `State` with `Idle` and `HasMoney`.

**Patterns:** **State**: each state decides what `insert`, `select` and `cancel` mean now and what comes next, so there are no growing `if state == ...` chains; a new state (Maintenance) is one class. Sold out is a slot check, not a machine state. **Greedy change-making** works for canonical systems such as Indian coins and notes; say that greedy is not optimal for every coin system and can fail with limited coins.

**Strategy versus State:** a strategy is chosen by the caller and stays put; a state picks the next state itself.

**Extensions to rehearse:**

- **Card payments:** a `PaymentMethod` interface with `Cash` and `Card`. The state machine stays the same; only "paid" changes.
- **Maintenance state:** the operator opens the machine; every customer action raises "out of service". One new State class.
- **Change when greedy fails:** with limited coins, greedy can miss a valid mix. Explain the fix (a small coin-change search over the coins on hand) and its cost.
