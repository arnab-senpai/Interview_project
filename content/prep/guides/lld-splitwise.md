---
id: lld-splitwise
title: "LLD problem: Splitwise (expense sharing)"
track: lld
kind: problem
minutes: 90
summary: "Users, groups and expenses split equally, by exact amounts or by percentages (a Strategy each), money in whole paise so nothing is lost to rounding, one net balance per user, and a 'simplify debts' that settles a group in at most n - 1 payments."
sources:
  - { title: "Gamma, Helm, Johnson, Vlissides, Design Patterns (1994), Strategy and Observer" }
  - { title: "Python docs, heapq", url: "https://docs.python.org/3/library/heapq.html" }
  - { title: "Python docs, decimal (why money is not a float)", url: "https://docs.python.org/3/library/decimal.html" }
lastVerified: 2026-12-08
---

## The problem

Design an app where friends record shared expenses and see who owes whom. One person pays a bill; it is split between some members of a group equally, by exact amounts, or by percentages. Show each person's balance, and suggest the fewest practical payments to settle the group. Try it for 75 minutes with the template, then compare.

## Step 1: requirements

- Users and groups. An expense belongs to a group, has one payer, an amount and a list of participants (the payer may or may not be one).
- Split types: equal, exact amounts (must add up to the total), percentages (must add up to 100).
- Balances: for each user, how much they are owed (positive) or owe (negative) in the group. Also "A owes B how much" between two people.
- Settle up: record a payment from A to B, which changes balances like an expense.
- Simplify: a list of payments that brings every balance to zero.
- Money is exact. One rupee split three ways must still add up to one rupee.
- Out of scope, mentioned: multiple currencies, recurring expenses, receipts, notifications.

## Steps 2 to 4: entities and relationships

- `User` (id, name). `Group` (id, members, expenses, and the balance ledger).
- `Expense` (id, payer, amount in paise, the shares per user, description).
- `SplitStrategy` with `EqualSplit`, `ExactSplit` and `PercentSplit`: each turns (amount, participants, inputs) into shares that add up exactly to the amount, or raises.
- `Ledger`: net balance per user. One number per person is enough; pairwise debts are derived from it when simplifying.

```
Group 1--* User
Group 1--* Expense --> User (payer), shares: User -> paise
Expense <-- SplitStrategy <|-- EqualSplit, ExactSplit, PercentSplit
Group 1--1 Ledger
```

## Step 5: patterns and why

- **Strategy** for splits: new split types (by shares, by adjustment) come up in every follow-up. The group never changes for them.
- **Money as integer paise:** 0.1 + 0.2 is not 0.3 in floating point, and Rs 100 split three ways is 3333 + 3333 + 3334 paise. The extra paise goes to someone, on a stated rule (here, the first participants in order).
- **Net balances, not a debt graph:** storing "A owes B" for every pair grows as n squared and makes simplifying hard. Storing one net number per person keeps every expense O(participants), and every balance always sums to zero, which is an invariant you can test.
- **Observer** is the extension for notifications ("Asha added an expense"). It does not belong in the core.

## Step 6: reference code

```python
from __future__ import annotations

import heapq
import itertools
from dataclasses import dataclass, field
from typing import Protocol

Paise = int

def rupees(amount: str) -> Paise:
    """'12.50' -> 1250. Parsing text avoids float rounding."""
    whole, _, frac = amount.partition(".")
    return int(whole) * 100 + int((frac + "00")[:2])

class SplitStrategy(Protocol):
    def shares(self, amount: Paise, participants: list[str]) -> dict[str, Paise]: ...

class EqualSplit:
    def shares(self, amount: Paise, participants: list[str]) -> dict[str, Paise]:
        base, extra = divmod(amount, len(participants))
        return {u: base + (1 if i < extra else 0) for i, u in enumerate(participants)}

@dataclass
class ExactSplit:
    amounts: dict[str, Paise]

    def shares(self, amount: Paise, participants: list[str]) -> dict[str, Paise]:
        if set(self.amounts) != set(participants):
            raise ValueError("exact amounts must name every participant")
        if sum(self.amounts.values()) != amount:
            raise ValueError("exact amounts must add up to the total")
        return dict(self.amounts)

@dataclass
class PercentSplit:
    percents: dict[str, int]          # whole percents keep the check exact

    def shares(self, amount: Paise, participants: list[str]) -> dict[str, Paise]:
        if set(self.percents) != set(participants) or sum(self.percents.values()) != 100:
            raise ValueError("percentages must cover every participant and add up to 100")
        out = {u: amount * self.percents[u] // 100 for u in participants}
        leftover = amount - sum(out.values())
        for u in participants[:leftover]:   # rounding leftovers, at most one paise each
            out[u] += 1
        return out

@dataclass
class Expense:
    id: int
    payer: str
    amount: Paise
    shares: dict[str, Paise]
    description: str = ""

@dataclass
class Group:
    name: str
    members: set[str]
    expenses: list[Expense] = field(default_factory=list)
    balance: dict[str, Paise] = field(default_factory=dict)
    _ids: itertools.count = field(default_factory=lambda: itertools.count(1))

    def __post_init__(self) -> None:
        for m in self.members:
            self.balance.setdefault(m, 0)

    def _need_members(self, *users: str) -> None:
        unknown = set(users) - self.members
        if unknown:
            raise ValueError(f"not in group: {sorted(unknown)}")

    def add_expense(self, payer: str, amount: Paise, participants: list[str],
                    split: SplitStrategy, description: str = "") -> Expense:
        if amount <= 0 or not participants:
            raise ValueError("an expense needs a positive amount and at least one participant")
        self._need_members(payer, *participants)
        shares = split.shares(amount, participants)
        assert sum(shares.values()) == amount            # every strategy must keep this
        self.balance[payer] += amount                    # the payer is owed what they paid...
        for user, share in shares.items():
            self.balance[user] -= share                  # ...minus everyone's share, their own included
        exp = Expense(next(self._ids), payer, amount, shares, description)
        self.expenses.append(exp)
        return exp

    def settle(self, payer: str, payee: str, amount: Paise) -> None:
        """payer hands payee money: the payer's debt shrinks, the payee is owed less."""
        self._need_members(payer, payee)
        self.balance[payer] += amount
        self.balance[payee] -= amount

    def simplify(self) -> list[tuple[str, str, Paise]]:
        """Biggest debtor pays biggest creditor, repeat. Each round zeroes at least one person,
        so at most n - 1 payments. (The true minimum is NP-hard; this is the standard answer.)"""
        creditors = [(-b, u) for u, b in self.balance.items() if b > 0]
        debtors = [(b, u) for u, b in self.balance.items() if b < 0]
        heapq.heapify(creditors)
        heapq.heapify(debtors)
        payments = []
        while creditors and debtors:
            c_amt, c = heapq.heappop(creditors)
            d_amt, d = heapq.heappop(debtors)
            pay = min(-c_amt, -d_amt)
            payments.append((d, c, pay))
            if -c_amt > pay:
                heapq.heappush(creditors, (c_amt + pay, c))
            if -d_amt > pay:
                heapq.heappush(debtors, (d_amt + pay, d))
        return payments
```

## Step 6b: tests that prove the rules

```python
assert rupees("12.5") == 1250 and rupees("100") == 10000 and rupees("0.07") == 7

g = Group("goa", {"asha", "ben", "chen", "dev"})
# Rs 100 dinner split three ways: nothing is lost to rounding.
e = g.add_expense("asha", rupees("100"), ["asha", "ben", "chen"], EqualSplit(), "dinner")
assert e.shares == {"asha": 3334, "ben": 3333, "chen": 3333} and sum(e.shares.values()) == 10000
assert g.balance == {"asha": 6666, "ben": -3333, "chen": -3333, "dev": 0}

# Exact and percent splits, and their checks.
g.add_expense("ben", rupees("90"), ["chen", "dev"], ExactSplit({"chen": 4000, "dev": 5000}), "cab")
g.add_expense("dev", rupees("200"), ["asha", "dev"], PercentSplit({"asha": 25, "dev": 75}), "hotel")
assert sum(g.balance.values()) == 0                      # the invariant after every change
for bad in (lambda: g.add_expense("asha", 1000, ["ben"], ExactSplit({"ben": 999})),
            lambda: g.add_expense("asha", 1000, ["ben", "chen"], PercentSplit({"ben": 50, "chen": 40})),
            lambda: g.add_expense("zed", 1000, ["ben"], EqualSplit())):
    try:
        bad()
        raise AssertionError("should have raised")
    except ValueError:
        pass

# Simplify: apply the suggested payments and everyone ends at zero, in at most n - 1 payments.
before = dict(g.balance)
plan = g.simplify()
assert len(plan) <= len(g.members) - 1
for payer, payee, amount in plan:
    assert before[payer] < 0 < before[payee] and amount > 0
    g.settle(payer, payee, amount)
assert all(b == 0 for b in g.balance.values())

# Percent rounding: 99 paise split 33/33/34 still adds up to 99.
h = Group("h", {"a", "b", "c"})
x = h.add_expense("a", 99, ["a", "b", "c"], PercentSplit({"a": 33, "b": 33, "c": 34}))
assert sum(x.shares.values()) == 99
```

## Step 7: extensions to rehearse

- **Who owes whom, pairwise:** keep a second ledger keyed by (debtor, creditor) updated per expense, if the product shows "you owe Ben Rs 40" without simplifying. Say the cost: n squared pairs at worst.
- **More split types:** by shares (2 : 1 : 1) and by adjustment (equal plus Rs 50 extra for one person). New strategies; `Group` does not change.
- **Editing or deleting an expense:** reverse its effect on balances (subtract what it added), then apply the new version. Keep expenses immutable and store edits as new versions for an audit trail.
- **Currencies:** store the currency on the expense and keep a balance per currency; converting at display time only.
- **Concurrency and storage:** two people adding expenses at once. In a database, write the expense and the balance changes in one transaction, or derive balances from expenses with a query (always correct, slower) and cache them.
- **Notifications:** an Observer on `Group` (`on_expense_added`), so email or push can be added without touching the core.

## Self-review against the template

- Money is integer paise with a stated rounding rule, and a test proves nothing is lost.
- Split types are Strategies, each validating its own input.
- Balances always sum to zero, and the tests check it after every change.
- Simplify is explained, bounded (n - 1 payments) and proven by settling to zero.
- Bad input (unknown user, wrong totals) is rejected with a clear error.
