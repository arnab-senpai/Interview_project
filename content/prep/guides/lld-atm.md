---
id: lld-atm
title: "LLD problem: ATM (and how library management maps onto it)"
track: lld
kind: problem
format: lesson
minutes: 75
summary: "An ATM, grown from a version that pays out without a PIN and charges for jammed cash: State so each mode allows only its actions, a note dispenser that plans before moving notes (Chain of Responsibility), and hold, dispense, then commit or release so money is never lost. Ends with how library management reuses the same moves."
sources:
  - { title: "Gamma, Helm, Johnson, Vlissides, Design Patterns (1994), State and Chain of Responsibility" }
  - { title: "Reserve Bank of India, banknote denominations in circulation" }
  - { title: "Python docs, enum and dataclasses", url: "https://docs.python.org/3/library/dataclasses.html" }
lastVerified: 2026-12-10
---

## The ask, and try it first

> "Design the software for an ATM. Insert a card, enter a PIN, check the balance or withdraw cash, take the card back. The machine holds a limited number of notes of each kind and talks to the bank over a network."

This problem pulls together three patterns you already know: State (week 2's vending machine, week 4's barrier), Chain of Responsibility (week 4's refund approvals), and a bank behind an interface. The new and most important part is an **order of steps** that makes sure money is never lost. Give it 60 minutes with the template first.

## Step 1: requirements, as a conversation

- **You:** What can the customer do, and in what order?
- **Interviewer:** Insert card, PIN, then balance or withdraw, then the card comes back. Cancel any time.
- **You:** Wrong PINs?
- **Interviewer:** Three wrong tries and the machine keeps the card.
- **You:** Which amounts are allowed?
- **Interviewer:** Multiples of 100, up to 20,000 per withdrawal.
- **You:** What if the machine has the money in total, but not in the right notes?
- **Interviewer:** Then it can't pay that amount. Tell the customer before anything happens.
- **You:** What if the cash jams after the bank has taken the money?
- **Interviewer:** That's the question. The customer must never pay for cash they didn't get, and never get cash without paying.
- **You:** Deposits, transfers, receipts, the refill screen?
- **Interviewer:** Out of scope.

Agreed, written at the top of the file:

- Flow: card, PIN (3 tries, then the card is kept), balance or withdraw, eject. Cancel returns the card.
- Withdraw: a multiple of 100, at most 20,000, makeable from the notes in the machine, covered by the account.
- Money safety: no debit without cash, no cash without debit.
- The bank is remote and can fail. Out of scope: deposits, transfers, receipts, refills.

## Steps 2 to 4: nouns to classes

| Noun | Becomes | Why |
| --- | --- | --- |
| ATM | class `ATM` (state, card, dispenser, bank, journal) | the context the buttons talk to |
| "what's allowed now" | `State` with `Idle`, `CardInserted`, `Authenticated` | behaviour changes by mode (State) |
| cash dispenser | class `CashDispenser`, a chain of `NoteSlot`s | each note type handles its part (Chain) |
| bank | interface `Bank` (`verify_pin`, `balance`, `hold`, `commit`, `release`) | remote; a fake in tests |
| journal | a list of (step, hold id, amount) | the machine's own record, for reconciling |
| card, PIN, button | strings and method calls | no behaviour of their own |

## Version 1: a mode string and a balance

```python
class AtmV1:
    def __init__(self, balance: int) -> None:
        self.mode, self.balance = "idle", balance

    def insert_card(self) -> None:
        self.mode = "card"

    def enter_pin(self, pin: str) -> None:
        if self.mode == "card" and pin == "1234":
            self.mode = "ready"

    def withdraw(self, amount: int, dispense) -> None:
        if self.mode == "idle":                      # forgot the "card but no PIN yet" case
            raise RuntimeError("insert a card")
        self.balance -= amount                       # take the money first...
        dispense(amount)                             # ...then push out the cash

def jammed(amount: int) -> None:
    raise IOError("notes jammed")

v1 = AtmV1(10_000)
v1.insert_card()
v1.withdraw(500, dispense=lambda amount: None)       # no PIN was entered, and it paid out
assert v1.balance == 9_500

v1.enter_pin("1234")
try:
    v1.withdraw(500, dispense=jammed)
except IOError:
    pass
assert v1.balance == 9_000                           # charged 500 for cash that never came out
```

Two bugs, each one line long, and each a disaster for a bank. The first comes from checking the mode in every method and missing one case. The second comes from doing two steps in the wrong order.

## Change request 1: "only the right actions in each mode"

You have fixed this twice already: week 2's vending machine and week 4's barrier. **State**: one class per mode, and each class implements only what that mode allows. Everything else falls back to a base class that refuses. `Idle` accepts a card. `CardInserted` accepts a PIN. Only `Authenticated` has a working `withdraw`. Forgetting a case now means the action is **refused**, not silently allowed: the safe default.

## Change request 2: "make 2,700 from the notes we have"

The machine holds 2000s, 500s, 200s and 100s, a few of each. To pay 2,700, take as many of the biggest note as fit and you have, then pass what is left to the next note down. Each note slot handles its part and hands on the rest: week 4's **Chain of Responsibility**. A new 50-rupee slot is one more link.

The obvious way pushes notes out as it goes, and fails badly when it runs out halfway:

```python
def dispense_as_you_go(slots: dict[int, int], amount: int) -> int:
    paid = 0
    for note in sorted(slots, reverse=True):
        while amount - paid >= note and slots[note] > 0:
            slots[note] -= 1                         # the note is already out of the machine
            paid += note
    if paid != amount:
        raise RuntimeError(f"could only make {paid} of {amount}")
    return paid

few = {500: 1, 100: 2}
try:
    dispense_as_you_go(few, 800)
except RuntimeError:
    pass
assert few == {500: 0, 100: 0}                       # 700 left the machine for a failed withdrawal
```

The fix is to **plan first, then move notes**. The chain works out how many of each note it would use, without touching any. Only a plan that covers the whole amount is carried out.

Taking the biggest note first gives the fewest notes while every kind is there, because Indian notes were chosen that way. In a machine that is running low, it can fail. With one 500, three 200s and no 100s, a customer wants 600: greedy takes the 500, is stuck with 100 left, and says no, although 200 + 200 + 200 would work. If the interviewer cares, try one big note fewer and plan the rest again (the interactive lesson builds that). Otherwise name the limit: the machine refuses an amount it could have paid, but it never pays a wrong one.

## Change request 3: "never charge for cash that didn't come out"

:::think
The bank is on the other end of a network, and the cash slot can jam. If you debit first, a jam means the customer paid for nothing. If you dispense first, a network failure means the bank never hears about it. What order of steps, and what extra step at the bank, keeps money and cash in step?
:::

Split the debit into two steps, the way a hotel handles your card at check-in:

1. **Hold:** the bank sets the amount aside. The customer can't spend it elsewhere, but it hasn't left the account.
2. **Dispense** the cash.
3. **Commit** the hold if the cash came out, or **release** it if it didn't.

A real-world picture: a hotel pre-authorises your card for the room at check-in. The money is held, not taken. At check-out they charge the real amount, or release the hold if you never stayed.

The ATM also writes each step to its **journal**. If the network drops after the cash came out but before the commit, the bank's nightly reconciliation reads the journal and commits the hold. Real ATM networks work this way.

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


## Mistakes reviewers see

- **`if state == ...` at the top of every method.** One missed case lets a withdrawal through without a PIN. Use State, where the default is "refuse".
- **Debit, then dispense.** A jam charges the customer for nothing. Hold, dispense, then commit or release.
- **Moving notes while still working out the amount.** Plan first; move notes only for a complete plan.
- **Checking funds after the notes are planned but forgetting the machine's own limits** (multiples of 100, per-withdrawal cap). Validate the cheap things first.
- **The ATM storing account balances.** The bank owns money; the ATM asks. Daily limits across machines live at the bank too.
- **No journal.** Without the machine's own record, nobody can tell after a network drop whether cash came out.

:::qa
? Why does the dispenser plan before the bank is asked to hold?
Both orders work if every failure is handled, but the cheap local check first saves a network call and a hold that will only be released. Ask "can the machine even make this?" before bothering the bank.
? Is State overkill for three modes?
With three modes and five buttons, an `if` in each method is fifteen places to get right, and the cost of one mistake is cash without a PIN. That is exactly when State earns its place. For an order lifecycle with no behaviour per mode, an enum would do.
? Why is greedy correct for notes but not for all coins?
Notes of 2000, 500, 200 and 100 were chosen so that greedy works, as long as the machine still has every kind (without 100s, greedy can't pay 600 from one 500 and three 200s). With 1, 3 and 4, it isn't: greedy pays 6 as 4 + 1 + 1 (three coins) instead of 3 + 3 (two). Real currencies are designed so greedy works.
? What happens to a hold if the ATM loses power?
The hold stays at the bank, and the ATM's journal (on disk) shows how far it got. Reconciliation commits the hold if the journal shows the cash came out, and releases it otherwise, after a timeout.
? How does library management fit?
It is the same set of moves: a book copy has states (available, on loan, reserved), rules vary by member type (Strategy), and a returned book notifies the next person waiting (Observer). The Interview notes map it out, and the second exercise builds the copy's states.
:::

:::exercise Out of service
When the cash runs low or a fault is reported, the ATM goes out of service: every action is refused with "out of service", and `cancel` still returns any card. Write the `OutOfService` state, and show the machine using it.

```python
class OutOfService(State):
    ...   # your code
```
--- hint
Override every action to raise the same error. Keep the base class's `cancel`, which ejects the card.
--- answer
```python
class OutOfService(State):
    def _refuse(self, *args) -> None:
        raise ATMError("out of service")
    insert_card = enter_pin = withdraw = _refuse
    def balance(self) -> int:
        raise ATMError("out of service")

broken, _ = fresh_atm()
broken.insert_card("card-1")
broken.state = OutOfService(broken)                  # a fault is reported mid-session
try:
    broken.enter_pin("1234")
    raise AssertionError("should refuse")
except ATMError as e:
    assert str(e) == "out of service"
broken.cancel()                                      # the customer still gets the card back
assert broken.card is None
```

`ATM` didn't change: a new mode is a new class.
:::

:::exercise A new domain: a library book copy
A copy of a book is Available, OnLoan or Reserved. Checking out is allowed only when Available, or when Reserved for the member asking. Returning an OnLoan copy makes it Reserved if someone is waiting, else Available. Write it with State.

```python
class Copy:
    def __init__(self) -> None:
        self.state = ...   # your code
        self.waiting: list[str] = []
    def checkout(self, member: str) -> None: ...
    def give_back(self) -> None: ...
```
--- hint
Three state classes with `checkout(copy, member)` and `give_back(copy)`, each returning the next state. `Reserved` remembers who it is reserved for.
--- answer
```python
class CopyState:
    def checkout(self, c: "Copy", member: str) -> "CopyState":
        raise ATMError("not available")
    def give_back(self, c: "Copy") -> "CopyState":
        raise ATMError("not on loan")

class Available(CopyState):
    def checkout(self, c: "Copy", member: str) -> CopyState:
        return OnLoan(member)

class OnLoan(CopyState):
    def __init__(self, member: str) -> None:
        self.member = member
    def give_back(self, c: "Copy") -> CopyState:
        return Reserved(c.waiting.pop(0)) if c.waiting else Available()

class Reserved(CopyState):
    def __init__(self, member: str) -> None:
        self.member = member
    def checkout(self, c: "Copy", member: str) -> CopyState:
        if member != self.member:
            raise ATMError(f"reserved for {self.member}")
        return OnLoan(member)

class Copy:
    def __init__(self) -> None:
        self.state: CopyState = Available()
        self.waiting: list[str] = []
    def checkout(self, member: str) -> None:
        self.state = self.state.checkout(self, member)
    def give_back(self) -> None:
        self.state = self.state.give_back(self)

book = Copy()
book.checkout("asha")
book.waiting.append("ravi")
book.give_back()                                     # ravi is waiting, so it is held for him
try:
    book.checkout("meera")
    raise AssertionError("reserved for ravi")
except ATMError:
    pass
book.checkout("ravi")
assert isinstance(book.state, OnLoan) and book.state.member == "ravi"
```

(The error class is borrowed from the ATM code to keep the example short; a real library would have its own.)
:::

## Interview notes

**Requirements:** card, PIN (3 tries, then retained), balance or withdraw, eject, cancel any time; withdraw in multiples of 100 up to 20,000, makeable from the notes, covered by funds; no debit without cash and no cash without debit; remote bank that can fail.

**Classes:** `ATM` context; `State` (`Idle`, `CardInserted`, `Authenticated`); `CashDispenser` as a chain of `NoteSlot`s that plans before moving notes; `Bank` interface with hold, commit, release; a journal.

**Say out loud:** State so the default is "refuse"; greedy notes are safe while no kind has run out, otherwise try one big note fewer; plan, hold, dispense, commit or release; reconciliation from the journal after a network drop; limits that span machines live at the bank.

### Extensions to rehearse

- **Network drops after dispensing:** the ATM journal shows "hold" and a dispense but no "committed". A reconciliation job on the bank side commits holds whose ATM journal shows a successful dispense, and releases the rest after a timeout. Say this exists; it is how real switches settle.
- **Out of service:** a fourth state where every action raises, entered when cash runs low or the dispenser reports a fault.
- **Deposits and transfers:** new actions on `Authenticated`, each with the same hold-then-commit shape.
- **Daily limits across ATMs:** enforced by the bank, not the machine, because the limit spans machines.

### Library management: the same moves

If the round asks for a library instead, reuse this answer's structure:

- **Entities:** `Book` (title, ISBN), `BookCopy` (barcode, state), `Member` (limits by plan), `Loan` (copy, member, due date), `Reservation` (a queue per title).
- **State:** a copy is Available, OnLoan, Reserved (held for the next member in the queue for a few days) or Lost. Checkout and return are only valid in certain states, exactly like the ATM.
- **Rules as Strategy:** loan length and fines by member type (`FinePolicy`), so "students pay half" is a new class.
- **Observer:** when a reserved title is returned, notify the first member in the queue.
- **Concurrency:** two members checking out the last copy at the same counter or online: one lock per title (or a conditional update on the copy row), like week 7's seat holds.
