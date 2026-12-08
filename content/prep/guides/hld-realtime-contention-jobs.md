---
id: hld-realtime-contention-jobs
title: "Patterns: real-time updates, contention, long-running jobs"
track: hld
kind: chapter
minutes: 90
summary: "Three more recurring moves. Real-time: polling, long polling, server-sent events and WebSockets, and how servers find each other's connections. Contention: many users on one thing (seats, stock, a counter) with locks, optimistic versions, queues and reservations. Long-running jobs: accept fast, run in workers, report progress, retry safely."
sources:
  - { title: "RFC 6455, The WebSocket Protocol", url: "https://www.rfc-editor.org/rfc/rfc6455" }
  - { title: "WHATWG HTML Living Standard, server-sent events", url: "https://html.spec.whatwg.org/multipage/server-sent-events.html" }
  - { title: "PostgreSQL docs, explicit locking and SELECT ... FOR UPDATE SKIP LOCKED", url: "https://www.postgresql.org/docs/current/sql-select.html#SQL-FOR-UPDATE-SHARE" }
  - { title: "Martin Kleppmann, Designing Data-Intensive Applications (O'Reilly, 2017), chapter 7: transactions, lost updates and write skew" }
lastVerified: 2026-12-08
---

## Why this comes up

After reads and writes (last week), these three are the patterns that most designs need: "how does the screen update without refreshing" (chat, live scores, ride tracking, collaborative docs), "what happens when ten thousand people want the same thing" (ticket drops, flash sales, inventory), and "this takes minutes, what does the API do" (video processing, reports, exports). Each has a short ladder of options.

## Real-time updates: the ladder

| Option | How | Use when | Cost |
|---|---|---|---|
| Short polling | Client asks every N seconds | Updates are rare and a few seconds late is fine | Wasted requests; latency up to N |
| Long polling | Server holds the request until there is news or a timeout | Moderate rates, simple infrastructure, works everywhere | A held request per client, reconnect per message |
| Server-sent events (SSE) | One long HTTP response streaming events, server to client only | Feeds, notifications, live scores, progress bars | One-way; client sends with normal requests |
| WebSocket | A full two-way connection | Chat, games, collaborative editing | Stateful servers, sticky connections, custom protocol |

Start at the cheapest option that meets the freshness need; say why you moved up.

**The real problem is fan-out between servers.** A user's connection lives on one of hundreds of gateway servers. When an event happens elsewhere, something must find that gateway. Keep a map from user (or topic) to gateway in Redis, and have each gateway subscribe to a channel of its own (or to the topics its users watch) on a pub-sub bus. On reconnect, clients send the last event id they saw and catch up from a store, so a dropped connection loses nothing.

```python
from collections import defaultdict

class Bus:
    """Gateways subscribe to topics; publishers do not know where users are connected."""

    def __init__(self) -> None:
        self.subs: dict[str, set[str]] = defaultdict(set)          # topic -> gateways
        self.inbox: dict[str, list[tuple[str, int, str]]] = defaultdict(list)
        self.log: dict[str, list[tuple[int, str]]] = defaultdict(list)

    def subscribe(self, gateway: str, topic: str) -> None:
        self.subs[topic].add(gateway)

    def publish(self, topic: str, event: str) -> int:
        seq = len(self.log[topic]) + 1
        self.log[topic].append((seq, event))                       # stored first, so catch-up works
        for gw in self.subs[topic]:
            self.inbox[gw].append((topic, seq, event))
        return seq

    def catch_up(self, topic: str, last_seen: int) -> list[tuple[int, str]]:
        return [e for e in self.log[topic] if e[0] > last_seen]

bus = Bus()
bus.subscribe("gw-1", "match:42")
bus.subscribe("gw-7", "match:42")
bus.publish("match:42", "goal 1-0")
assert [m[2] for m in bus.inbox["gw-1"]] == ["goal 1-0"] == [m[2] for m in bus.inbox["gw-7"]]
bus.publish("match:42", "goal 2-0")                                # a phone was offline for this one
assert bus.catch_up("match:42", last_seen=1) == [(2, "goal 2-0")]
```

## Contention: many users, one thing

Name the shared thing and the invariant first: "a seat is sold once", "stock never goes below zero", "a coupon is used at most 1,000 times". Then pick a tool.

| Tool | How | Good for | Watch out |
|---|---|---|---|
| Pessimistic lock | `SELECT ... FOR UPDATE`, then update, commit | Short transactions with real conflict | Lock waits under heavy contention; keep it short |
| Conditional update | `UPDATE stock SET n = n - 1 WHERE id = ? AND n > 0`, check rows changed | Counters and single-row invariants | One row is still a hot spot |
| Optimistic concurrency | Read with a version; `UPDATE ... WHERE version = v`; retry if 0 rows | Low conflict, long user think time | Many retries when conflict is high |
| Reservation with expiry | Hold the item for N minutes, then confirm or release | Checkout flows (week 7's seat holds) | Expiry jobs, abandoned holds |
| Serialise through a queue | Put all requests for the item in one partition; one consumer decides | Flash sales, ticket drops | Users wait for an answer; need a waiting room |
| Split the hot item | 1,000 units as 10 buckets of 100, each a separate row | Very hot counters | Uneven buckets; rebalancing near zero |

```python
from dataclasses import dataclass

@dataclass
class Row:
    stock: int
    version: int = 0

def buy_optimistic(row: Row, read_version: int, read_stock: int) -> bool:
    """UPDATE ... SET stock = stock - 1, version = version + 1 WHERE version = :read_version"""
    if row.version != read_version or read_stock <= 0:
        return False                               # someone changed it since we read: retry or give up
    row.stock, row.version = row.stock - 1, row.version + 1
    return True

def buy_conditional(row: Row) -> bool:
    """UPDATE ... SET stock = stock - 1 WHERE stock > 0"""
    if row.stock > 0:
        row.stock -= 1
        return True
    return False

r = Row(stock=1)
v, s = r.version, r.stock                          # two buyers read the same row
v2, s2 = r.version, r.stock
assert buy_optimistic(r, v, s) is True
assert buy_optimistic(r, v2, s2) is False          # the second sees the version moved: no oversell
assert r.stock == 0

r = Row(stock=3)
assert [buy_conditional(r) for _ in range(5)] == [True, True, True, False, False]
```

**The flash-sale shape:** a virtual waiting room in front (admit users at the rate the system can take), stock decremented atomically in Redis (a Lua script or `DECR` checked against zero) so the database is not the hot spot, a reservation with a short expiry for each winner, and the order written to the database asynchronously. Say what happens to users who lose: an immediate "sold out", not a timeout.

## Long-running jobs

Anything over a second or two should not hold an HTTP request open.

- **Accept fast:** `POST /exports` writes a job row (status queued) and a message to a queue, returns `202 { job_id }`.
- **Run in workers:** workers take jobs from the queue, update status and progress (`running 40%`), write the result to object storage.
- **Report back:** the client polls `GET /exports/{id}`, or gets an SSE or push event, or a webhook for server-to-server callers.
- **Retry safely:** jobs are retried after a worker crash, so each step must be idempotent (write output to a path named by job id; check "already done" first). A visibility timeout (or lease) returns a job to the queue if its worker stops heart-beating.
- **Big jobs:** split into chunks (a fan-out of tasks, then a final step that gathers them), so one failure retries a chunk, not everything. Workflow engines (Temporal, Step Functions, Airflow) exist for multi-step jobs with waits; name one when the steps get long.
- **Database as the queue:** for modest rates, `SELECT ... FOR UPDATE SKIP LOCKED LIMIT 1` lets many workers take different jobs from a table without blocking each other.

## How to use this in a design round

- Real-time: state the freshness need, pick the cheapest transport that meets it, and explain how an event reaches the right connection and how a reconnect catches up.
- Contention: name the invariant and the hot thing, choose a tool from the table, and say what the losers see.
- Long jobs: 202 plus a job id, queue and workers, progress, idempotent retries.

## Check yourself

- When would you choose SSE over WebSockets?
- Two buyers read stock = 1 at the same time. Show how optimistic concurrency stops an oversell.
- 2 million people want 50,000 concert tickets at 10:00. What sits in front of the booking service, and where is stock decremented?
- A report export takes 4 minutes. Sketch the API and what happens if the worker dies at minute 3.
