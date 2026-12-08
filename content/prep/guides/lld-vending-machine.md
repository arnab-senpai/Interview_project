---
id: lld-vending-machine
title: "LLD problem: vending machine"
track: lld
kind: problem
minutes: 75
summary: "The textbook State pattern: the machine behaves differently when idle, holding money, or out of stock."
sources:
  - { title: "Gamma, Helm, Johnson, Vlissides, Design Patterns (1994), the State pattern" }
  - { title: "Python docs, enum", url: "https://docs.python.org/3/library/enum.html" }
lastVerified: 2026-12-08
---

## The problem

Design a vending machine that sells items from slots, takes coins and notes, returns change, and can be restocked. Try it for 60 minutes with the template first.

## Step 1: requirements

- Slots hold one product each, with a price and a count.
- A customer inserts money, picks a slot, gets the item and change. They can cancel and get their money back.
- If the item is sold out, or the price is not covered, the machine says so and keeps the money inserted.
- Change uses the coins the machine holds; if exact change is impossible, refuse the sale and refund.
- An operator can restock slots and collect cash.
- Out of scope: card payments (an extension), multiple customers at once.

## Steps 2 to 4

- Entities: `Product`, `Slot`, `CoinBox` (counts per denomination), `VendingMachine`, and a state object.
- States: **Idle** (no money), **HasMoney** (money inserted, waiting for a choice). Sold out is a check on the slot, not a whole-machine state.
- Flow: insert money (Idle to HasMoney), select slot (checks stock, price, change), dispense, return change, back to Idle.

## Step 5: patterns

- **State:** each state class decides what `insert`, `select` and `cancel` mean right now, so the machine has no growing `if state == ...` chains. A new state (Maintenance) is one new class.
- **Greedy change-making**: works for Indian coin and note denominations (1, 2, 5, 10, 20, 50, 100, 200, 500), which are a "canonical" system. Say this out loud: greedy is not optimal for every coin system, and with limited coins it can fail where another mix would succeed.

## Step 6: reference code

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

## Step 7: extensions to rehearse

- **Card payments:** a `PaymentMethod` interface with `Cash` and `Card`. The state machine stays the same; only "paid" changes.
- **Maintenance state:** the operator opens the machine; every customer action raises "out of service". One new State class.
- **Change when greedy fails:** with limited coins, greedy can miss a valid mix. Explain the fix (a small coin-change search over the coins on hand) and its cost.
