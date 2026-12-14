---
id: hld-queues-streams
title: "Queues and streams, on Thali's slow checkout and a flood of order events"
track: hld
kind: chapter
format: lesson
minutes: 60
summary: "Layer 6, work that happens after the response. Why a long synchronous chain makes checkout slow and fragile, message queues (work handed out and deleted) versus logs or streams (Kafka: partitions, offsets, consumer groups, replay), ordering per key, at-least-once delivery and idempotent consumers, consumer lag and backpressure, retries and dead-letter queues. Learned by moving everything after 'order placed' off Thali's checkout path."
sources:
  - { title: "Apache Kafka documentation, Introduction and design (topics, partitions, consumer groups, offsets)", url: "https://kafka.apache.org/documentation/#design" }
  - { title: "Amazon SQS developer guide, Visibility timeout and dead-letter queues", url: "https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-visibility-timeout.html" }
  - { title: "RabbitMQ documentation, Consumer acknowledgements and publisher confirms", url: "https://www.rabbitmq.com/docs/confirms" }
  - { title: "Jay Kreps, The log: what every software engineer should know about real-time data's unifying abstraction (2013)", url: "https://engineering.linkedin.com/distributed-systems/log-what-every-software-engineer-should-know-about-real-time-datas-unifying" }
  - { title: "Martin Kleppmann, Designing Data-Intensive Applications (O'Reilly, 2017), chapter 11, Stream processing" }
  - { title: "Thali event rates, step latencies and consumer capacity are planning assumptions for a made-up app, not measurements" }
lastVerified: 2026-12-14
---

## Before you start

Up to now every piece of work happened **inside** a request: the phone waits while the API does it. This lesson starts layer 6, work that happens **after** the response. You need week 4's retries and idempotency keys (they come back here in a new place) and week 6's sharding (a stream is partitioned the same way). The next lesson, outbox and change data capture, fixes the one gap this lesson leaves open.

## The situation: checkout does too much

When a customer taps **Place order**, Thali's order service does all of this before it answers:

- save the order (40 ms)
- tell the restaurant's tablet (120 ms)
- send a push notification to the customer (150 ms)
- send an SMS receipt (400 ms, through an outside SMS provider)
- add loyalty points (60 ms)
- record the order for analytics (80 ms)

Checkout takes **850 ms** on a good day. On a bad day the SMS provider is down, the SMS call fails after its timeout, and the order service returns an error, so the customer believes the order failed, although it was saved and the restaurant is already cooking it.

Meanwhile, every order goes through about six status changes (placed, accepted, cooking, picked up, nearby, delivered), each of which must reach the customer's screen, the rider app, and analytics. At next year's dinner peak from the sharding lesson (210 orders a second), that is **about 1,260 events a second**.

:::think
Before reading on: which of the six steps must finish before Thali can honestly tell the customer "order placed"? What should happen to the others if the SMS provider is down for ten minutes?
:::

## The obvious fix, and why it hurts

"Do the slow steps in a background thread." The response is fast, but if the server restarts, every half-done background job vanishes with its memory, and nobody knows which customers missed their SMS.

"Call the steps in parallel." Faster, but still synchronous: checkout still fails when any one of them fails, and a slow SMS provider still holds checkout's threads (week 4's lesson).

"Have analytics poll the orders table every minute." It works for one consumer. With five consumers polling with five different queries, the orders database spends its time answering polls.

What these miss is a **durable hand-off**: the order service writes down "order o9 was placed" somewhere safe and returns; each other job picks it up when it can, survives restarts, and retries on failure.

## The idea, part 1: hand work over, durably

Only one step belongs on the checkout path: **save the order**. Everything else is a reaction to "order placed" and can happen a second later. Prove the cost of keeping them all on the path:

```python
steps_ms = {"save order": 40, "notify restaurant": 120, "push to customer": 150, "SMS receipt": 400,
            "loyalty points": 60, "analytics": 80}
assert sum(steps_ms.values()) == 850          # the customer waits for all of it

availability = 1.0
for _ in steps_ms:
    availability *= 0.999                     # each step works 99.9% of the time
assert round(availability, 4) == 0.994        # together: down about 9 minutes a day, not 1.4
```

A chain is as slow as its sum and as reliable as the product of its parts. Take five steps off the path and checkout takes 40 ms and fails only when the database fails.

A **message broker** is the durable hand-off. The picture: the order slip spike in a restaurant kitchen. The waiter (the order service) puts the slip on the spike and goes back to the customer at once. The cooks (the consumers) take slips when they are free. If a cook goes home sick, the slip is still on the spike.

Brokers come in two shapes, and you should name which one you mean:

| | Message queue (SQS, RabbitMQ) | Log or stream (Kafka, Kinesis, Pulsar) |
|---|---|---|
| A message is | A task for one worker | A fact appended to a log |
| After it is handled | Deleted | Kept (for days, or forever) |
| Many consumers | Compete for messages (each gets some) | Each consumer group reads **every** message, at its own pace |
| Replay | No | Yes: move the offset back and read again |
| Ordering | Usually none (FIFO queues: per group, limited throughput) | Within each partition |
| Best for | Jobs: send this SMS, resize this photo | Events many systems react to: order status changes |

Thali uses both: a Kafka topic `order-events` for status changes (read by notifications, rider assignment, loyalty, analytics, and the restaurant-keyed copy from week 6), and an SQS queue `sms-jobs` for SMS sending.

## The idea, part 2: partitions, offsets and ordering

A Kafka **topic** is split into **partitions**, each an append-only log on a few brokers (replicated, as in week 5). A producer picks the partition from a **key**. Each **consumer group** (say, "notifications") divides the partitions among its consumers, and each consumer reads its partitions in order and records its **offset**: how far it has read.

Order matters for status events: a customer must never see "delivered" then "cooking". Kafka keeps order **within a partition**, not across them. So the key decides everything. Prove it with 50 orders × 6 statuses over 8 partitions:

```python
import random

def deliver(events, partitions, key_fn, rnd):
    """Each partition is read in order; partitions interleave in any order."""
    parts = [[] for _ in range(partitions)]
    for e in events:
        parts[key_fn(e, rnd) % partitions].append(e)
    out, cursors = [], [0] * partitions
    while any(cursors[p] < len(parts[p]) for p in range(partitions)):
        p = rnd.choice([p for p in range(partitions) if cursors[p] < len(parts[p])])
        out.append(parts[p][cursors[p]])
        cursors[p] += 1
    return out

statuses = ["placed", "accepted", "cooking", "picked up", "nearby", "delivered"]
events = [(f"o{n}", i, s) for n in range(50) for i, s in enumerate(statuses)]

def in_order(out) -> bool:
    last: dict[str, int] = {}
    for order, i, _ in out:
        if i < last.get(order, -1):
            return False                       # this order went backwards
        last[order] = i
    return True

rnd = random.Random(2)
assert not in_order(deliver(events, 8, lambda e, r: r.randrange(8), rnd))    # no key: scrambled
assert in_order(deliver(events, 8, lambda e, r: int(e[0][1:]), rnd))         # key = order id: in order
```

Key by **order id**: all of one order's events land in one partition, in order, while different orders spread across partitions and are processed in parallel. The number of partitions caps the parallelism of each consumer group (a partition is read by at most one consumer in a group), so choose it for next year's peak, as with shards.

## The idea, part 3: at-least-once, so consumers must be idempotent

A consumer reads a message, does the work, then **acknowledges** it (commits its offset in Kafka, deletes it in SQS). If it crashes **after** the work but **before** the acknowledgement, the message is delivered again. That is **at-least-once** delivery, the normal setting, and it means every consumer may see duplicates.

Acknowledging **before** the work (at-most-once) avoids duplicates by losing messages on a crash instead. Neither is acceptable for "send the restaurant this order". The answer is week 4's idea in a new place: make the consumer **idempotent**. Each event carries a unique id; the consumer records the ids it has handled (in the same database transaction as its effect, when it has one) and skips repeats. "Exactly-once" in brokers' marketing means at-least-once delivery plus idempotent processing.

Step through a consumer crash and a redelivery:

```scene
event-redelivery
```

## The idea, part 4: lag, backpressure and failures

A broker lets producers and consumers run at different speeds, and the difference piles up as **consumer lag**: messages written but not yet processed. Suppose the notifications consumers handle 1,000 events a second, and dinner peak produces 1,260 a second for an hour, then 330 a second after:

```python
def backlog_by_minute(arrivals: list[int], capacity: int) -> list[int]:
    queue, out = 0, []
    for a in arrivals:
        queue = max(0, queue + a - capacity)
        out.append(queue)
    return out

peak = [75_600] * 60 + [20_000] * 60     # events per minute: 1,260/s for an hour, then 333/s
backlog = backlog_by_minute(peak, 60_000)  # the consumers handle 1,000 a second
assert backlog[59] == 936_000            # nearly a million events behind at the end of the peak
minutes_to_drain = next(i for i, b in enumerate(backlog) if i >= 60 and b == 0) - 59
assert minutes_to_drain == 24            # notifications run 15+ minutes late until 9:24
```

Nothing failed and nothing was lost, yet "your rider is nearby" arrives after the food. Lag is the number to watch on every consumer group, with an alert in **time** ("oldest unprocessed event is 30 s old"), and capacity is planned for the peak plus headroom: here at least 1,500 a second, which needs enough partitions for enough consumers.

When consumers cannot keep up for long, apply **backpressure**: slow producers down, or shed less important work (analytics can wait; restaurant notifications cannot). Separate topics or queues per priority keep a flood of analytics events from delaying a restaurant's new order.

Some messages fail every time (a malformed event, a bug). Retrying such a **poison message** forever blocks its partition. Retry a few times with backoff, then move it to a **dead-letter queue** (DLQ), alert, and carry on; a person fixes the cause and replays the DLQ.

## The change request: "show the order in the history right away"

Product notices that after placing an order, the customer's "My orders" list sometimes does not show it for a second. The history screen reads from a view that a consumer of `order-events` builds. Product asks to make the consumer faster.

:::think
Can any consumer guarantee the order shows up within 0 ms? What is the actual problem, and where is the fix?
:::

No: anything downstream of a broker is eventually consistent, so there will always be a short window. The problem is read-your-writes again (week 5): the customer's **own** new order must show. Fixes that need no faster consumer: the app adds the just-placed order to the list locally from the checkout response; or the history screen reads the customer's most recent orders from the orders database (one shard, by customer id) and older ones from the view. Async is right for everything else on that screen.

:::qa
? Kafka or a queue: how do I choose in an interview?
Many independent readers, replay, ordering per key, or high throughput of events: a log such as Kafka. One-off jobs where each message goes to one worker, with per-message retries and delays: a queue such as SQS. Naming the difference is what earns credit; many designs use both.
? How many partitions?
Enough that consumers at peak can keep up: peak events per second divided by what one consumer handles, with headroom, rounded up. Thali: 1,260 events/s at peak, a consumer handles 150/s, so at least 9; choose 24 or 32 to grow. Adding partitions later changes which partition a key maps to, so ordering breaks briefly; plan ahead.
? What is a visibility timeout?
In SQS, a received message is hidden from other workers for that long. If the worker does not delete it in time (crashed or slow), it becomes visible and is delivered again. Set it above the job's normal duration.
? Is a broker a database?
Kafka keeps data durably and can be replayed, but it does not answer queries. Consumers build the queryable views (the restaurant copy, the history view, search). Keep the source of truth in the database and treat the stream as the way changes travel.
? Do I need a broker for every background job?
For small, non-critical jobs inside one service, a jobs table in the database (polled with `SELECT ... FOR UPDATE SKIP LOCKED`) is simpler and already durable. Reach for a broker when several services react, volumes are high, or you need replay.
:::

## When not to use them

Do not make a step asynchronous if the user's answer depends on it: payment authorisation stays on the checkout path. Do not use a broker as the source of truth for data you must query. Do not assume ordering across keys, or exactly-once delivery. And do not add a broker for one producer and one consumer in the same service when a jobs table would do.

:::exercise Design the order events
List the consumers of Thali's `order-events` topic, the key, and how each consumer stays correct when an event arrives twice.
--- answer
Key: order id (keeps each order's events in order and spreads orders over partitions). Consumers, each its own consumer group:

- **Customer notifications:** records sent event ids per order with a unique constraint, so a duplicate sends nothing.
- **Restaurant tablet:** updates the order's status with `UPDATE ... WHERE status_seq < ?` so an old or repeated event changes nothing.
- **Rider assignment:** on "ready for pickup", assigns with week 5's conditional update `WHERE rider IS NULL`, so a duplicate finds the order already assigned.
- **Loyalty points:** inserts a ledger entry with `UNIQUE (order_id, kind)`.
- **Analytics:** loads into a warehouse table deduplicated by event id.
- **Restaurant-keyed copy (week 6):** upserts by order id with the event's sequence number, ignoring older ones.
:::

:::exercise Find the backlog
Finish `backlog(arrivals, capacity)`: `arrivals[i]` is the number of events produced in minute i and `capacity` is how many the consumers can process per minute. Return a list of the backlog at the end of each minute (never below zero). Then finish `late_minutes(arrivals, capacity, limit)`: the number of minutes that end with a backlog larger than `limit`.
--- starter python
```python
def backlog(arrivals: list[int], capacity: int) -> list[int]:
    ...   # your code

def late_minutes(arrivals: list[int], capacity: int, limit: int) -> int:
    ...   # your code
```
--- examples
```python
def test_backlog_builds_and_drains():
    """Extra events pile up, then drain at capacity minus arrivals"""
    assert backlog([10, 10, 2, 2], 6) == [4, 8, 4, 0]
```
--- tests
```python
def test_never_negative():
    """Spare capacity does not bank credit for later"""
    assert backlog([0, 0, 9], 5) == [0, 0, 4]

def test_empty():
    """No minutes, no backlog"""
    assert backlog([], 5) == []

def test_late_minutes_counts_only_above_the_limit():
    """Minutes ending with more than the limit count"""
    assert late_minutes([10, 10, 2, 2], 6, 4) == 1
    assert late_minutes([10, 10, 2, 2], 6, 0) == 3
```
--- answer
```python
def backlog(arrivals: list[int], capacity: int) -> list[int]:
    queue, out = 0, []
    for a in arrivals:
        queue = max(0, queue + a - capacity)
        out.append(queue)
    return out

def late_minutes(arrivals: list[int], capacity: int, limit: int) -> int:
    return sum(1 for b in backlog(arrivals, capacity) if b > limit)

assert backlog([10, 10, 2, 2], 6) == [4, 8, 4, 0]
```

Divide a minute's backlog by the capacity to get how late the newest event is: 936,000 behind at 60,000 a minute is about 16 minutes late. That is the number to alert on.
:::

## Your design toolbox

Added in this lesson:

- Keep only what the answer depends on in the request; hand the rest to a durable broker.
- Queues hand out jobs; logs keep facts that many consumer groups read and can replay.
- Order exists only within a partition: key by the entity whose events must stay in order.
- Delivery is at-least-once: every consumer is idempotent by event id.
- Watch consumer lag in seconds, plan capacity for peak, retry with backoff, then dead-letter.

## Interview notes

### What to say in two minutes

"Checkout only saves the order and authorises payment; everything else reacts to an `OrderPlaced` event. Status changes go to a Kafka topic keyed by order id, so each order's events stay in order while orders spread over partitions sized for peak; notifications, restaurant updates, rider assignment, loyalty and analytics are separate consumer groups reading at their own pace, with replay when we fix a bug. One-off jobs like SMS go through SQS with a visibility timeout, retries with backoff and a dead-letter queue. Delivery is at-least-once, so every consumer is idempotent by event id. I alert on consumer lag in seconds, and size partitions and consumers for peak plus headroom."

### Trade-offs to name

| Choice | Buys | Costs |
|---|---|---|
| Synchronous chain | Simple; caller knows everything happened | Slow; fails if any step fails |
| Queue | Per-job retries, delays, simple workers | No replay; one consumer per message |
| Log / stream | Many readers, replay, ordering per key | Partition planning; consumers track offsets |
| At-least-once + idempotency | Nothing lost | Dedup logic and storage in every consumer |
| More partitions | More parallelism | More overhead; changing count reshuffles keys |

### Follow-ups interviewers ask

- **"How do you guarantee ordering?"** Per key, by partitioning on the key and one consumer per partition; nothing global.
- **"A consumer is down for an hour."** Messages wait in the log (retention longer than any outage); it resumes from its offset and catches up; watch lag.
- **"Exactly once?"** At-least-once delivery plus idempotent processing, or transactional processing inside Kafka for Kafka-to-Kafka pipelines.
- **"How do you write to the database and publish the event reliably?"** The outbox pattern: the next lesson.

### The staff-level edge

- Most production incidents with streams are lag and poison messages, not lost data; build the DLQ and the lag alert first.
- Schema evolution of events matters: use a schema registry and only backward-compatible changes, because old events are replayed by new code.
- Per-key ordering plus a hot key means one slow partition; the hot-key fixes from week 6 apply here too.
