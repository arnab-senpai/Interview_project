---
id: lld-atm
title: "LLD problem: ATM (and how library management maps onto it)"
track: lld
kind: problem
minutes: 75
summary: "The classic State pattern problem: an ATM that only allows the right actions in each state, a cash dispenser that breaks an amount into notes (Chain of Responsibility), a bank behind an interface, and the order of debit and dispense so money is never lost. Ends with how library management reuses the same moves."
sources:
  - { title: "Gamma, Helm, Johnson, Vlissides, Design Patterns (1994), State and Chain of Responsibility" }
  - { title: "Reserve Bank of India, banknote denominations in circulation" }
  - { title: "Python docs, enum and dataclasses", url: "https://docs.python.org/3/library/dataclasses.html" }
lastVerified: 2026-12-08
---

## The problem

Design the software for an ATM: insert a card, enter a PIN, check balance or withdraw cash, take the card back. The machine holds a limited number of notes of each denomination and talks to the bank over the network. Try it for 60 minutes with the template, then compare.

## Step 1: requirements

- Flow: insert card, enter PIN (3 wrong tries keep the card), choose balance or withdraw, eject card. Cancel is allowed at any point and returns the card.
- Withdraw: amount must be a multiple of the smallest note and within the daily limit; the ATM must be able to make it from the notes it holds; the account must have the funds.
- Money safety: the customer is never debited for cash they did not get, and never gets cash without a debit.
- The bank is remote and can fail or time out.
- Out of scope, mentioned: deposits, transfers, receipts, the admin refill screen.

## Steps 2 to 4: entities and relationships

- `ATM`: holds the current state, the inserted card, the session, a `CashDispenser` and a `Bank`.
- `State` (interface) with `insert_card`, `enter_pin`, `withdraw`, `balance`, `cancel`. Concrete states: `Idle`, `CardInserted`, `Authenticated`. Each answers only the actions that make sense; the rest raise.
- `CashDispenser`: a chain of `NoteSlot`s (2000, 500, 200, 100), each taking as many of its notes as it can and passing the rest on.
- `Bank` (interface): `verify_pin`, `balance`, `hold`, `commit`, `release`. A fake in tests.

```
ATM --> State (Idle | CardInserted | Authenticated)
ATM --> CashDispenser --> NoteSlot -> NoteSlot -> ... (Chain of Responsibility)
ATM --> Bank (interface)
```

## Step 5: patterns and why

- **State:** without it, every method starts with `if state == ...` and a forgotten branch lets someone withdraw without a PIN. With it, each state class lists exactly what is allowed, and adding a state (out of service) is one new class.
- **Chain of Responsibility** for notes: each slot handles its denomination and hands on the remainder. Adding a 50-rupee slot is one more link. Greedy is correct here because Indian (and most) note systems are canonical; say that a non-canonical set (like week 5's coins 1, 3, 4) would need DP.
- **Plan before dispensing:** the dispenser first works out a plan without touching the notes; only a plan that covers the whole amount is executed. No half-dispensed withdrawals.
- **Hold, dispense, commit:** place a hold on the account, dispense, then commit the hold. If dispensing fails, release the hold. If the network drops after dispensing, the hold is committed by a reconciliation job from the ATM's journal. The order matters more than any class here.

## Step 6: reference code

```python
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol

class ATMError(Exception):
    pass

class Bank(Protocol):
    def verify_pin(self, card: str, pin: str) -> bool: ...
    def balance(self, card: str) -> int: ...
    def hold(self, card: str, amount: int) -> str: ...
    def commit(self, hold_id: str) -> None: ...
    def release(self, hold_id: str) -> None: ...

@dataclass
class NoteSlot:
    note: int
    count: int
    next: NoteSlot | None = None

    def plan(self, amount: int, out: dict[int, int]) -> int:
        """Take as many of this note as fit and we have; pass the rest on. Returns what is left."""
        use = min(amount // self.note, self.count)
        if use:
            out[self.note] = use
        rest = amount - use * self.note
        return self.next.plan(rest, out) if self.next and rest else rest

class CashDispenser:
    def __init__(self, notes: dict[int, int]) -> None:
        head = None
        for note in sorted(notes):                 # build the chain from smallest up, so head is largest
            head = NoteSlot(note, notes[note], head)
        self.head = head

    def _slots(self):
        s = self.head
        while s:
            yield s
            s = s.next

    def plan(self, amount: int) -> dict[int, int]:
        out: dict[int, int] = {}
        if self.head is None or self.head.plan(amount, out) != 0:
            raise ATMError("cannot make this amount with the notes in the machine")
        return out

    def dispense(self, plan: dict[int, int]) -> None:
        for s in self._slots():
            s.count -= plan.get(s.note, 0)

    def total(self) -> int:
        return sum(s.note * s.count for s in self._slots())

class State:
    def __init__(self, atm: ATM) -> None:
        self.atm = atm
    def insert_card(self, card: str) -> None: raise ATMError("not now")
    def enter_pin(self, pin: str) -> None: raise ATMError("insert a card first")
    def balance(self) -> int: raise ATMError("enter your PIN first")
    def withdraw(self, amount: int) -> dict[int, int]: raise ATMError("enter your PIN first")
    def cancel(self) -> None:
        self.atm.eject()

class Idle(State):
    def insert_card(self, card: str) -> None:
        self.atm.card, self.atm.tries = card, 0
        self.atm.state = CardInserted(self.atm)
    def cancel(self) -> None:
        pass                                       # nothing to return

class CardInserted(State):
    def enter_pin(self, pin: str) -> None:
        if self.atm.bank.verify_pin(self.atm.card, pin):
            self.atm.state = Authenticated(self.atm)
            return
        self.atm.tries += 1
        if self.atm.tries >= 3:
            self.atm.retained.append(self.atm.card)
            self.atm.card, self.atm.state = None, Idle(self.atm)
            raise ATMError("card retained")
        raise ATMError("wrong PIN")

class Authenticated(State):
    def balance(self) -> int:
        return self.atm.bank.balance(self.atm.card)

    def withdraw(self, amount: int) -> dict[int, int]:
        atm = self.atm
        if amount <= 0 or amount % atm.smallest_note or amount > atm.per_withdrawal_limit:
            raise ATMError("invalid amount")
        plan = atm.dispenser.plan(amount)          # can the machine make it? (no notes moved yet)
        hold_id = atm.bank.hold(atm.card, amount)  # raises if funds are short
        atm.journal.append(("hold", hold_id, amount))
        try:
            atm.dispense_hardware(plan)
        except Exception:
            atm.bank.release(hold_id)              # no cash out, so no debit
            atm.journal.append(("released", hold_id, amount))
            raise ATMError("could not dispense; you were not charged")
        atm.dispenser.dispense(plan)
        atm.bank.commit(hold_id)
        atm.journal.append(("committed", hold_id, amount))
        return plan

@dataclass
class ATM:
    bank: Bank
    dispenser: CashDispenser
    smallest_note: int = 100
    per_withdrawal_limit: int = 20_000
    card: str | None = None
    tries: int = 0
    retained: list[str] = field(default_factory=list)
    journal: list[tuple[str, str, int]] = field(default_factory=list)
    state: State | None = None

    def __post_init__(self) -> None:
        self.state = Idle(self)

    def dispense_hardware(self, plan: dict[int, int]) -> None:
        pass                                       # the real machine; tests replace it

    def eject(self) -> None:
        self.card, self.state = None, Idle(self)

    # The public buttons just forward to the current state.
    def insert_card(self, card: str) -> None: self.state.insert_card(card)
    def enter_pin(self, pin: str) -> None: self.state.enter_pin(pin)
    def check_balance(self) -> int: return self.state.balance()
    def withdraw(self, amount: int) -> dict[int, int]: return self.state.withdraw(amount)
    def cancel(self) -> None: self.state.cancel()
```

## Step 6b: tests that prove the rules

```python
import itertools

class FakeBank:
    def __init__(self) -> None:
        self.accounts = {"card-1": ("1234", 10_000)}
        self.holds: dict[str, tuple[str, int]] = {}
        self._ids = itertools.count(1)

    def verify_pin(self, card: str, pin: str) -> bool:
        return self.accounts[card][0] == pin

    def balance(self, card: str) -> int:
        held = sum(a for c, a in self.holds.values() if c == card)
        return self.accounts[card][1] - held

    def hold(self, card: str, amount: int) -> str:
        if self.balance(card) < amount:
            raise ATMError("insufficient funds")
        hid = f"h{next(self._ids)}"
        self.holds[hid] = (card, amount)
        return hid

    def commit(self, hold_id: str) -> None:
        card, amount = self.holds.pop(hold_id)
        pin, bal = self.accounts[card]
        self.accounts[card] = (pin, bal - amount)

    def release(self, hold_id: str) -> None:
        self.holds.pop(hold_id)

def fresh_atm() -> tuple[ATM, FakeBank]:
    bank = FakeBank()
    return ATM(bank, CashDispenser({2000: 2, 500: 4, 200: 5, 100: 10})), bank

# Actions out of order are refused by the state.
atm, bank = fresh_atm()
for wrong in (lambda: atm.withdraw(500), lambda: atm.enter_pin("1234")):
    try:
        wrong()
        raise AssertionError("should refuse")
    except ATMError:
        pass

# Happy path: notes chosen largest first, account debited once.
atm.insert_card("card-1")
atm.enter_pin("1234")
assert atm.withdraw(2700) == {2000: 1, 500: 1, 200: 1}
assert bank.accounts["card-1"][1] == 7_300 and atm.check_balance() == 7_300
assert atm.dispenser.total() == 2*2000 + 4*500 + 5*200 + 10*100 - 2700

# The machine cannot make the amount: nothing is held or debited.
try:
    atm.withdraw(9900)                            # more cash than the machine holds (5,300 left)
    raise AssertionError("should refuse")
except ATMError:
    pass
assert bank.holds == {} and bank.accounts["card-1"][1] == 7_300

# The hardware jams: the hold is released, the customer is not charged.
def jam(plan): raise IOError("jam")
atm.dispense_hardware = jam
try:
    atm.withdraw(500)
except ATMError as e:
    assert "not charged" in str(e)
assert bank.accounts["card-1"][1] == 7_300 and bank.holds == {}
assert [j[0] for j in atm.journal][-2:] == ["hold", "released"]

# Three wrong PINs keep the card.
atm, bank = fresh_atm()
atm.insert_card("card-1")
for _ in range(3):
    try:
        atm.enter_pin("0000")
    except ATMError:
        pass
assert atm.retained == ["card-1"] and isinstance(atm.state, Idle)
```

## Step 7: extensions to rehearse

- **Network drops after dispensing:** the ATM journal shows "hold" and a dispense but no "committed". A reconciliation job on the bank side commits holds whose ATM journal shows a successful dispense, and releases the rest after a timeout. Say this exists; it is how real switches settle.
- **Out of service:** a fourth state where every action raises, entered when cash runs low or the dispenser reports a fault.
- **Deposits and transfers:** new actions on `Authenticated`, each with the same hold-then-commit shape.
- **Daily limits across ATMs:** enforced by the bank, not the machine, because the limit spans machines.

## Library management: the same moves

If the round asks for a library instead, reuse this answer's structure:

- **Entities:** `Book` (title, ISBN), `BookCopy` (barcode, state), `Member` (limits by plan), `Loan` (copy, member, due date), `Reservation` (a queue per title).
- **State:** a copy is Available, OnLoan, Reserved (held for the next member in the queue for a few days) or Lost. Checkout and return are only valid in certain states, exactly like the ATM.
- **Rules as Strategy:** loan length and fines by member type (`FinePolicy`), so "students pay half" is a new class.
- **Observer:** when a reserved title is returned, notify the first member in the queue.
- **Concurrency:** two members checking out the last copy at the same counter or online: one lock per title (or a conditional update on the copy row), like week 7's seat holds.

## Self-review against the template

- Each state lists what it allows; actions out of order are refused and tested.
- The dispenser plans before moving any notes; amounts it cannot make are refused before touching the account.
- Hold, dispense, commit (or release) keeps money and cash in step; the jam test proves it.
- PIN tries are limited and the card is retained.
- The library variant reuses State, Strategy and Observer with a one-paragraph mapping.
