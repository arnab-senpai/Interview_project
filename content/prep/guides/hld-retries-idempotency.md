---
id: hld-retries-idempotency
title: "Retries, idempotency and circuit breakers, on Thali's double charge and a slow payment provider"
track: hld
kind: chapter
format: lesson
minutes: 60
summary: "Layer 3, the services: what to do when a call to another service is slow or fails. Timeouts that bound every wait, retries with exponential backoff and full jitter, retry budgets, idempotency keys that make a retried payment safe, and circuit breakers and bulkheads that stop one slow dependency from taking the whole app down. Learned on a Friday when Thali charged customers twice and a slow payment provider took order tracking down with it."
sources:
  - { title: "Marc Brooker, Timeouts, retries, and backoff with jitter (Amazon Builders' Library)", url: "https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/" }
  - { title: "Marc Brooker, Exponential backoff and jitter (AWS Architecture Blog, 2015)", url: "https://aws.amazon.com/blogs/architecture/exponential-backoff-and-jitter/" }
  - { title: "Stripe API reference, Idempotent requests", url: "https://docs.stripe.com/api/idempotent_requests" }
  - { title: "IETF HTTPAPI working group, The Idempotency-Key HTTP header field (Internet-Draft, still a draft in 2026)", url: "https://datatracker.ietf.org/doc/draft-ietf-httpapi-idempotency-key-header/" }
  - { title: "Martin Fowler, CircuitBreaker", url: "https://martinfowler.com/bliki/CircuitBreaker.html" }
  - { title: "Google SRE book, chapter 22, Addressing cascading failures", url: "https://sre.google/sre-book/addressing-cascading-failures/" }
  - { title: "Michael Nygard, Release It! (2nd edition, Pragmatic Bookshelf, 2018), stability patterns: timeouts, circuit breaker, bulkheads" }
  - { title: "Thali traffic, timing and the payment provider PayCo are planning assumptions for a made-up app, not measurements" }
lastVerified: 2026-12-14
---

## Before you start

You need last week's two lessons: the load balancer that spreads requests over Thali's API servers, and the gateway in front of it. This lesson starts layer 3, **the services**. Behind the API, Thali is now a few services (orders, menus, notifications, and an outside payment provider) that call each other and outside providers over the network. Every one of those calls can be slow, can fail, or can **succeed without you hearing about it**. This lesson is about living with that.

## The situation: one bad Friday at Thali

Thali takes card and UPI payments through an outside payment provider, which we will call **PayCo**. On a normal night a charge takes about 300 ms.

**7:40 pm.** A customer on a train taps **Pay ₹420**. The phone waits, the train enters a tunnel, and after 10 seconds the app shows "Something went wrong". The customer taps Pay again. It works. Next morning the bank shows **two** charges of ₹420. Support gets 300 such complaints that night.

**8:15 pm.** PayCo has a bad night of its own: charges start taking 30 seconds. Within two minutes Thali's order service is down: carts do not open, order tracking spins, even customers who pay cash on delivery cannot order. Nothing is wrong with carts or tracking. They just share servers with the code that waits for PayCo.

:::think
Before reading on, answer both for yourself. In the 7:40 story, did the first payment fail? How could Thali's server have known the second tap was the same payment? In the 8:15 story, why would a slow **payment** provider stop **order tracking** from loading?
:::

## The obvious fix, and why it hurts

The 7:40 team says "never retry payments". But the customer **will** retry, by tapping again, and phones on trains lose replies all the time. Refusing every second attempt loses real orders.

The 8:15 team says "retry 3 times so a slow PayCo still succeeds". That makes it worse, as you will prove below: each payment now holds a server thread for up to four tries instead of one, so the server runs out of threads faster, and PayCo, already struggling, gets four times the traffic.

A third idea: "before charging, check whether this order is already paid". Two taps 200 ms apart both check, both see "not paid", and both charge. A check-then-act is a race unless something makes it atomic.

The root problem is the same in both stories. Over a network, a call has **three** outcomes, not two: it worked, it failed, or **you do not know** (a timeout). A timeout does not tell you whether the work happened. Everything in this lesson is a way to act safely in that third case.

## The idea, part 1: bound every wait with a timeout

A real-world picture: a restaurant kitchen where one cook waits at the back door for a delivery that is not coming. Soon every cook is at the back door, and nobody is cooking. The fix starts with a rule: wait at most two minutes, then get back to the stove.

Thali's order service (cart, checkout, tracking, and the code that calls PayCo) runs on 4 servers with 50 worker threads each: **200 threads** in all. A thread is busy for as long as the request it serves takes, including time spent waiting on PayCo. **Little's law** gives the number of busy threads: arrival rate × time each request takes. Prove the 8:15 outage with it:

```python
def threads_busy(calls_per_second: float, seconds_each: float) -> float:
    """Little's law: work in progress = arrival rate x time each piece of work takes."""
    return calls_per_second * seconds_each

POOL = 200
orders = threads_busy(1_500, 0.050)          # tracking, cart, checkout: 75 threads
payments = threads_busy(21, 0.300)           # about 6 threads on a normal night
assert orders + payments < POOL

hung = threads_busy(21, 30.0)                # PayCo answers in 30 s, no timeout of ours
assert hung > POOL                           # 630 threads wanted: tracking and carts die too

timed_out = threads_busy(21, 2.0)            # our timeout: 2 s
assert orders + timed_out < POOL             # 117 of 200: survives

retried = threads_busy(21 * 4, 2.0)          # ...plus 3 immediate retries per payment
assert orders + retried > POOL               # 243 of 200: retries finish the job
```

Only 21 payments a second (75,000 orders an hour) took down a service that handles 1,500 other requests a second, because each payment held a thread for 30 seconds. Many HTTP client libraries have **no timeout by default**, or one of several minutes. So the first rule of layer 3: **every network call gets a timeout**, chosen from the dependency's normal latency (a little above its 99th percentile, here 2 s for a call that usually takes 300 ms), not from hope.

The last two lines show the catch: a timeout plus eager retries puts you back over the edge. Retries need rules.

## The idea, part 2: retry with backoff, jitter and a budget

Retrying is right when a failure is **brief and random**: one lost packet, one server restarting. It is wrong when the dependency is **overloaded**, because every retry is more load. Three rules make retries help more than they hurt.

**Back off.** Wait before retrying, and wait longer each time: 1 s, then 2 s, then 4 s (exponential backoff), up to a cap.

**Add jitter.** If PayCo blips at 8:15:00 and 10,000 phones all wait exactly 1 s, they all come back at 8:15:01: a wall of traffic exactly when PayCo is weakest. **Full jitter** waits a random time between 0 and the backoff instead:

```python
import random

def worst_100ms(delays: list[float]) -> int:
    """The most retries that land in any one tenth of a second."""
    buckets: dict[int, int] = {}
    for d in delays:
        buckets[int(d * 10)] = buckets.get(int(d * 10), 0) + 1
    return max(buckets.values())

rnd = random.Random(7)
phones = 10_000
plain = [1.0 * 2 ** 0 for _ in range(phones)]                                  # everyone waits exactly 1 s
jittered = [rnd.uniform(0, min(30.0, 1.0 * 2 ** 0)) for _ in range(phones)]   # full jitter, first retry
assert worst_100ms(plain) == 10_000          # one wall of 10,000 requests at t = 1 s
assert worst_100ms(jittered) < 1_200         # about 1,000 per 100 ms, spread over the second
```

**Cap the total with a budget.** Retries multiply across layers. If the phone retries 3 times, the API retries 3 times, and the payments service retries 3 times, one tap can become 3 × 3 × 3 calls to PayCo:

```python
assert 3 ** 3 == 27   # three layers, each trying 3 times
```

Two habits stop this. Retry at **one** layer only (usually the one closest to the failure, or the client), and give retries a **budget**: for example, retries may add at most 10% on top of normal requests. When the budget is spent, fail fast instead of retrying. A healthy service with a rare blip retries freely; a sick one gets almost no extra traffic. You will write a retry budget in the exercises.

And never retry what is not safe to repeat. Reading a menu twice is harmless. Charging a card twice is not. That needs part 3.

## The idea, part 3: idempotency keys make a retry safe

An operation is **idempotent** if doing it twice has the same effect as doing it once. "Set order 9's status to delivered" is idempotent. "Charge ₹420" is not. An **idempotency key** turns the second into the first.

The picture: a cheque with a serial number. If the bank is handed a photocopy of cheque #991, the clerk sees that #991 has already been paid and hands back the original receipt instead of paying again.

How Thali does it:

1. When the customer opens the payment screen, the **app** makes a random key for this payment attempt, say `k7`, and sends it with every try: `Idempotency-Key: k7`.
2. The server tries to **claim** the key by inserting a row with a unique constraint on `(customer, key)`. The database, not an earlier read, decides who is first, so two taps 200 ms apart cannot both win.
3. Only the winner charges. It passes the key on to PayCo too (payment providers such as Stripe accept their own idempotency keys), then stores the response it sent.
4. A repeat with the same key gets the **stored** response back. No second charge.
5. Two edge cases get their own answers. If the first request is still running, answer `409 Conflict` ("try again shortly"). If the same key comes with a **different** request (another amount), answer `422`: that is a bug in the client, not a retry. These are the status codes the IETF Idempotency-Key draft suggests.

Prove it with a real unique constraint (SQLite, in memory):

```python
import json
import sqlite3

db = sqlite3.connect(":memory:")
db.execute("""CREATE TABLE idempotency (
    customer TEXT, key TEXT, request TEXT, state TEXT, code INTEGER, response TEXT,
    PRIMARY KEY (customer, key))""")
charges: list[dict] = []          # stands in for PayCo: every entry is real money

def pay(customer: str, key: str, body: dict) -> tuple[int, dict]:
    request = json.dumps(body, sort_keys=True)
    try:
        with db:   # one transaction: the unique key decides who is first
            db.execute("INSERT INTO idempotency VALUES (?, ?, ?, 'in_progress', NULL, NULL)",
                       (customer, key, request))
    except sqlite3.IntegrityError:
        seen, state, code, response = db.execute(
            "SELECT request, state, code, response FROM idempotency WHERE customer = ? AND key = ?",
            (customer, key)).fetchone()
        if seen != request:
            return 422, {"error": "this key was used for a different request"}
        if state == "in_progress":
            return 409, {"error": "the first request is still running; try again shortly"}
        return code, json.loads(response)          # replay: same answer, no new charge
    charges.append(body)                           # the real charge, passing the key on
    response = {"payment": f"pay_{len(charges)}", "amount": body["amount"]}
    with db:
        db.execute("UPDATE idempotency SET state = 'done', code = 201, response = ? "
                   "WHERE customer = ? AND key = ?", (json.dumps(response), customer, key))
    return 201, response

first = pay("cust_42", "k7", {"order": "ord_9", "amount": 420})
again = pay("cust_42", "k7", {"order": "ord_9", "amount": 420})      # the retry after a timeout
assert first == again == (201, {"payment": "pay_1", "amount": 420})
assert len(charges) == 1
assert pay("cust_42", "k7", {"order": "ord_9", "amount": 999})[0] == 422
assert pay("cust_42", "k8", {"order": "ord_10", "amount": 150})[0] == 201 and len(charges) == 2
```

Step through the 7:40 story again, this time with the key:

```scene
pay-retry
```

Three details that interviewers probe:

- **Who makes the key?** The client, once per user intent (one payment screen), not once per HTTP try. A key made fresh on every retry protects nothing.
- **How long do you keep keys?** Long enough to outlive every retry: Stripe keeps them for 24 hours. Then a cleanup job deletes old rows.
- **What if the server crashes after claiming the key but before charging?** The row is stuck at `in_progress`. Give it an expiry (say 60 s) after which a retry may take it over, and make the charge itself safe to repeat by passing the same key to PayCo. Then the worst case is a retry that asks PayCo again and gets PayCo's stored answer.

## The idea, part 4: circuit breakers and bulkheads

Timeouts cap how long **one** call can hurt. During the 8:15 outage, every payment still waited the full 2 s and then failed, for a whole minute. A **circuit breaker** notices that the dependency is down and stops calling it for a while.

The picture is the breaker in your home's fuse box. A short circuit trips it, so the fault cannot burn the house. After a while you flip it back to test; if the fault is still there, it trips again.

| State | What happens to a call | Moves when |
|---|---|---|
| Closed | Goes through; failures are counted | 5 failures in a row: to open |
| Open | Refused at once, no network call ("card payments are slow, try UPI or cash") | 15 s pass: to half-open |
| Half-open | One trial call goes through | Trial works: to closed. Trial fails: back to open |

```python
class CircuitBreaker:
    def __init__(self, failures_to_open: int = 5, open_seconds: float = 15.0):
        self.failures_to_open, self.open_seconds = failures_to_open, open_seconds
        self.state, self.failures, self.opened_at, self.trial = "closed", 0, 0.0, False

    def allow(self, now: float) -> bool:
        if self.state == "open" and now - self.opened_at >= self.open_seconds:
            self.state, self.trial = "half_open", False      # time to test the water
        if self.state == "open":
            return False                                     # fail fast, no call at all
        if self.state == "half_open":
            if self.trial:
                return False                                 # one trial call at a time
            self.trial = True
        return True

    def record(self, ok: bool, now: float) -> None:
        if ok:
            self.state, self.failures = "closed", 0
            return
        self.failures += 1
        if self.state == "half_open" or self.failures >= self.failures_to_open:
            self.state, self.opened_at = "open", now
```

Now replay one minute of PayCo being down, at 21 payments a second:

```python
def outage(use_breaker: bool) -> tuple[int, float | None]:
    """21 payments a second for 90 s; PayCo is down for the first 60 s.
    Returns the calls sent to PayCo while it was down, and when payments worked again."""
    breaker = CircuitBreaker()
    wasted, working_again = 0, None
    for tick in range(90 * 21):
        now = tick / 21
        if use_breaker and not breaker.allow(now):
            continue                       # answered at once: "card payments are slow, try UPI"
        ok = now >= 60
        breaker.record(ok, now)
        if not ok:
            wasted += 1                    # a thread held for 2 s, for nothing
        elif working_again is None:
            working_again = now
    return wasted, working_again

assert outage(False) == (1_260, 60.0)      # every payment for a minute waits 2 s, then fails
wasted, working_again = outage(True)
assert wasted == 8                         # 5 to open, then one trial every 15 s
assert 60 <= working_again < 61            # the next trial after recovery closes it
```

Without the breaker, 1,260 calls each held a thread for 2 s and still failed. With it, 8 calls reached PayCo during the outage, customers got an instant, honest answer, and PayCo got room to recover. The cost is a short delay after recovery (here under a second, at worst one 15 s wait).

A **bulkhead** is the other half. Ships are split into watertight compartments so one hole does not sink the ship. Give payment calls their **own** small pool (say 40 threads, or a limit of 40 calls in flight). When PayCo hangs, only that pool fills; the other 160 threads keep serving carts and tracking. At 8:15, a bulkhead alone would have kept order tracking up even before anyone added a breaker.

## The change request: a second payment provider

Finance signs a backup provider, **BackupPay**. The ask: "when a PayCo charge times out, send it to BackupPay instead, so the customer is never stuck".

:::think
A PayCo charge times out after 2 s. Did PayCo charge the card? What happens to the customer if Thali now charges BackupPay too?
:::

A timeout is the "you do not know" outcome. PayCo may have charged the card and lost the reply. Charging BackupPay as well is the 7:40 double charge again, now across two companies, where no idempotency key can help because they do not share one.

The safe design:

- **Fail over only on a clear "no".** If PayCo answers "declined" or "unavailable, not charged", try BackupPay. If it times out, first **ask PayCo** about this payment (by Thali's own payment id or the idempotency key) before doing anything else.
- **Fail over new payments, not the unknown ones.** When the breaker on PayCo opens, send **new** payments to BackupPay; leave the timed-out ones for a status check.
- **Reconcile.** Every night, compare Thali's payment table with both providers' reports, and refund any payment charged twice. Money systems always keep a reconciliation job, because some unknowns stay unknown until then.

:::qa
? Which HTTP methods are already idempotent?
GET, PUT and DELETE are defined as idempotent: doing them twice leaves the same state (a second DELETE may answer 404, but nothing more is deleted). POST is not, which is why "create" calls such as payments and orders need idempotency keys.
? Can I use the order id as the idempotency key?
Often yes, if one order has exactly one payment attempt. But if a customer may retry a declined card with a different card, each attempt needs its own key, or the second card's charge is wrongly treated as a repeat of the first.
? Should I retry on every error?
No. Retry on timeouts, connection errors, 503 and 429 (after the Retry-After time). Do not retry on 400, 401, 403, 404 or 422: the same request will fail the same way. Treat 500 with care, and only for idempotent calls.
? Is a circuit breaker per service or per server?
Usually per dependency per calling server, so each API server keeps its own breaker for PayCo. That needs no coordination, and a dead PayCo trips every breaker within seconds anyway. Some service meshes (Envoy) also eject single bad servers of a dependency, which is last week's outlier detection.
? Where do timeouts and breakers live: in my code or in the infrastructure?
Either. A library in the service (resilience4j in Java, tenacity for retries in Python) or a sidecar proxy in a service mesh. What matters is that one place owns them, so retries are not stacked at three layers by accident.
? Doesn't the deadline shrink as a request goes deeper?
It should. If the phone gives up after 10 s, a service three calls deep should not still be working at second 12. Pass the remaining time along (gRPC does this with deadlines) and stop work whose caller has already left.
:::

## When not to use them

Do not add a breaker around something that cannot fail on its own, such as an in-process function. Do not retry writes without an idempotency key. Do not retry at every layer: pick one. Do not make idempotency keys for operations that are already idempotent by nature (a PUT that sets a value). And do not set a timeout shorter than the dependency's normal slow case, or you will time out healthy calls and retry them, adding the load you were trying to avoid.

:::exercise How many calls can one tap make?
A tap on Pay goes phone → API → payments service → PayCo. The phone tries up to 2 times, the API up to 3 times, and the payments service up to 3 times. How many calls can reach PayCo in the worst case? What would you change?
--- hint
Each try at one layer starts a full set of tries at the next layer.
--- answer
2 × 3 × 3 = **18** calls to PayCo from one tap, all in the middle of an outage. Change it so only one layer retries: keep the phone's retry (with the same idempotency key) and the payments service's retry with jittered backoff and a retry budget, and make the API not retry at all. Worst case becomes 2 × 1 × 3 = 6, and with a budget almost none of those extra calls happen when PayCo is sick, because the budget runs out after a few seconds.
:::

:::exercise Write a retry budget
Finish `RetryBudget`. `request()` records a first attempt. `can_retry()` says whether one more retry is allowed, and counts it if so. Retries are allowed while the total number of retries, including this one, is at most `ratio` times the number of requests, but always at least `min_retries` in total, so a quiet service can still retry a little.
--- starter python
```python
class RetryBudget:
    def __init__(self, ratio: float = 0.1, min_retries: int = 3):
        ...   # your code

    def request(self) -> None:
        ...   # your code

    def can_retry(self) -> bool:
        ...   # your code
```
--- examples
```python
def test_quiet_service_gets_the_minimum():
    """With no requests yet, exactly min_retries retries are allowed"""
    b = RetryBudget(ratio=0.1, min_retries=3)
    assert [b.can_retry() for _ in range(4)] == [True, True, True, False]
```
--- tests
```python
def test_budget_grows_with_requests():
    """After 100 requests, 10% allows 10 retries in total"""
    b = RetryBudget(ratio=0.1, min_retries=3)
    for _ in range(100):
        b.request()
    allowed = sum(b.can_retry() for _ in range(20))
    assert allowed == 10

def test_refused_retries_are_not_counted():
    """A refused retry does not use up budget"""
    b = RetryBudget(ratio=0.5, min_retries=0)
    b.request(); b.request()
    assert b.can_retry() is True
    assert b.can_retry() is False
    b.request(); b.request()
    assert b.can_retry() is True

def test_minimum_holds_after_a_few_requests():
    """With 5 requests, 10% is 0.5, so the minimum of 3 still applies"""
    b = RetryBudget(ratio=0.1, min_retries=3)
    for _ in range(5):
        b.request()
    assert sum(b.can_retry() for _ in range(5)) == 3
```
--- answer
```python
class RetryBudget:
    def __init__(self, ratio: float = 0.1, min_retries: int = 3):
        self.ratio, self.min_retries = ratio, min_retries
        self.requests = 0
        self.retries = 0

    def request(self) -> None:
        self.requests += 1

    def can_retry(self) -> bool:
        limit = max(self.min_retries, self.ratio * self.requests)
        if self.retries + 1 > limit:
            return False
        self.retries += 1
        return True

budget = RetryBudget()
assert [budget.can_retry() for _ in range(4)] == [True, True, True, False]
```

Real budgets count over a sliding window (say the last 10 seconds) rather than forever, so an old busy hour does not pay for retries during today's outage. The windowed counters from last week's rate limiting lesson fit exactly.
:::

## Your design toolbox

Added in this lesson:

- Every network call has three outcomes: worked, failed, unknown. Design for unknown.
- Every call gets a timeout, set a little above the dependency's normal slow case.
- Retry only brief failures, at one layer, with exponential backoff, full jitter and a retry budget.
- Make writes safe to retry with an idempotency key: claimed by a unique constraint, response stored and replayed, passed on to providers.
- Fail fast with a circuit breaker; keep a sick dependency in its own bulkhead; reconcile money nightly.

## Interview notes

### What to say in two minutes

"Every service-to-service call has a timeout a little above the dependency's p99, and a bulkhead: payments get their own bounded pool so a slow provider cannot starve the rest. Retries happen at one layer only, on timeouts, connection errors, 503 and 429, with exponential backoff, full jitter and a retry budget of about 10%. Writes such as payments carry a client-generated idempotency key; the server claims it with a unique constraint, stores the response, and replays it to repeats, returns 409 while the first is in flight and 422 if the key is reused with a different body. The key is passed to the payment provider too. A circuit breaker per dependency opens after a run of failures, fails fast with a fallback, and lets one trial call through after a cool-off. A nightly reconciliation job catches anything still unknown."

### Trade-offs to name

| Choice | Buys | Costs |
|---|---|---|
| Short timeout | Threads freed fast; fast failure | Healthy-but-slow calls fail; more retries |
| Long timeout | Fewer false failures | One slow dependency can exhaust threads |
| Retries | Hide brief blips from users | Extra load; duplicate writes without idempotency |
| Full jitter | Spreads retries; no synchronized waves | Some retries wait longer than needed |
| Idempotency key table | Exactly-once effect for retried writes | A write per request, storage, expiry and cleanup jobs |
| Circuit breaker | Fails fast; gives the dependency room to recover | Brief delay after recovery; needs a fallback answer |
| Bulkhead | One sick dependency cannot starve others | Pools must be sized; idle capacity in each |

### Follow-ups interviewers ask

- **"The response to a payment was lost. What does the client do?"** Retry with the same idempotency key; the server replays the stored result.
- **"Two identical requests arrive at the same moment on two servers."** The unique constraint on (customer, key) in the shared database lets exactly one insert win; the other gets 409 and retries.
- **"How long do you keep idempotency keys?"** Longer than the longest retry window, typically 24 hours, then a TTL or cleanup job.
- **"What is the fallback when the breaker is open?"** For payments, an honest message and another method (UPI, cash on delivery); for reads, a cached or default answer; for non-urgent work, accept it into a queue for later.
- **"Exactly-once delivery?"** Not over a network. What you build is at-least-once delivery plus idempotent processing, which gives an exactly-once **effect**.

### The staff-level edge

- Retry amplification is multiplicative across layers; most large outages that "should have recovered" were kept down by retries. Budgets and a single retrying layer are the fix.
- Propagate deadlines, not just timeouts, so deep calls stop when the caller has given up.
- Load shedding complements breakers: the overloaded service itself rejects early (429 or 503) based on queue length, so callers' breakers see clean, fast failures instead of slow ones.
- Idempotency is end to end: the key must flow from the app, through your services, to the outside provider; any hop that drops it reopens the double charge.
