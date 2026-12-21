---
id: hld-request-path-tour
title: "One Thali order, end to end: the request-path tour"
track: hld
kind: chapter
minutes: 45
summary: "For short plans. Follow one food order from the phone to the database and back, one layer at a time: transport, gateway and rate limits, stateless services with timeouts, retries and idempotency keys, then storage and the consistency question. The layers your plan has full lessons for get one line; the others get their key idea and the sentence to say in a design round."
sources:
  - { title: "Alex Xu, System Design Interview, Volume 1 (2020), chapter 1: Scale from zero to millions of users" }
  - { title: "Martin Kleppmann, Designing Data-Intensive Applications (O'Reilly, 2017), chapters 1, 5 and 9" }
  - { title: "Stripe docs, Idempotent requests", url: "https://docs.stripe.com/api/idempotent_requests" }
  - { title: "AWS Architecture Blog, Exponential backoff and jitter", url: "https://aws.amazon.com/blogs/architecture/exponential-backoff-and-jitter/" }
  - { title: "MDN, Server-sent events", url: "https://developer.mozilla.org/en-US/docs/Web/API/Server-sent_events" }
  - { title: "Daniel Abadi, Consistency tradeoffs in modern distributed database system design (IEEE Computer, 2012)", url: "https://cs.umd.edu/~abadi/papers/abadi-pacelc.pdf" }
  - { title: "Traffic figures for Thali are planning assumptions for a made-up app, not measurements" }
lastVerified: 2026-12-21
---

## Before you start

Your plan is short, so it keeps the HLD lessons that carry the most designs: how to run a design round, the numbers, DNS and CDN, load balancing, caching, SQL, replication, sharding and queues. This page is the thread that ties them together. It follows **one order** through Thali, the food delivery app the HLD lessons use, and stops at every layer. Where your plan has a full lesson, you get one line and a pointer. Where it doesn't, you get the key idea and the sentence to say.

Every design question in an interview is this same path with a different bottleneck. If you can walk it out loud, you can always make progress.

## The order

Priya opens Thali at 8:10 pm, picks a paneer thali, and taps **Place order**. Thali takes about 600 orders a second at dinner peak. Here is what happens to her tap.

:::think
Before reading on: list the boxes her request passes through, from her phone to the row in the database. Then mark the one you think fails first at 600 orders a second.
:::

## Layer 1: finding Thali and talking to it

**DNS and CDN** (full lesson in your plan): `api.thali.in` resolves to the nearest edge; menus and photos come from the CDN, so they never touch Thali's servers.

**Transport**: the order itself is a plain HTTPS `POST /orders`. The interesting part is what comes **after**: Priya wants to see "Restaurant accepted", "Rider picked up", "5 minutes away". Three ways to get updates from server to phone:

| Option | How it works | Use when |
|---|---|---|
| Polling | Phone asks `GET /orders/42` every few seconds | Updates are rare, or the scale is small |
| Server-sent events (SSE) | One long HTTP response; the server writes an event when something changes | Updates flow one way, server to client |
| WebSockets | A two-way connection kept open | Both sides talk often: chat, a rider sending GPS |

Order tracking is one-way, so SSE (or long polling) fits; the rider's app streaming GPS every few seconds fits WebSockets. Open connections cost memory on the server, so they live on a separate fleet of connection servers. **Say:** "Order status goes over SSE, rider location over WebSockets, and both on their own connection tier so they can scale apart from the API."

## Layer 2: the front door

**Load balancer** (full lesson in your plan): spreads requests over healthy API servers.

**API gateway**: before any business logic runs, the gateway checks who Priya is (validates her token once, so services don't each do it), and whether she is allowed this many requests. A **rate limiter** caps calls per user, per IP or per endpoint. The common algorithm is a **token bucket**: each user's bucket refills at a steady rate and every request takes a token; an empty bucket means `429 Too Many Requests`.

```python
from dataclasses import dataclass


@dataclass
class TokenBucket:
    capacity: float      # the burst a user may send at once
    rate: float          # tokens added per second
    tokens: float = -1.0
    last: float = 0.0

    def allow(self, now: float) -> bool:
        if self.tokens < 0:
            self.tokens, self.last = self.capacity, now
        self.tokens = min(self.capacity, self.tokens + (now - self.last) * self.rate)
        self.last = now
        if self.tokens >= 1:
            self.tokens -= 1
            return True
        return False


otp = TokenBucket(capacity=3, rate=1 / 60)          # 3 OTPs at once, then one a minute
assert [otp.allow(0) for _ in range(4)] == [True, True, True, False]
assert otp.allow(61)                                  # a minute later, one more
```

With many gateway servers, the counts live in Redis (an atomic `INCR` with an expiry) so every server sees the same bucket. **Say:** "The gateway authenticates once and rate-limits per user with a token bucket kept in Redis, returning 429 with a Retry-After header."

## Layer 3: the order service

The order service is **stateless**: nothing about Priya lives in its memory between requests, so any server can take any request and we can add servers at peak. The state is in the database, the cache and the queue.

The order service calls the payment provider. That call can be slow or fail, and three habits keep one slow dependency from taking Thali down:

1. **Timeouts on every call.** A call with no timeout can hold a thread forever; enough of them and the service stops answering anyone.
2. **Retries with backoff and jitter, within a budget.** Retry only errors that may pass (timeouts, 503), wait longer each time with some randomness so clients don't retry in lockstep, and stop after a few tries.
3. **Idempotency keys.** A retry after a timeout is dangerous: maybe the first charge went through and only the reply was lost. The phone sends a unique key with the order; the server remembers the result for that key and returns it again instead of charging twice.

```python
import random


def retry(call, attempts: int, base: float, sleep, rng: random.Random):
    """Try up to `attempts` times; wait base, 2*base, 4*base... with full jitter in between."""
    for n in range(attempts):
        try:
            return call()
        except TimeoutError:
            if n == attempts - 1:
                raise
            sleep(rng.uniform(0, base * 2 ** n))


class Payments:
    def __init__(self) -> None:
        self.charged: list[int] = []
        self.seen: dict[str, str] = {}      # idempotency key -> the result we gave

    def charge(self, key: str, paise: int) -> str:
        if key in self.seen:                # a retry of a request we already did
            return self.seen[key]
        self.charged.append(paise)
        self.seen[key] = f"paid-{len(self.charged)}"
        return self.seen[key]


pay = Payments()
replies_lost = iter([True, False])           # the first reply is lost after the charge happened


def place_order() -> str:
    result = pay.charge("order-42-key", 35000)
    if next(replies_lost):
        raise TimeoutError("reply lost")
    return result


waits: list[float] = []
assert retry(place_order, attempts=3, base=0.2, sleep=waits.append, rng=random.Random(7)) == "paid-1"
assert pay.charged == [35000] and len(waits) == 1   # retried once, charged once
```

When a dependency keeps failing, a **circuit breaker** stops calling it for a while and fails fast (or falls back, such as "pay on delivery"), so threads aren't spent waiting on something that is down. **Say:** "Every outbound call has a timeout; retries use exponential backoff with jitter and a budget; the order carries an idempotency key so a retried payment can't charge twice; and a circuit breaker protects us when the provider is down."

## Layer 4 and 5: cache and storage

**Cache** (full lesson in your plan): restaurant menus and "is it open" are read thousands of times per write, so they come from Redis with a TTL; the order itself is never served from a cache.

**SQL and transactions** (full lesson in your plan): the order row and its items are written in one transaction.

**How a database stores rows**, in two sentences, because interviewers ask "why this database": a **B-tree** engine (Postgres, MySQL) updates pages in place and is great at reads and range queries; an **LSM-tree** engine (Cassandra, RocksDB) appends writes to a log and merges files in the background, so it takes very high write rates at some cost to reads. Thali's orders fit Postgres; the rider GPS stream (about 50,000 points a second) fits an LSM store or a time-series database.

**Replication and sharding** (full lessons in your plan): read replicas take the "my orders" page; orders shard by `restaurant_id` or `order_id` when one primary is not enough.

## The consistency question

With replicas, a read can return old data. Two ideas let you say precisely what you are giving up:

- **CAP**: when the network splits, a replicated store must choose between answering (possibly stale) and refusing (staying correct). It only bites during a partition.
- **PACELC**: even with no partition, you trade **latency** for **consistency** on every request: wait for replicas to agree, or answer fast from one.

So choose per data, not per system. Priya's payment status must be read from the primary (consistency); the restaurant's star rating can be a few seconds stale (latency). **Say:** "Payments and order status read from the primary; ratings, menus and history can be eventually consistent from replicas or cache."

## Layer 6: after the order

**Queues** (full lesson in your plan): the order service writes the order, then publishes `order_placed`; the restaurant tablet, the rider matcher and the notification service each consume it at their own pace. A spike at 8 pm becomes a longer queue, not an outage.

:::qa
? What fails first at 600 orders a second?
Usually not the API servers, which are stateless and easy to add. It's the database primary on writes, or a slow dependency (payments) holding threads. That is why the tour puts timeouts and idempotency in layer 3 and sharding in layer 5.
? When do I mention the gateway in a design round?
When you draw the first box after the load balancer. One sentence: "auth and rate limiting at the gateway". Go deeper only if the question is about abuse (OTP, scraping) or a public API.
? Do I need to choose SSE over WebSockets out loud?
Yes, with the reason: "updates flow one way" or "both sides talk". Interviewers listen for the reason more than the choice.
? Where do I learn these layers properly?
The full lessons on real-time transport, the gateway, retries and idempotency, storage engines, and CAP and PACELC are in the Library.
:::

## Interview notes

- Walk the path out loud: client, DNS/CDN, load balancer, gateway, stateless services, cache, database, queue, workers. Then find the bottleneck.
- **Transport**: request-response for actions; SSE for one-way updates; WebSockets for two-way; connection servers as their own tier.
- **Gateway**: auth once, rate limit per user (token bucket in Redis), 429 with Retry-After.
- **Services**: stateless; timeouts on every call; retries with backoff, jitter and a budget; idempotency keys for anything that charges or creates; circuit breaker for a failing dependency.
- **Storage**: B-tree for read-heavy and range queries, LSM for write-heavy streams.
- **Consistency**: choose per data. Money and status from the primary; ratings and menus can be stale.
