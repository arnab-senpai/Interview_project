---
id: hld-distributed-locks
title: "Distributed locks and fencing, on Thali's rider payouts paid twice"
track: hld
kind: chapter
format: lesson
minutes: 45
summary: "Layer 7, making sure only one worker does a job at a time across many machines. Why a lock in one process means nothing to the others, leases with time limits, why a lease alone cannot stop two holders (pauses and clocks), fencing tokens checked by the store, lock services built on consensus (etcd, ZooKeeper) versus a single Redis key, and the better first answers: constraints, conditional updates and single-partition ownership. Learned on the night Thali paid some riders twice."
sources:
  - { title: "Martin Kleppmann, How to do distributed locking (2016)", url: "https://martin.kleppmann.com/2016/02/08/how-to-do-distributed-locking.html" }
  - { title: "Redis documentation, Distributed locks with Redis", url: "https://redis.io/docs/latest/develop/use/patterns/distributed-locks/" }
  - { title: "etcd documentation, Leases and the concurrency API (lock, election)", url: "https://etcd.io/docs/v3.5/dev-guide/interacting_v3/" }
  - { title: "Mike Burrows, The Chubby lock service for loosely-coupled distributed systems (OSDI 2006)", url: "https://research.google/pubs/the-chubby-lock-service-for-loosely-coupled-distributed-systems/" }
  - { title: "Martin Kleppmann, Designing Data-Intensive Applications (O'Reilly, 2017), chapter 8, The truth is defined by the majority (fencing tokens)" }
  - { title: "Thali payout amounts, timings and pauses are planning assumptions for a made-up app, not measurements" }
lastVerified: 2026-12-22
---

## Before you start

This is an optional chapter. The SQL lesson fixed races inside one database with constraints and conditional updates, and replication's failover used epochs to stop an old leader. This lesson is about jobs that must run **once at a time** across many machines when the protected thing is not a single row: a nightly payout run, a cron job, a leader among workers. You need week 5's replication lesson (epochs, consensus) and week 4's timeouts.

## The situation: payouts paid twice

Every night at 2 am Thali pays riders their earnings for the day: a job reads each rider's unpaid earnings and calls the bank's payout API. The job runs on 3 worker machines for safety, so first it takes a lock in Redis:

```text
SET payout-lock worker-a NX PX 30000     # only if nobody holds it; expires after 30 s
```

On Tuesday, worker A takes the lock, starts paying, and freezes for **40 seconds** in a long garbage-collection pause (the machine was also swapping). At 30 seconds the lock expires. Worker B takes it and pays from where the records say A stopped. At 40 seconds A wakes up, still believing it holds the lock, and carries on paying the riders B has just paid. **212 riders are paid twice**, ₹1.6 lakh in total, and recovering it from riders is slow and unpleasant.

:::think
Before reading on: A's code checked that it held the lock before starting. Where in time did the check stop being true, and how could A have known? Could any check **inside A** have prevented this?
:::

## The obvious fix, and why it hurts

"Use a longer expiry, say 10 minutes." Then a worker that really crashes blocks payouts for 10 minutes, and a 12-minute pause still breaks it. Pauses have no upper bound: garbage collection, swapping, a VM migrated live, a network partition.

"Check the lock again before each payment." A can check, see "I hold it", and freeze for 40 seconds **between** the check and the payment. Any check in A can go stale before the next line runs.

"Use a lock with no expiry." Then a crashed worker holds it forever and payouts stop until a person intervenes.

The insight: the worker cannot reliably know it still holds the lock. Only the thing being written to can refuse a stale writer.

## The idea, part 1: leases

A lock across machines must expire, or a crashed holder blocks everyone forever. A lock with an expiry is a **lease**: "you may act until 2:00:30; renew before then". The holder renews it while working (every 10 s for a 30 s lease) and the lease returns to the pool if the holder dies.

The picture: a hotel room key card that stops working at checkout time. The hotel can safely give the room to the next guest after checkout, even if the first guest has not returned the card, because the card no longer opens the door. Note what makes this safe: **the door checks the card**, not the guest's own sense of time.

A lease alone is not enough, because the holder's sense of time is the weak point. Replay Tuesday:

```python
class LockService:
    """A lease with a token that only ever grows (like etcd revisions or ZooKeeper zxids)."""
    def __init__(self):
        self.holder, self.expires, self.token = None, 0.0, 0

    def acquire(self, who: str, now: float, ttl: float) -> int | None:
        if self.holder is not None and now < self.expires and self.holder != who:
            return None                              # someone else holds a live lease
        self.holder, self.expires = who, now + ttl
        self.token += 1                              # every grant gets a bigger number
        return self.token

class Payouts:
    """The store being protected. fenced=True refuses writes carrying an older token."""
    def __init__(self, fenced: bool):
        self.fenced, self.highest, self.paid = fenced, 0, []

    def pay(self, token: int, rider: str, amount: int) -> bool:
        if self.fenced and token < self.highest:
            return False                             # a newer holder has written: refuse
        self.highest = max(self.highest, token)
        self.paid.append((rider, amount))
        return True

def tuesday(fenced: bool) -> list:
    lock, store = LockService(), Payouts(fenced)
    t1 = lock.acquire("worker-a", now=0.0, ttl=30.0)       # A takes the lease for 30 s
    store.pay(t1, "r1", 900)                               # A pays r1, then pauses for 40 s
    t2 = lock.acquire("worker-b", now=31.0, ttl=30.0)      # the lease expired: B takes it
    assert (t1, t2) == (1, 2)
    store.pay(t2, "r2", 750)                               # B pays r2
    store.pay(t1, "r2", 750)                               # A wakes at 40 s and pays r2 again
    return store.paid

assert tuesday(fenced=False) == [("r1", 900), ("r2", 750), ("r2", 750)]   # r2 paid twice
assert tuesday(fenced=True) == [("r1", 900), ("r2", 750)]                 # A's late write refused
```

## The idea, part 2: fencing tokens

That `fenced=True` is the fix. Every time the lock service grants the lock, it hands out a **fencing token**, a number that only grows. The holder sends its token with every write, and the **store** remembers the highest token it has seen and refuses writes with a smaller one. A paused worker wakes up with token 1; the store has seen token 2; the write is refused, whatever the worker believes.

Step through Tuesday with fencing:

```scene
lock-pause
```

Three practical points:

- **The store must check the token.** For your own database, that is a conditional update: `UPDATE payout_runs SET ... WHERE id = ? AND token <= ?`, or a `fence` column compared in the same statement. For an outside API that cannot check tokens (the bank), fencing must happen in your own records **before** the call, together with an idempotency key on the call (week 4), so a repeat is harmless at the bank too.
- **The token must come from something that cannot go backwards.** etcd's revision numbers and ZooKeeper's transaction ids are built for this. A timestamp from the worker's clock is not.
- **Fencing is the same idea as failover epochs** from the replication lesson: a newer generation makes the older one's writes invalid.

## The idea, part 3: where the lock lives

**A single Redis key** (`SET key value NX PX ttl`) is fast and simple. It is fine when the lock is an **efficiency** measure (avoid two workers doing the same harmless work twice). It is not enough for **correctness**: if the Redis primary fails over before replicating the key, two clients can hold the "same" lock, and Redis gives no fencing token by itself. (Redlock, which uses several Redis nodes, still depends on clocks and pauses behaving, so it does not remove the need for fencing.)

**A consensus-based lock service** (etcd, ZooKeeper, Consul) stores locks on a majority of nodes (week 5's Raft), so a failover never forgets a lock, and it gives you a growing number to use as the fencing token. Use it when two holders would cause damage.

Before reaching for either, ask whether you need a lock at all:

- **A constraint does it.** `UNIQUE (rider, payout_date)` on the payouts table makes "paid twice" impossible however many workers run; each worker inserts the payout row first and only calls the bank if the insert succeeded. A worker can crash between the insert and the call, so the row starts as `pending`, and a recovery job retries old pending rows **with the same idempotency key**. Without that job, the rider is never paid twice, but might never be paid at all.
- **A conditional update does it.** Claim each rider's payout with `UPDATE earnings SET state = 'paying', worker = ? WHERE rider = ? AND state = 'unpaid'`, one row at a time. Rows stuck in `paying` need the same recovery job.
- **Ownership does it.** Give each worker its own partition of riders (by hash, or by Kafka partition assignment from week 7); no two workers ever touch the same rider.

## The change request: one leader for rider assignment

The rider-assignment job for each city should run on exactly one worker at a time (two would assign two riders to one order). The team proposes a Redis lock per city.

:::think
How bad is it if two workers briefly both think they lead Mumbai? Which tool from part 3 makes that harmless, so the lock only has to be "usually right"?
:::

Two leaders would each try to assign riders to the same orders. If the assignment is week 5's conditional update (`UPDATE orders SET rider = ? WHERE id = ? AND rider IS NULL`), the second leader's writes simply change zero rows: the overlap costs a little wasted work, not wrong assignments. Then a simple lease (Redis, or better, etcd leader election) is enough for efficiency, and correctness lives in the database. Design so that the lock is an optimisation and the data protects itself.

:::qa
? What is leader election?
The same thing as a lock held for a long time: one node holds a lease named "leader" and renews it; when it stops renewing, another takes over. Kubernetes uses leases for its controllers; etcd and ZooKeeper offer election recipes. Fencing applies exactly the same way.
? How long should a lease be?
Long enough that normal renewals never miss it (a few times the renewal interval), short enough that a crashed holder is replaced quickly: 10 to 30 seconds is common. Its length does not make it safe; fencing does.
? Can I use the database as the lock service?
Yes, often the best choice: a row with a holder and an expiry, taken with a conditional update, and the row's version as the fencing token, checked by writes to the same database. PostgreSQL's advisory locks work for a single database too, but they end when the session ends, so watch connection poolers.
? Do I need a lock for a cron job on several machines?
Usually a lease or a scheduler that runs it once (Kubernetes CronJob with `concurrencyPolicy: Forbid`), plus making the job idempotent so an accidental second run does no harm.
:::

## When not to use them

Do not use a distributed lock where a unique constraint, a conditional update or partition ownership can do the job. Do not trust a lock without fencing for anything that moves money or must not happen twice. Do not hold a lock across long work without renewing it, or across calls to outside systems without an idempotency key.

:::exercise Lock or no lock?
For each, say whether you need a distributed lock, and if not, what you use. (a) Rebuild the search index every hour; doing it twice wastes CPU but is harmless. (b) Give each new order a rider. (c) Apply a database schema migration during a deploy that starts 12 servers at once. (d) Send each restaurant its weekly invoice email.
--- answer
(a) A simple lease for efficiency (Redis or the scheduler's "only one at a time"); no fencing needed because a second run is harmless.
(b) No lock: a conditional update `WHERE rider IS NULL` per order, or partition ownership by city.
(c) A lock with the migration tool's own table (most migration tools take a database lock or advisory lock), because two concurrent migrations can corrupt the schema; the database is the fence.
(d) No lock: a row per (restaurant, week) with a unique constraint, inserted before sending, plus an idempotency key on the email provider call.
:::

:::exercise Write a lease with fencing tokens
Finish `Lease`. `acquire(who, now, ttl)` grants the lease if it is free, expired, or already held by `who`, and returns a token; a **new** grant (to a different holder, or after expiry) gets the next token (1, 2, 3, ...), while the current holder re-acquiring before expiry keeps its token and extends the expiry. It returns `None` if someone else holds a live lease. `release(who, token)` frees the lease only if `who` holds it with that token. Then finish `FencedStore.write(token, value)`: refuse (return `False`) if `token` is lower than the highest token seen, otherwise store `value` and return `True`.
--- starter python
```python
class Lease:
    def __init__(self):
        ...   # your code

    def acquire(self, who: str, now: float, ttl: float):
        ...   # your code

    def release(self, who: str, token: int) -> None:
        ...   # your code

class FencedStore:
    def __init__(self):
        ...   # your code

    def write(self, token: int, value) -> bool:
        ...   # your code
```
--- examples
```python
def test_second_worker_waits_for_expiry():
    """A live lease blocks others; after expiry the next holder gets a bigger token"""
    lease = Lease()
    assert lease.acquire("a", 0.0, 30.0) == 1
    assert lease.acquire("b", 10.0, 30.0) is None
    assert lease.acquire("b", 31.0, 30.0) == 2
```
--- tests
```python
def test_holder_renews_without_a_new_token():
    """Re-acquiring before expiry keeps the token and extends the lease"""
    lease = Lease()
    assert lease.acquire("a", 0.0, 30.0) == 1
    assert lease.acquire("a", 20.0, 30.0) == 1
    assert lease.acquire("b", 45.0, 30.0) is None      # extended to 50 s

def test_release_needs_the_right_token():
    """Only the current holder with its token can release"""
    lease = Lease()
    t1 = lease.acquire("a", 0.0, 30.0)
    t2 = lease.acquire("b", 31.0, 30.0)
    lease.release("a", t1)                              # stale: ignored
    assert lease.acquire("c", 32.0, 30.0) is None
    lease.release("b", t2)
    assert lease.acquire("c", 33.0, 30.0) == 3

def test_store_refuses_older_tokens():
    """Writes with a token below the highest seen are refused"""
    store = FencedStore()
    assert store.write(2, "b") is True
    assert store.write(1, "a late") is False
    assert store.write(2, "b again") is True
    assert store.write(3, "c") is True
```
--- answer
```python
class Lease:
    def __init__(self):
        self.holder, self.expires, self.token = None, 0.0, 0

    def acquire(self, who: str, now: float, ttl: float):
        live = self.holder is not None and now < self.expires
        if live and self.holder != who:
            return None
        if not (live and self.holder == who):
            self.token += 1                       # a new grant
            self.holder = who
        self.expires = now + ttl
        return self.token

    def release(self, who: str, token: int) -> None:
        if self.holder == who and self.token == token:
            self.holder = None

class FencedStore:
    def __init__(self):
        self.highest, self.value = 0, None

    def write(self, token: int, value) -> bool:
        if token < self.highest:
            return False
        self.highest, self.value = token, value
        return True

lease = Lease()
assert lease.acquire("a", 0.0, 30.0) == 1
```

Equal tokens are allowed because the same holder writes many times. In etcd you would use the lease's key revision as the token, and the store would compare it in a conditional update.
:::

## Your design toolbox

Added in this lesson:

- A lock across machines must be a lease that expires; a lease alone cannot stop a paused holder.
- Fencing tokens grow with every grant; the store refuses older tokens, so stale holders cannot write.
- Redis locks are fine for efficiency; use a consensus store (etcd, ZooKeeper) or the database when correctness depends on it.
- First try to need no lock: unique constraints, conditional updates, partition ownership.
- Make jobs idempotent so an accidental second run is harmless.

## Interview notes

### What to say in two minutes

"First I try to avoid a lock: the payout table has `UNIQUE (rider, payout_date)` and each worker claims riders with a conditional update, so two workers cannot pay one rider twice, and the bank call carries an idempotency key. Where one worker must lead, such as rider assignment per city, I use a lease from etcd with a 15-second TTL, renewed every 5 seconds, and its revision as a fencing token; writes to our database include the token and are refused if a newer one has been seen. A lease alone isn't safe because a GC pause or network delay can outlast it; the store has to reject the stale holder. A plain Redis lock is only for efficiency, like avoiding duplicate cache rebuilds."

### Trade-offs to name

| Choice | Buys | Costs |
|---|---|---|
| Unique constraint / conditional update | Correct with no lock at all | Only for rows in one database |
| Redis SET NX PX | Fast, simple | No fencing; can be lost on failover; efficiency only |
| Consensus lock (etcd, ZooKeeper) | Survives failover; gives fencing tokens | Another system to run; slower |
| Database lease row | No new system; token from row version | Load on the database; one database only |
| Partition ownership | No contention at all | Rebalancing when workers change |

### Follow-ups interviewers ask

- **"What if the lock holder pauses past the TTL?"** Another holder gets a bigger token; the store refuses the old holder's writes.
- **"Why not Redlock?"** It still trusts timing; without fencing a paused client can act after expiry; with fencing, a single consensus store is simpler.
- **"How do you elect a leader?"** A lease in etcd or ZooKeeper (or Kubernetes Lease objects), renewed by the leader, with fencing on its writes.
- **"How do you run a cron job exactly once?"** You don't: run it at least once and make it idempotent, with a lease to avoid waste.

### The staff-level edge

- "Exactly one holder" is impossible to guarantee from inside the holder; safety must be enforced at the resource.
- Most lock incidents are expiry during pauses or failovers that forget locks; test with injected pauses (SIGSTOP a worker) before trusting a design.
- Locks that guard outside systems need idempotency on the outside call as well, since you cannot fence a third party.
