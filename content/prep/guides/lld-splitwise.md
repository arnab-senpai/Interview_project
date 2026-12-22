---
id: lld-splitwise
title: "LLD problem: Splitwise (expense sharing)"
track: lld
kind: problem
format: lesson
minutes: 90
summary: "Shared expenses for a group of friends, built from a first version that loses a paisa and keeps a tangle of pairwise debts: money in whole paise with a stated leftover rule, split types as Strategies, one net balance per person that always sums to zero, and a greedy settle-up in at most n - 1 payments."
sources:
  - { title: "Gamma, Helm, Johnson, Vlissides, Design Patterns (1994), Strategy and Observer" }
  - { title: "Python docs, heapq", url: "https://docs.python.org/3/library/heapq.html" }
  - { title: "Eric Freeman and Elisabeth Robson, Head First Design Patterns (2nd ed., O'Reilly, 2020), for the teaching approach" }
  - { title: "Python docs, decimal (why money is not a float)", url: "https://docs.python.org/3/library/decimal.html" }
lastVerified: 2026-12-10
---

## The ask, and try it first

> "Design an app where friends record shared expenses and see who owes whom. One person pays a bill, and it is split between some of the group: equally, by exact amounts, or by percentages. Show each person's balance, and suggest a short list of payments that settles the group."

You have met this app's split rule already: week 3's Interview notes used Splitwise to show Strategy. Today you design the whole thing. Its hard parts are not classes. They are **money that never loses a paisa**, and **a way to store debts that stays small and simple**. Give it 75 minutes with the template first.

## Step 1: requirements, as a conversation

- **You:** Do expenses belong to a group, like a trip?
- **Interviewer:** Yes. One payer per expense, and a list of people who share it. The payer may or may not be one of them.
- **You:** Which split types?
- **Interviewer:** Equal, exact amounts, and percentages.
- **You:** What if the exact amounts don't add up to the bill, or the percentages to 100?
- **Interviewer:** Reject it.
- **You:** Rs 100 split three ways doesn't divide evenly. Who gets the extra paisa?
- **Interviewer:** Your call, but the total must always match the bill.
- **You:** What should a user see?
- **Interviewer:** Their balance in the group: owed or owing. And a "settle up" suggestion with as few payments as reasonable.
- **You:** Currencies, recurring bills, receipts, notifications?
- **Interviewer:** Out of scope. Mention how you'd add them.

Agreed, written at the top of the file:

- Users and groups. An expense has a group, one payer, an amount and its participants.
- Split equal, exact (must add up) or percent (must add up to 100). Bad input is rejected.
- Money is exact: shares always add up to the bill, with a stated rule for the extra paisa.
- Each user's net balance in the group. Settle-up payments. A short list of payments that zeroes everyone.
- Out of scope: currencies, recurring expenses, receipts, notifications.

## Steps 2 to 4: nouns to classes

| Noun | Becomes | Why |
| --- | --- | --- |
| user | a string id here | no behaviour in this problem |
| group | class `Group` (members, expenses, balances) | owns the rules for adding and settling |
| expense | class `Expense` (payer, amount, shares, description) | a record; never changed once added |
| split type | interface `SplitStrategy` with three classes | stated to vary (Strategy) |
| amount of money | `int` paise | exact; explained below |
| balance | one number per user in `Group.balance` | explained below |
| "who pays whom" | a list of (payer, payee, amount) from `simplify()` | computed, not stored |

## Version 1: floats and a table of debts

The first version most people write stores who owes whom, pair by pair, in rupees as floats:

```python
from collections import defaultdict

class TripV1:
    def __init__(self) -> None:
        self.debts: dict[tuple[str, str], float] = defaultdict(float)   # (debtor, creditor) -> rupees

    def add(self, payer: str, amount: float, people: list[str]) -> list[float]:
        share = round(amount / len(people), 2)
        for p in people:
            if p != payer:
                self.debts[(p, payer)] += share
        return [share] * len(people)

trip = TripV1()
shares = trip.add("asha", 100.0, ["asha", "ben", "chen"])
assert round(sum(shares), 2) == 99.99                # a paisa vanished
assert 0.1 + 0.2 != 0.3                              # and floats can't even add these exactly
```

It looks right on screen, and it is wrong in two ways that grow with use.

## Change request 1: "the totals don't match the bills"

:::think
Rs 100 split three ways is 33.33 each, which adds up to 99.99. You may not change the bill. How would you make the three shares add up to exactly 100, and how would you store money so no arithmetic ever loses a part of a paisa?
:::

**Store money as whole paise, in an `int`.** Integers are exact: 10000 split three ways is 3333 each with 1 left over. Then make a rule for the leftover and write it down: the first participants in the list get one extra paisa each. Rs 100 becomes 3334 + 3333 + 3333, which is exactly 10000.

Floats can't do this, because most decimal fractions (like 0.1) have no exact binary form. The tiny errors add up across thousands of expenses. Money in any LLD round is an integer of the smallest unit, or a `Decimal`. Interviewers notice.

## Change request 2: "add a split by shares"

Equal, exact, percent, and now "by shares" (2 : 1 : 1), and next "by adjustment". Each split type turns (amount, participants) into shares that add up exactly. The group should never change when a new one arrives. You know this one: it is week 3's **Strategy**. Each strategy also checks its own input (exact amounts add up, percentages add up to 100), because only it knows its rules.

## Change request 3: "the debt table is a mess"

Version 1 stores one entry per pair of people. Ten friends can have 90 entries. When Asha owes Ben 40 and Ben owes Asha 30, both entries sit there unless you remember to net them. And "settle the group" has to untangle a web.

:::think
For settling up, does it matter **who** Ben owes, or only **how much** he owes overall? What is the smallest thing you could store per person that still lets you settle the group?
:::

**Store one net balance per person.** Positive means the group owes you; negative means you owe the group. An expense changes it in two moves: the payer's balance goes up by the whole bill, and each participant's balance goes down by their share (the payer's own share included).

A real-world picture: a shared kitty on a trip. Nobody tracks "I owe Ben for the auto". Each person just knows how much they have put in compared with what they have used. At the end, the ones who are behind pay the ones who are ahead.

This gives you an **invariant**, a fact that must hold after every change: **all balances add up to zero**, because every paisa someone is owed, someone else owes. You can assert it in every test, and a bug in any split shows up at once.

## Change request 4: "suggest who pays whom"

Balances say Asha is +60, Ben is -40 and Chen is -20. The obvious plan is two payments: Ben pays Asha 40, Chen pays Asha 20.

With many people, a simple greedy rule works well: **the person who owes the most pays the person who is owed the most, as much as they can; repeat.** Each payment brings at least one person to exactly zero, so with n people there are at most n - 1 payments. A heap keeps finding the biggest of each side quick.

Finding the true minimum number of payments is a much harder problem (it can take exponential time). Say that in the interview, and say that the greedy plan is what real apps use.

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


## Mistakes reviewers see

- **Floats for money.** Shares that add up to 99.99, and balances that drift by a paisa a month. Use integer paise.
- **No rule for the extra paisa,** or a rule that changes the total. Shares must always add up to the bill exactly.
- **Storing every pairwise debt** and trying to settle a web. One net balance per person, then simplify.
- **Forgetting the payer's own share.** The payer is owed the bill minus what they used themselves.
- **Splits that don't check their input.** Exact amounts that add up to 999 of 1000 silently create money.
- **`if split_type == "equal": ... elif ...` inside `Group`.** The fourth split type edits the group. Use Strategy.

:::qa
? Why `int` paise and not Python's `Decimal`?
Both are exact. Integers are simpler, faster and the same in every language and database. `Decimal` helps when you need fractions of the smallest unit (currency conversion, interest). For splitting bills, paise as integers is the standard answer.
? Isn't giving the extra paisa to the first person unfair?
It is one paisa, and the rule is stated and repeatable. Some apps rotate who gets it, or give it to the payer. What matters is that some rule exists and the total is always exact.
? With net balances, how do I show "you owe Ben 40"?
From the balances, you can't, and the app usually doesn't need to: it shows "you owe 40" and a simplify plan. If the product really needs pairwise debts, keep a second table keyed by (debtor, creditor) beside the balances, and say its cost: up to n squared entries.
? How do I edit an expense?
Reverse its effect on balances (the payer loses what they gained; each participant gets back their share), then add the new version. Keep the old expense as history rather than changing it in place. The exercise below builds the reversal.
? What about two people adding expenses at the same moment?
In one process, a lock in `Group`. With a database, write the expense and the balance changes in one transaction, or compute balances from the expense rows with a query and cache them.
:::

:::exercise Split by shares
Write `SharesSplit`: each participant has a whole number of shares (2 : 1 : 1), and the amount is divided in proportion. The total must still be exact, with leftovers going to the first participants, like the other strategies. Raise `ValueError` when someone has no shares, or zero.
--- starter python
```python
@dataclass
class SharesSplit:
    weights: dict[str, int]

    def shares(self, amount: Paise, participants: list[str]) -> dict[str, Paise]:
        ...   # your code
```
--- examples
```python
def test_two_to_one_to_one():
    """Rs 10 split 2 : 1 : 1 is 5, 2.50 and 2.50"""
    got = SharesSplit({"a": 2, "b": 1, "c": 1}).shares(1000, ["a", "b", "c"])
    assert got == {"a": 500, "b": 250, "c": 250}, f"got {got}"
```
--- tests
```python
def test_the_leftover_goes_to_the_first():
    """100 paise split 1 : 1 : 1 still adds up to 100, and the first person takes the extra one"""
    got = SharesSplit({"a": 1, "b": 1, "c": 1}).shares(100, ["a", "b", "c"])
    assert got == {"a": 34, "b": 33, "c": 33}, f"got {got}, expected 34, 33, 33"

def test_every_amount_adds_up():
    """The shares add up to the bill for every amount from 1 to 500 paise"""
    split = SharesSplit({"a": 3, "b": 5, "c": 7})
    for amount in range(1, 501):
        got = split.shares(amount, ["a", "b", "c"])
        assert sum(got.values()) == amount, f"for {amount} paise the shares add up to {sum(got.values())}"

def test_bad_weights_are_refused():
    """A missing person or zero shares raises ValueError"""
    for weights in ({"a": 1}, {"a": 1, "b": 0}, {"a": 1, "b": -1}):
        try:
            SharesSplit(weights).shares(100, ["a", "b"])
        except ValueError:
            continue
        raise AssertionError(f"weights {weights} for a and b should raise ValueError")

def test_the_group_takes_it_unchanged():
    """A Group works with the new split"""
    g = Group("goa", {"a", "b"})
    g.add_expense("a", 900, ["a", "b"], SharesSplit({"a": 1, "b": 2}))
    assert (g.balance["a"], g.balance["b"]) == (600, -600), f"balances are {dict(g.balance)}, expected a +600 and b -600"
```
--- checks
class SharesSplit
unchanged Group
max-method-lines SharesSplit 12
--- hint
It is `PercentSplit` with the total of the weights in place of 100. Check that the weights name every participant and are positive.
--- answer
```python
@dataclass
class SharesSplit:
    weights: dict[str, int]

    def shares(self, amount: Paise, participants: list[str]) -> dict[str, Paise]:
        if set(self.weights) != set(participants) or min(self.weights.values()) <= 0:
            raise ValueError("every participant needs a positive number of shares")
        total = sum(self.weights.values())
        out = {u: amount * self.weights[u] // total for u in participants}
        for u in participants[: amount - sum(out.values())]:
            out[u] += 1
        return out

assert SharesSplit({"a": 2, "b": 1, "c": 1}).shares(1000, ["a", "b", "c"]) == {"a": 500, "b": 250, "c": 250}
odd = SharesSplit({"a": 1, "b": 1, "c": 1}).shares(100, ["a", "b", "c"])
assert odd == {"a": 34, "b": 33, "c": 33} and sum(odd.values()) == 100
```

`Group` was not edited: it calls `split.shares(...)` whatever the split is.
:::

:::exercise Delete an expense
Write `delete_expense(group, expense_id)`. It removes the expense and undoes its effect on balances exactly, so balances are as if it had never been added. Raise `KeyError` for an unknown id.
--- starter python
```python
def delete_expense(group: Group, expense_id: int) -> None:
    ...   # your code
```
--- examples
```python
def _trip():
    g = Group("pune", {"asha", "ben", "chen"})
    g.add_expense("asha", 3000, ["asha", "ben", "chen"], EqualSplit())
    return g

def test_balances_go_back():
    """After the delete, balances are as if the expense was never there"""
    g = _trip()
    before = dict(g.balance)
    wrong = g.add_expense("ben", 99900, ["asha", "chen"], EqualSplit())
    delete_expense(g, wrong.id)
    assert dict(g.balance) == before, f"balances are {dict(g.balance)}, expected {before}"
```
--- tests
```python
def test_the_expense_is_gone():
    """The expense leaves the list, and the others stay"""
    g = _trip()
    wrong = g.add_expense("ben", 500, ["asha"], EqualSplit())
    delete_expense(g, wrong.id)
    assert len(g.expenses) == 1, f"{len(g.expenses)} expenses are left, expected 1"
    assert wrong.id not in [e.id for e in g.expenses], "the deleted expense is still in the list"

def test_odd_paise_are_undone_exactly():
    """An amount that does not divide evenly is undone to the paisa"""
    g = _trip()
    before = dict(g.balance)
    odd = g.add_expense("chen", 1001, ["asha", "ben", "chen"], EqualSplit())
    delete_expense(g, odd.id)
    assert dict(g.balance) == before, "use the stored shares; working them out again can move a paisa"
    assert sum(g.balance.values()) == 0, "balances must add up to zero"

def test_an_unknown_or_deleted_id_is_refused():
    """An unknown id, or the same id twice, raises KeyError and changes nothing"""
    g = _trip()
    one = g.expenses[0].id
    delete_expense(g, one)
    for bad in (one, 987654):
        try:
            delete_expense(g, bad)
        except KeyError:
            continue
        raise AssertionError(f"deleting id {bad} should raise KeyError")
    assert not any(g.balance.values()), "a refused delete changed the balances"
```
--- checks
unchanged Group
--- hint
`add_expense` did two moves: payer up by the amount, each participant down by their share. Do the opposite of both.
--- answer
```python
def delete_expense(group: Group, expense_id: int) -> None:
    exp = next((e for e in group.expenses if e.id == expense_id), None)
    if exp is None:
        raise KeyError(expense_id)
    group.balance[exp.payer] -= exp.amount
    for user, share in exp.shares.items():
        group.balance[user] += share
    group.expenses.remove(exp)

trip2 = Group("pune", {"asha", "ben", "chen"})
trip2.add_expense("asha", 3000, ["asha", "ben", "chen"], EqualSplit())
before = dict(trip2.balance)
mistake = trip2.add_expense("ben", 999_00, ["asha", "chen"], EqualSplit(), "typo: 999 instead of 9.99")
delete_expense(trip2, mistake.id)
assert trip2.balance == before and sum(trip2.balance.values()) == 0
```
:::

## Interview notes

**Requirements:** groups; expense with one payer, amount, participants; split equal, exact (must add up), percent (must add up to 100); exact money with a stated leftover rule; net balance per user; settle-up payments; simplify to at most n - 1 payments. Out of scope: currencies, recurring, receipts, notifications.

**Classes:** `Group` (members, expenses, `balance` dict, `add_expense`, `settle`, `simplify`); `Expense` (immutable record); `SplitStrategy` (`EqualSplit`, `ExactSplit`, `PercentSplit`); money as `int` paise.

**Say out loud:** floats are wrong for money; leftovers go to the first participants; balances always sum to zero (assert it); net balances instead of an n-squared debt graph; greedy simplify with two heaps (biggest debtor pays biggest creditor), at most n - 1 payments, true minimum is NP-hard; Observer for notifications.

**Extensions to rehearse:**

- **Who owes whom, pairwise:** keep a second ledger keyed by (debtor, creditor) updated per expense, if the product shows "you owe Ben Rs 40" without simplifying. Say the cost: n squared pairs at worst.
- **More split types:** by shares (2 : 1 : 1) and by adjustment (equal plus Rs 50 extra for one person). New strategies; `Group` does not change.
- **Editing or deleting an expense:** reverse its effect on balances (subtract what it added), then apply the new version. Keep expenses immutable and store edits as new versions for an audit trail.
- **Currencies:** store the currency on the expense and keep a balance per currency; converting at display time only.
- **Concurrency and storage:** two people adding expenses at once. In a database, write the expense and the balance changes in one transaction, or derive balances from expenses with a query (always correct, slower) and cache them.
- **Notifications:** an Observer on `Group` (`on_expense_added`), so email or push can be added without touching the core.
