---
id: hld-outbox-cdc
title: "Outbox and change data capture, on Thali's order the restaurant never saw"
track: hld
kind: chapter
format: lesson
minutes: 45
summary: "Layer 6, keeping a database and a stream in step. Why 'save, then publish' (the dual write) loses events or invents them, the transactional outbox and its relay, change data capture from the database's own log (Debezium-style), how each keeps order and why consumers still deduplicate, the inbox on the receiving side, and using CDC to feed caches, search and the copies from earlier weeks. Learned on the night Thali saved an order that no restaurant ever heard about."
sources:
  - { title: "Chris Richardson, Pattern: Transactional outbox (microservices.io)", url: "https://microservices.io/patterns/data/transactional-outbox.html" }
  - { title: "Debezium documentation, Features and architecture (log-based change data capture)", url: "https://debezium.io/documentation/reference/stable/architecture.html" }
  - { title: "Debezium documentation, Outbox event router", url: "https://debezium.io/documentation/reference/stable/transformations/outbox-event-router.html" }
  - { title: "PostgreSQL documentation, chapter 29, Logical replication", url: "https://www.postgresql.org/docs/current/logical-replication.html" }
  - { title: "Martin Kleppmann, Designing Data-Intensive Applications (O'Reilly, 2017), chapter 11, Change data capture" }
  - { title: "Thali incident counts and timings are planning assumptions for a made-up app, not measurements" }
lastVerified: 2026-12-14
---

## Before you start

Last lesson moved everything after "order placed" onto a Kafka topic. It skipped one question: the order service writes the order to **its database** and the event to **Kafka**, two separate systems. This lesson is about writing to both without ever getting one and not the other. You need week 5's transactions and last lesson's at-least-once consumers.

## The situation: the order no restaurant saw

Thali's order service now does this:

```text
BEGIN; INSERT INTO orders ...; COMMIT;
kafka.publish("order-events", OrderPlaced(o9))
```

On Saturday at 8:10 pm a deploy restarts order servers one by one. For one order, the server stops **after** the commit and **before** the publish. The order exists, the customer sees "Order placed", and nobody tells the restaurant. The customer waits 50 minutes for food that was never cooked.

The week before, a different team tried the other order (publish first, then commit) and got the opposite bug: the database rejected an order (a constraint failed), but the event had already gone out, so a restaurant cooked a **ghost order** that did not exist.

:::think
Before reading on: can any order of these two writes be safe if the process can die between them? What would a database transaction need to cover to make this safe?
:::

## The obvious fix, and why it hurts

"Retry the publish until it works." A retry cannot help if the process that would retry is the one that died.

"Wrap both in a distributed transaction (two-phase commit across the database and Kafka)." Few brokers support it with a SQL database, it adds a coordinator that can block both systems, and it slows every order.

"Have a nightly job find orders without events." It finds them twelve hours late, after the customer has given up.

The writes are in two systems, and nothing makes two systems commit together cheaply. The trick is to stop writing to two systems.

## The idea, part 1: the dual-write problem, proved

Model each crash point:

```python
def save_then_publish(crash_between: bool) -> tuple[bool, bool]:
    """Returns (order saved, event published)."""
    saved = True                     # COMMIT the order
    if crash_between:
        return saved, False
    return saved, True               # publish to Kafka

def publish_then_save(crash_between: bool) -> tuple[bool, bool]:
    published = True                 # publish to Kafka
    if crash_between:
        return False, published
    return True, published           # COMMIT the order

assert save_then_publish(crash_between=True) == (True, False)    # a lost event: nobody cooks
assert publish_then_save(crash_between=True) == (False, True)    # a ghost event: food for no order
```

Whichever goes first, a crash between them leaves the systems disagreeing. This is the **dual-write problem**, and it is in every system that writes a database and then sends a message, an email or a webhook.

## The idea, part 2: the transactional outbox

Write the event **into the same database, in the same transaction** as the order, in an `outbox` table. Then a separate **relay** reads the outbox and publishes to Kafka. Now the only multi-system step is the relay's, and the relay can safely retry forever, because the outbox row stays until it is marked sent.

The picture: a shop that cannot phone suppliers during a sale. Each time it sells the last item, the cashier writes "reorder" on a slip in the same till roll as the sale. Every hour someone goes through the till roll and phones the suppliers. A sale without its slip is impossible: they are on the same roll.

```python
import sqlite3

db = sqlite3.connect(":memory:")
db.executescript("""
CREATE TABLE orders (id TEXT PRIMARY KEY, customer TEXT, total INTEGER);
CREATE TABLE outbox (seq INTEGER PRIMARY KEY AUTOINCREMENT, event_id TEXT UNIQUE, topic TEXT,
                     key TEXT, payload TEXT, sent INTEGER NOT NULL DEFAULT 0);
""")

def place_order(order_id: str, customer: str, total: int) -> None:
    with db:   # one transaction: both rows, or neither
        db.execute("INSERT INTO orders VALUES (?, ?, ?)", (order_id, customer, total))
        db.execute("INSERT INTO outbox (event_id, topic, key, payload) VALUES (?, 'order-events', ?, ?)",
                   (f"placed-{order_id}", order_id, f'{{"order": "{order_id}", "total": {total}}}'))

broker: list[tuple[str, str]] = []           # stands in for Kafka: (key, event id)

def relay_once(fail_after: int | None = None) -> int:
    """Publish unsent rows in order; mark each sent only after the broker has it."""
    rows = db.execute("SELECT seq, event_id, key FROM outbox WHERE sent = 0 ORDER BY seq LIMIT 100").fetchall()
    done = 0
    for seq, event_id, key in rows:
        if fail_after is not None and done == fail_after:
            raise ConnectionError("relay crashed")
        broker.append((key, event_id))
        with db:
            db.execute("UPDATE outbox SET sent = 1 WHERE seq = ?", (seq,))
        done += 1
    return done

for n in range(1, 4):
    place_order(f"o{n}", "cust_42", 300 + n)
try:
    with db:
        db.execute("INSERT INTO orders VALUES ('o4', 'cust_42', 304)")
        raise ConnectionError("server died before commit")
except ConnectionError:
    pass
assert db.execute("SELECT count(*) FROM orders").fetchone()[0] == 3
assert db.execute("SELECT count(*) FROM outbox").fetchone()[0] == 3    # no order o4, no event o4

try:
    relay_once(fail_after=2)                                            # the relay dies mid-batch
except ConnectionError:
    pass
assert [e for _, e in broker] == ["placed-o1", "placed-o2"]
assert relay_once() == 1                                                # restarted: picks up o3
assert [e for _, e in broker] == ["placed-o1", "placed-o2", "placed-o3"]
```

No crash can now produce an order without its event or an event without its order. One crash is still possible: the relay publishes, then dies **before** marking the row sent, so after a restart it publishes the same event again:

```python
place_order("o5", "cust_42", 305)
seq, event_id, key = db.execute("SELECT seq, event_id, key FROM outbox WHERE sent = 0").fetchone()
broker.append((key, event_id))              # published, then the relay dies before UPDATE
relay_once()                                # the new relay publishes it again
assert [e for _, e in broker].count("placed-o5") == 2
```

That is at-least-once again, and last lesson's idempotent consumers (deduplicating by event id) already handle it. The outbox guarantees **nothing is lost and nothing is invented**; deduplication on the other side makes repeats harmless.

Step through the Saturday deploy with the outbox:

```scene
outbox-relay
```

Practical details:

- **Ordering.** The relay publishes in `seq` order and keys by order id, so each order's events arrive in order. One relay per outbox (or one per shard of it) keeps this simple; if you run several, split rows between them by key.
- **Cleanup.** Delete or archive sent rows after a day, or the table grows forever.
- **Latency.** Polling every 100 ms adds up to 100 ms; that is usually fine. Lower it with `LISTEN/NOTIFY` in PostgreSQL, or use CDC below.

## The idea, part 3: change data capture

Every database already keeps an ordered log of every change: the write-ahead log from week 5's lessons, which replicas read. **Change data capture (CDC)** reads that log and turns each committed change into an event. Tools such as Debezium (on PostgreSQL's logical replication, MySQL's binlog, MongoDB's oplog) publish each row change to Kafka.

CDC has two common uses:

- **As the outbox relay.** Instead of polling the outbox table, Debezium reads the inserts into `outbox` from the log and publishes them. No polling delay, no `sent` column, and the database never sees an extra query.
- **Raw row changes as a feed.** Publish every change to `orders` and let consumers keep their own copies up to date: week 6's restaurant-keyed copy, a search index, cache invalidation, the analytics warehouse.

Prefer the **outbox through CDC** for events other teams depend on, and raw-table CDC for internal copies. Raw table changes expose your schema: rename a column and every consumer breaks. An outbox event is a deliberate, versioned message ("OrderPlaced v2") that you can keep stable while the table changes.

## The idea, part 4: the inbox, on the receiving side

The receiving service has the mirror problem: it must apply the event's effect **and** remember that it has handled the event, atomically. The **inbox** pattern is that memory: a table of handled event ids with a unique constraint, written in the same transaction as the effect. A duplicate fails the insert and the whole transaction is skipped. It is last lesson's "seen event ids", given its usual name.

## The change request: send a webhook to restaurant partners

Large restaurant chains want a **webhook**: Thali calls their URL whenever one of their orders changes. The first version calls the webhook inside the order transaction, "so it never gets lost".

:::think
What happens to Thali's checkout when a chain's webhook server is slow? And what happens if the transaction rolls back after the webhook has been called?
:::

Calling out inside the transaction holds locks and threads for the length of someone else's latency (week 4), and a rollback after the call means the chain heard about an order that never existed: the ghost order again. The fix is the pattern of this lesson: write a `WebhookRequested` row to the outbox in the order transaction; a webhook sender consumes those events, calls the chain's URL with retries, backoff and a per-chain circuit breaker, includes an event id so the chain can deduplicate, and moves events that fail for a day to a dead-letter queue visible on the chain's dashboard.

:::qa
? Is the outbox the same as event sourcing?
No. With an outbox, the tables are the source of truth and events are published from them. With event sourcing, the events are the source of truth and tables are built from them. The outbox is a small change to a normal service; event sourcing is a different architecture.
? Does the outbox slow down writes?
One more row in the same transaction: a small cost, far less than a network call to a broker inside the transaction.
? Can I skip the outbox if the broker is very reliable?
No. The problem is not the broker failing, it is your process stopping between two writes, which deploys do every day.
? What about Kafka transactions?
They give exactly-once processing for pipelines that read from Kafka and write to Kafka. They do not cover a SQL database write, which is what the outbox solves.
? How do I keep CDC from breaking consumers when the schema changes?
Publish outbox events with a versioned schema in a schema registry, and only make backward-compatible changes; keep raw-table CDC for internal consumers you own and can change together.
:::

## When not to use them

Skip the outbox when losing an event is harmless (a metrics counter) or when there is no second system (the reaction happens in the same database transaction). Do not expose raw-table CDC as a public contract to other teams. And do not let the outbox table grow without cleanup.

:::exercise Which tool?
For each, choose: the outbox, raw-table CDC, or neither. (a) Payments must tell the loyalty service about each successful payment. (b) Keep a search index of restaurants in step with the restaurants table. (c) Count page views per restaurant for a dashboard that can be a few per cent off. (d) Notify the rider service when an order is ready, from the order service.
--- answer
(a) Outbox: another team depends on it, so publish a deliberate `PaymentSucceeded` event in the payment transaction.
(b) Raw-table CDC: an internal copy owned by the same team; every column change should flow, and the index rebuilds from the stream.
(c) Neither: fire-and-forget metrics are fine to lose occasionally; send them straight to a metrics pipeline.
(d) Outbox: the "ready" status change and its event must never disagree, or a rider never comes.
:::

:::exercise Write the outbox relay
`rows` is the outbox: a list of dicts with keys `seq`, `event_id` and `sent`. `publish(event_id)` sends one event and may raise `ConnectionError`. Finish `relay(rows, publish)`: publish the unsent rows in increasing `seq` order; set `sent` to `True` on a row only after its publish succeeds; if a publish raises, stop at once (so later events never overtake it) and return the count published so far. Return the count when all are done.
--- starter python
```python
def relay(rows: list[dict], publish) -> int:
    ...   # your code
```
--- examples
```python
def test_publishes_unsent_in_seq_order():
    """Unsent rows go out in seq order and are marked sent"""
    rows = [{"seq": 2, "event_id": "b", "sent": False}, {"seq": 1, "event_id": "a", "sent": False},
            {"seq": 3, "event_id": "c", "sent": True}]
    out = []
    assert relay(rows, out.append) == 2
    assert out == ["a", "b"] and all(r["sent"] for r in rows)
```
--- tests
```python
def test_stops_at_the_first_failure():
    """A failed publish stops the batch and leaves that row and later rows unsent"""
    rows = [{"seq": i, "event_id": f"e{i}", "sent": False} for i in range(1, 5)]
    out = []
    def flaky(event_id):
        if event_id == "e3":
            raise ConnectionError("broker away")
        out.append(event_id)
    assert relay(rows, flaky) == 2
    assert out == ["e1", "e2"]
    assert [r["sent"] for r in rows] == [True, True, False, False]

def test_next_run_resumes_where_it_stopped():
    """A later run publishes the rest, in order"""
    rows = [{"seq": 1, "event_id": "e1", "sent": True}, {"seq": 2, "event_id": "e2", "sent": False}]
    out = []
    assert relay(rows, out.append) == 1 and out == ["e2"]

def test_nothing_to_do():
    """With nothing unsent, nothing is published"""
    assert relay([{"seq": 1, "event_id": "e1", "sent": True}], lambda e: 1 / 0) == 0
```
--- answer
```python
def relay(rows: list[dict], publish) -> int:
    count = 0
    for row in sorted((r for r in rows if not r["sent"]), key=lambda r: r["seq"]):
        try:
            publish(row["event_id"])
        except ConnectionError:
            return count               # stop: later events must not overtake this one
        row["sent"] = True             # only after the broker has it
        count += 1
    return count

pending = [{"seq": 1, "event_id": "a", "sent": False}]
assert relay(pending, lambda e: None) == 1 and pending[0]["sent"]
```

Marking before publishing would turn a crash into a lost event; marking after turns it into a duplicate, which consumers already handle. That one choice is the whole pattern.
:::

## Your design toolbox

Added in this lesson:

- "Save, then publish" can lose events; "publish, then save" can invent them: never dual-write.
- Write the event to an outbox table in the same transaction; a relay publishes it and marks it sent after.
- CDC reads the database's log: use it as the outbox relay, and for internal copies such as search and caches.
- The receiving side keeps an inbox of handled event ids, written with the effect.
- Publish deliberate, versioned events to other teams; keep raw-table CDC internal.

## Interview notes

### What to say in two minutes

"The order service never writes to the database and Kafka separately, because a crash between them loses or invents events. It inserts the order and an `OrderPlaced` row into an outbox table in one transaction. Debezium reads the outbox inserts from PostgreSQL's write-ahead log and publishes them to Kafka keyed by order id, so events are in order per order and none is lost; a crash can only repeat one, so consumers keep an inbox of handled event ids in the same transaction as their effect. Internal copies such as the restaurant-keyed orders view, the search index and cache invalidation come from CDC on the tables themselves. Sent outbox rows are cleaned up daily."

### Trade-offs to name

| Choice | Buys | Costs |
|---|---|---|
| Dual write | Simple code | Lost or ghost events on any crash |
| Outbox + polling relay | Works anywhere, easy to reason about | Polling delay; extra queries; cleanup |
| Outbox + CDC | Low latency, no polling load | Run and monitor a CDC pipeline |
| Raw-table CDC | Every change, no code in the service | Schema becomes a contract; noisy events |
| Two-phase commit | Atomic across systems | Blocking coordinator, slow, rarely supported |

### Follow-ups interviewers ask

- **"Why not publish inside the transaction?"** The broker is not part of the transaction: a rollback after publishing sends a ghost event, and the call holds locks.
- **"How is ordering kept?"** The relay publishes in commit (log) order, keyed by entity id; consumers see each entity's events in order.
- **"What if the relay is down for an hour?"** Rows wait in the outbox; it catches up when it returns; alert on the oldest unsent row's age.
- **"How do consumers handle the duplicates?"** An inbox table of handled event ids, unique, written in the same transaction as the effect.

### The staff-level edge

- Most "the event was lost" bugs are dual writes hidden in libraries (send email after commit, call a webhook in a handler); look for them in reviews.
- CDC turns the database log into an integration surface: treat its schema and the replication slot's health (lag, disk retained by an inactive slot) as production concerns.
- Backfills and replays need the same idempotency as live traffic; design consumers for replay from day one.
