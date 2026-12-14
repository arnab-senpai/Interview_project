---
id: hld-sagas
title: "Sagas, on a Thali order that spans four services"
track: hld
kind: chapter
format: lesson
minutes: 45
summary: "Layer 6, one business workflow across several services, each with its own database. Why one transaction cannot cover them and why two-phase commit is rarely the answer, sagas as a sequence of local transactions with compensations, orchestration versus choreography, the pivot step after which you can only go forward, idempotent and semantic compensations, timeouts, and keeping the saga's state durable. Learned when a restaurant declined an order after the customer's money was already held."
sources:
  - { title: "Hector Garcia-Molina and Kenneth Salem, Sagas (SIGMOD 1987)", url: "https://dl.acm.org/doi/10.1145/38713.38742" }
  - { title: "Chris Richardson, Pattern: Saga (microservices.io)", url: "https://microservices.io/patterns/data/saga.html" }
  - { title: "Temporal documentation, Workflows (durable execution)", url: "https://docs.temporal.io/workflows" }
  - { title: "AWS Step Functions developer guide, Saga pattern with compensating transactions", url: "https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/saga.html" }
  - { title: "Martin Kleppmann, Designing Data-Intensive Applications (O'Reilly, 2017), chapter 9, Distributed transactions and consensus" }
  - { title: "Thali's services, steps and timeouts are planning assumptions for a made-up app, not measurements" }
lastVerified: 2026-12-14
---

## Before you start

This is an optional chapter. Week 5 showed that one database transaction makes several writes all-or-nothing, and the outbox lesson made one service's database and its events agree. This lesson handles a **workflow** whose steps live in **different services with different databases**, where no single transaction can reach. You need the outbox (each saga step publishes its result that way) and week 4's idempotency.

## The situation: money held, no food

A Thali order now crosses four services, each with its own database:

1. **Menu service:** reserve the dish (limited dishes have stock).
2. **Payments:** authorise ₹320 on the customer's card (hold the money, PayCo from week 4).
3. **Restaurant service:** the restaurant accepts or declines on its tablet, within 3 minutes.
4. **Rider service:** assign a rider once the food is being cooked.

On Sunday, a restaurant declines 140 orders after closing its kitchen early. For each one, the customer's ₹320 stays **held** on their card for up to 7 days (the bank's authorisation expiry), the dish stays reserved so other customers see it as sold out, and support gets 140 angry calls.

:::think
Before reading on: when the restaurant declines at step 3, which earlier steps need undoing, in what order, and what does "undo" mean for a payment authorisation? Is it a delete?
:::

## The obvious fix, and why it hurts

"Put all four steps in one transaction." They are four databases owned by four teams; there is no single transaction to put them in.

"Use two-phase commit." A coordinator asks every service to prepare, then tells all to commit. Each service holds locks while waiting for the slowest one (here, a restaurant that may take 3 minutes to tap Accept), and if the coordinator dies between the phases, the participants wait, locked, until it returns. PayCo, an outside provider, will not take part in your two-phase commit anyway.

"Catch the decline in the restaurant service and call the others to undo." Now the restaurant service must know about payments and menus, and if it crashes halfway through the undo, nobody knows which undo steps ran.

## The idea: a saga

A **saga** is a workflow made of **local transactions**, one per service, where each step has a **compensating action** that semantically undoes it. If a step fails, the saga runs the compensations of the steps already done, in **reverse order**.

The picture: booking a trip. You book the flight, then the hotel, then the car. The car company has nothing; you do not "roll back time", you cancel the hotel booking and then the flight booking, each by its own cancellation process, which may itself have a fee. Each booking was real and is undone by a new action, not erased.

For Thali:

| Step | Action | Compensation |
|---|---|---|
| 1 | Reserve the dish | Release the dish |
| 2 | Authorise ₹320 | Void the authorisation |
| 3 | Restaurant accepts | (none: it is the last step that can fail) |
| 4 | Assign a rider | Retry until it works (no going back once food is cooking) |

Prove the decline with compensations:

```python
class Declined(Exception):
    pass

ledger: list[str] = []
stock = {"biryani": 5}
auths: dict[str, str] = {}

def reserve(o): stock["biryani"] -= 1; ledger.append(f"reserved biryani for {o}")
def release(o): stock["biryani"] += 1; ledger.append(f"released biryani for {o}")
def authorise(o): auths[o] = "held"; ledger.append(f"held ₹320 for {o}")

def void(o):
    if auths.get(o) == "held":                 # idempotent: voiding twice changes nothing
        auths[o] = "voided"
        ledger.append(f"voided hold for {o}")

def restaurant_accepts(o):
    raise Declined("kitchen closing early")

def nothing(o):
    pass

steps = [("reserve stock", reserve, release), ("authorise payment", authorise, void),
         ("restaurant accepts", restaurant_accepts, nothing)]

def run(order, steps):
    done = []
    for name, act, undo in steps:
        try:
            act(order)
        except Declined as e:
            for _, _, compensate in reversed(done):     # undo in reverse order
                compensate(order)
            return f"cancelled at {name}: {e}"
        done.append((name, act, undo))
    return "confirmed"

assert run("o9", steps) == "cancelled at restaurant accepts: kitchen closing early"
assert ledger == ["reserved biryani for o9", "held ₹320 for o9", "voided hold for o9", "released biryani for o9"]
assert stock["biryani"] == 5 and auths["o9"] == "voided"
void("o9")                                               # a retried compensation
assert ledger.count("voided hold for o9") == 1           # happens once
```

Four rules make sagas work in practice:

- **Compensations are semantic.** You do not delete the authorisation row; you **void** it, and the history shows both. For a captured payment the compensation is a **refund**, a new transaction.
- **Compensations are idempotent and retried until they succeed.** A compensation that fails is retried (with backoff) because there is no further fallback; after many failures it goes to a person.
- **Put the pivot last among the steps that can fail.** The **pivot** is the step after which the saga can only go forward. Once the restaurant accepts and starts cooking, Thali will not undo it; step 4 (find a rider) is retried until it succeeds. Order the steps so everything that may fail happens before the pivot, and the cheap, reversible things happen first.
- **The saga's state is durable.** Which step it is on, and what has been done, is stored in a database (and changed through the outbox), so a crashed orchestrator resumes where it stopped.

Step through the Sunday decline:

```scene
order-saga
```

## Orchestration or choreography

Two ways to drive the steps:

- **Orchestration:** one **orchestrator** (an "order saga" service, or a workflow engine such as Temporal or AWS Step Functions) tells each service what to do and waits for the reply. The workflow is in one place, easy to read, test and monitor.
- **Choreography:** no central driver; each service reacts to the previous service's event (`DishReserved` → payments authorises → `PaymentAuthorised` → restaurant service asks the tablet). No single owner, loosely coupled, but the workflow is spread across services, and "what happens on a decline?" has no single place to read.

Use choreography for short, simple chains owned by one team; use orchestration when there are many steps, compensations and timeouts, as in Thali's checkout.

## Isolation: the part sagas give up

A saga has no isolation: other requests see the intermediate states. Between steps 1 and 3 the dish shows as one fewer in stock, even if the saga later cancels. Handle it deliberately:

- Show the state honestly ("Waiting for the restaurant to accept").
- Use **semantic locks**: a status such as `PENDING` on the order that other workflows check before acting on it.
- Order steps so that the visible, reversible ones come first and nothing irreversible happens before the pivot.

## The change request: auto-cancel after 3 minutes

Product wants orders cancelled automatically if the restaurant does not answer within 3 minutes.

:::think
Where does the 3-minute timer live, and what happens if the restaurant taps Accept at 3 minutes 1 second, just after the cancellation started?
:::

The timer belongs to the saga: when it reaches step 3, it records a deadline in its durable state; a scheduler (or the workflow engine's durable timer) wakes it at the deadline. The race is settled by **one conditional update** on the order's status in the restaurant service, week 5's tool: `UPDATE orders SET status = 'ACCEPTED' WHERE id = ? AND status = 'AWAITING_RESTAURANT'` for the tap, and the same with `'TIMED_OUT'` for the timer. Exactly one wins. If the timer wins, the tablet shows "This order was cancelled" and the saga compensates; if the tap wins, the timer finds the order already accepted and does nothing.

:::qa
? Is a saga eventually consistent?
Yes. In the middle, services disagree (stock reserved, payment not yet held). The saga's guarantee is that it ends either fully done or fully compensated.
? Can a compensation fail permanently?
It can, for example if PayCo is down for a day. Retry with backoff, alert, and keep a dashboard of stuck sagas for a person. Design compensations to be things that can eventually always succeed.
? When is two-phase commit fine?
Inside one database system that supports it (several shards of the same distributed database), over a fast network, for short transactions. Distributed SQL databases do a form of it internally. Across services and outside providers, use sagas.
? Do I need a workflow engine?
For one or two simple sagas, a state table plus the outbox is enough. With many sagas, timers and long waits (hours or days), an engine such as Temporal saves a lot of hand-written state handling.
:::

## When not to use them

Do not split one business transaction across services if it can stay in one service and one database; a saga is the price of that split, not a goal. Do not use a saga where you need strict isolation (a bank transfer between two accounts in one ledger belongs in one database transaction). And do not write compensations that cannot be retried safely.

:::exercise Order the steps
Thali adds a fifth step, "apply a coupon" (marks the customer's coupon as used, from week 5's lesson). Where does it go in the saga, what is its compensation, and why?
--- answer
Put it early, before the payment authorisation: it is reversible and cheap, and the amount to authorise depends on it. Its compensation un-marks the coupon (`UPDATE ... SET used = used - 1` plus deleting or flagging the redemption row by order id), idempotent by order id. It must come before the pivot (restaurant accepts), so a decline can release it.
:::

:::exercise Write a saga runner
`steps` is a list of `(name, action, compensate)`; each action and compensation takes no arguments. An action that fails raises an exception. Finish `run_saga(steps)` to return a log: `"do <name>"` for each successful action; on the first failure, `"fail <name>"`, then `"undo <name>"` for each completed step in reverse order. A compensation that raises is retried up to 3 attempts in total; if all 3 fail, log `"stuck <name>"` and carry on with the remaining compensations.
--- starter python
```python
def run_saga(steps: list) -> list[str]:
    ...   # your code
```
--- examples
```python
def test_all_steps_succeed():
    """With no failure, every step runs and nothing is undone"""
    ok = lambda: None
    assert run_saga([("a", ok, ok), ("b", ok, ok)]) == ["do a", "do b"]
```
--- tests
```python
def boom():
    raise RuntimeError("no")

def test_failure_compensates_in_reverse():
    """A failed step triggers compensations of done steps, newest first"""
    ok = lambda: None
    log = run_saga([("a", ok, ok), ("b", ok, ok), ("c", boom, ok), ("d", ok, ok)])
    assert log == ["do a", "do b", "fail c", "undo b", "undo a"]

def test_flaky_compensation_is_retried():
    """A compensation that fails twice then works is retried and logged once"""
    tries = []
    def flaky():
        tries.append(1)
        if len(tries) < 3:
            raise RuntimeError("try again")
    ok = lambda: None
    assert run_saga([("a", ok, flaky), ("b", boom, ok)]) == ["do a", "fail b", "undo a"]
    assert len(tries) == 3

def test_stuck_compensation_does_not_stop_the_rest():
    """A compensation that never works is logged as stuck and the others still run"""
    ok = lambda: None
    log = run_saga([("a", ok, ok), ("b", ok, boom), ("c", boom, ok)])
    assert log == ["do a", "do b", "fail c", "stuck b", "undo a"]
```
--- answer
```python
def run_saga(steps: list) -> list[str]:
    log, done = [], []
    for name, action, compensate in steps:
        try:
            action()
        except Exception:
            log.append(f"fail {name}")
            for done_name, undo in reversed(done):
                for _ in range(3):
                    try:
                        undo()
                        log.append(f"undo {done_name}")
                        break
                    except Exception:
                        continue
                else:
                    log.append(f"stuck {done_name}")
            return log
        log.append(f"do {name}")
        done.append((name, compensate))
    return log

assert run_saga([("a", lambda: None, lambda: None)]) == ["do a"]
```

A real orchestrator writes each log line to its database before moving on, so a crash resumes from the last recorded step instead of starting again, and it waits with backoff between compensation attempts.
:::

## Your design toolbox

Added in this lesson:

- A workflow across services is a saga: local transactions plus compensations, undone in reverse.
- Compensations are semantic (void, refund, release), idempotent, and retried until they succeed.
- Put the steps that can fail before the pivot; after it, only retry forward.
- Keep saga state durable and drive changes through the outbox; orchestrate when there are many steps and timers.
- Sagas give up isolation: show pending states and guard races with conditional updates.

## Interview notes

### What to say in two minutes

"Checkout spans menu, payments, restaurant and rider services, each with its own database, so I use an orchestrated saga rather than two-phase commit. The orchestrator keeps its state in its own table and sends commands through the outbox. Steps: reserve the dish, authorise payment, wait up to 3 minutes for the restaurant, then assign a rider. Reserve and authorise have compensations, release and void, which are idempotent and retried with backoff; the restaurant's acceptance is the pivot, after which rider assignment only retries forward. A timeout and the restaurant's tap race on a conditional status update, so exactly one wins. In-between states are visible as 'pending', and stuck compensations raise an alert."

### Trade-offs to name

| Choice | Buys | Costs |
|---|---|---|
| One database transaction | Atomic and isolated | Only works inside one service's database |
| Two-phase commit | Atomic across participants | Blocking, slow, rarely supported across services |
| Orchestrated saga | Workflow in one place; easy timeouts | One more service; it must be durable |
| Choreographed saga | Loose coupling; no central service | Workflow scattered; hard to follow failures |

### Follow-ups interviewers ask

- **"What if the orchestrator crashes mid-saga?"** Its state is in a database; it resumes from the last recorded step, and every step and compensation is idempotent.
- **"What if a compensation fails?"** Retry with backoff; after many failures, park the saga for a person, with an alert.
- **"How do you avoid a customer seeing half a saga?"** Show pending statuses; order steps so irreversible ones come after the pivot.
- **"Why not 2PC?"** Blocking locks across services, a coordinator that can stall everyone, and outside providers that cannot join.

### The staff-level edge

- Model sagas as explicit state machines with named states and allowed transitions; it makes stuck-saga dashboards and audits easy.
- Long sagas need versioning: a saga started on the old code must finish correctly after a deploy changes the steps.
- The hardest saga bugs are races between a timeout and a late success; settle every such race with one conditional write.
