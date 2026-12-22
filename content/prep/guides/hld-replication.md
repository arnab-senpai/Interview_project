---
id: hld-replication
title: "Replication, on Thali's stale address and the night the primary died"
track: hld
kind: chapter
format: lesson
minutes: 60
summary: "Layer 5, copies of the data: why every serious database keeps more than one. Leader and followers, synchronous and asynchronous replication, replication lag and the bugs it causes (stale reads after your own write, time going backwards), failover and what it can lose, split brain and fencing, leaderless quorums (w + r > n), and where consensus fits. Learned when Thali moved reads to replicas and then lost its primary at dinner."
sources:
  - { title: "Martin Kleppmann, Designing Data-Intensive Applications (O'Reilly, 2017), chapter 5, Replication, and chapter 9, Consistency and consensus" }
  - { title: "PostgreSQL documentation, chapter 26, High availability, load balancing and replication (synchronous_commit, hot standby)", url: "https://www.postgresql.org/docs/current/high-availability.html" }
  - { title: "Amazon Aurora documentation, Replication with Aurora (replica lag)", url: "https://docs.aws.amazon.com/AmazonRDS/latest/AuroraUserGuide/Aurora.Replication.html" }
  - { title: "Giuseppe DeCandia and others, Dynamo: Amazon's highly available key-value store (SOSP 2007)", url: "https://www.allthingsdistributed.com/files/amazon-dynamo-sosp2007.pdf" }
  - { title: "Diego Ongaro and John Ousterhout, In search of an understandable consensus algorithm (Raft, USENIX ATC 2014)", url: "https://raft.github.io/raft.pdf" }
  - { title: "Thali lag, order rates and failover timings are planning assumptions for a made-up app, not measurements" }
lastVerified: 2026-12-22
---

## Before you start

You have one database that keeps the rules (transactions) and finds rows fast (indexes). It is still **one machine**. If its disk dies, Thali loses every order; if it is busy, every screen is slow. This lesson makes copies. Next week's lessons build on it: CAP and PACELC name the trade-offs you meet here, and sharding splits data that no longer fits on one machine, where each piece is itself replicated.

## The situation: two incidents in one month

**Week 1.** Following last lesson's advice, Thali sends read-heavy screens (order history, the support tool, the restaurant dashboard) to **read replicas**, copies of the primary database that serve reads. The primary's CPU drops from 85% to 40%. Two days later support hears a new complaint: "I changed my delivery address, the app said saved, I pulled down to refresh, and it showed the **old** address. So I changed it again." Some customers' food went to the old address.

**Week 3.** At 8:20 pm, during the dinner peak, the primary's machine fails. The on-call engineer promotes a replica to be the new primary, which takes 4 minutes of no orders. Afterwards finance finds **9 payments captured by PayCo with no order in Thali's database**. And when the old primary came back up at 8:40, it briefly accepted writes too.

:::think
Before reading on: in week 1, where did the refresh read come from, and why was the address old? In week 3, where could the 9 orders have gone, given that the replica was a copy of the primary?
:::

## The obvious fix, and why it hurts

"Read everything from the primary again." Then replicas only help with failover and Thali is back at 85% CPU, with no room for the next growth spurt.

"Make every write wait until all replicas have it." No order is ever lost, and the address is never stale. But every write now waits for the slowest replica, and if any one replica is down or slow, **writes stop**. You have made the system less available by adding copies.

"Promote automatically, instantly, whenever the primary looks slow." A primary that pauses for a long garbage collection or a network blip gets replaced while it is still alive, and now two machines both believe they are the primary.

Each fix trades one property for another. Replication is a set of choices, and the skill is to make them on purpose.

## The idea, part 1: one leader, many followers

The common setup (PostgreSQL, MySQL, most managed databases) is **leader-follower** replication. Writes go to the **leader** (the primary). The leader records each change in its log, in order, and streams the log to **followers** (replicas), which apply the same changes in the same order. Reads can go to either.

The picture: a head chef who writes every recipe change in a notebook, and kitchen assistants who copy the notebook line by line into their own. Anyone can **read** a recipe from an assistant's copy, but only the head chef **changes** a recipe. An assistant who is a few lines behind will tell you last week's recipe.

Three reasons to replicate, and Thali has all three:

- **Survive a failure:** a follower can become the leader.
- **Scale reads:** many followers serve reads; the leader serves writes.
- **Read close to users:** a follower in another region serves that region's reads with lower latency.

## The idea, part 2: synchronous or asynchronous

When does the leader tell the app "committed"?

- **Asynchronous:** as soon as the leader has written the change. Followers catch up a little later, usually within milliseconds, sometimes seconds under load. Fast, and a slow follower never blocks writes. But a change the leader confirmed may not yet be on any follower when the leader dies.
- **Synchronous:** only after at least one follower has it too. A confirmed write survives losing the leader. Each write waits a round trip to that follower, and if it is down, writes wait.
- **Semi-synchronous** (the usual compromise): wait for **one** follower of several, so one slow follower cannot block writes. PostgreSQL does this with `synchronous_standby_names = 'ANY 1 (r1, r2)'`.

The delay between a write on the leader and the same write on a follower is **replication lag**. Model it and the week 1 bug appears:

```python
class Leader:
    def __init__(self):
        self.log: list[tuple[float, str, str]] = []   # (time, key, value), in order
        self.data: dict[str, str] = {}

    def write(self, now: float, key: str, value: str) -> int:
        self.log.append((now, key, value))
        self.data[key] = value
        return len(self.log)                          # the write's position in the log

class Follower:
    def __init__(self, leader: Leader, lag: float):
        self.leader, self.lag = leader, lag
        self.data: dict[str, str] = {}
        self.applied = 0                              # how much of the log has arrived

    def catch_up(self, now: float) -> None:
        while self.applied < len(self.leader.log) and self.leader.log[self.applied][0] + self.lag <= now:
            _, key, value = self.leader.log[self.applied]
            self.data[key] = value
            self.applied += 1

    def read(self, now: float, key: str):
        self.catch_up(now)
        return self.data.get(key)

primary = Leader()
replica = Follower(primary, lag=0.4)
primary.write(0.0, "addr:cust_42", "Flat 3, Andheri")
assert replica.read(1.0, "addr:cust_42") == "Flat 3, Andheri"
primary.write(10.0, "addr:cust_42", "Flat 9, Powai")             # the customer edits the address
assert replica.read(10.2, "addr:cust_42") == "Flat 3, Andheri"   # the reload 200 ms later: old address
assert replica.read(10.5, "addr:cust_42") == "Flat 9, Powai"     # half a second later: fine
```

Nothing was broken: the replica was 400 ms behind, which is normal at dinner peak. The bug is that the app promised "saved" and then read from a copy that had not heard yet.

## The idea, part 3: the bugs lag causes, and their fixes

Lag is fine for most reads. A restaurant's rating can be a few seconds old. Two patterns are not fine, and each has a standard fix:

**Read your own writes.** A user who just changed something must see the change. Fixes, from simplest:

- For a short time after a user writes (say 5 s, comfortably above normal lag), send **that user's** reads to the leader.
- Better: the leader returns the write's **log position**; the app remembers it per user; a read may use a replica only if that replica has applied at least that position, otherwise it goes to the leader. You will build this in the exercises.
- For things only the user edits (their profile, their address), always read from the leader. It is a small share of all reads.

**Monotonic reads (time must not go backwards).** A customer refreshes order tracking twice. The first read hits a fresh replica ("out for delivery"), the second a lagging one ("preparing"). Fix: pin each user's reads to one replica (hash the user id to pick it), so their view only moves forward.

Monitor lag as a first-class number: alert when any replica is more than a few seconds behind, and take a replica out of the read pool when it lags too far, exactly as the load balancer ejects a slow server.

## The idea, part 4: failover, and what it can lose

When the leader dies, a follower must take over: detect the failure (usually missed heartbeats for 10 to 30 seconds), choose the most up-to-date follower, promote it, and point every app at it. Managed databases do this for you in about a minute; self-run setups use tools such as Patroni with a consensus store to make the choice.

With asynchronous replication, whatever the dead leader confirmed but had not yet sent is **gone** from the new leader. Prove the week 3 number:

```python
orders_per_second = 75_000 / 3_600
lag_seconds = 0.5
assert round(orders_per_second * lag_seconds) == 10                # orders a failover can lose
```

About 10 orders at half a second of lag: Thali lost 9. The payments were captured at PayCo, so the money existed but the orders did not. Two fixes, used together for money: **semi-synchronous** replication for the orders database (a confirmed order is on two machines), and the nightly **reconciliation** from last week's lesson, which matches PayCo's report against Thali's payments and recreates or refunds what is missing.

The 8:40 problem has a name: **split brain**. The old leader came back still believing it was the leader, and some app servers still had its address. Two leaders accepting writes diverge, and merging them by hand is miserable. The fix is **fencing**: every promotion gets a higher **epoch** (term) number; the old leader must check it, and storage or the proxy in front of the database refuses writes from an older epoch. Simplest of all: the failover tool shuts the old leader off (cloud APIs can stop the machine) before promoting the new one.

Step through the dinner-peak failover:

```scene
failover-lag
```

## The idea, part 5: no leader at all

Some stores (Cassandra, ScyllaDB, and Dynamo, the store in Amazon's 2007 paper) have **no leader**. (The AWS service DynamoDB is a different design: each partition has a leader.) A write goes to **n** replicas and succeeds when **w** of them confirm; a read asks **r** replicas and takes the newest value it sees. If **w + r > n**, every read set overlaps every write set, so at least one replica in any read has the latest write. Prove it by checking every possible choice of nodes:

```python
from itertools import combinations

def always_overlap(n: int, w: int, r: int) -> bool:
    nodes = range(n)
    return all(set(ws) & set(rs) for ws in combinations(nodes, w) for rs in combinations(nodes, r))

assert always_overlap(3, 2, 2)          # w + r > n: every read meets a copy of the latest write
assert not always_overlap(3, 1, 2)      # w + r = n: some read misses it
assert always_overlap(5, 3, 3) and not always_overlap(5, 2, 3)
```

With n = 3, w = 2, r = 2, any one node can be down and both reads and writes still work. Lowering w makes writes faster and more available but reads may be stale. Leaderless stores repair stale replicas in the background (read repair, anti-entropy), and concurrent writes to the same key need a rule to pick a winner (often "last write wins" by timestamp, which can silently drop one).

Where does **consensus** fit? Choosing a single leader safely (so there are never two) is a consensus problem. Algorithms such as **Raft** and **Paxos** let a group of nodes, usually 3 or 5, agree on one value or one ordered log as long as a majority is alive. Databases such as etcd, CockroachDB and Spanner replicate every write through consensus, so failover loses nothing and never splits the brain, at the cost of a majority round trip per write. Next week's CAP lesson explains why that cost cannot be avoided.

## The change request: a standby region

Leadership asks for Thali to survive losing the whole Mumbai region, using the standby region in Hyderabad. The database team proposes: synchronous replication to a follower in Hyderabad, so no order is ever lost.

:::think
A round trip from Mumbai to Hyderabad takes, say, 20 ms. What does synchronous cross-region replication do to every order write? What happens to orders if the link between the regions is cut but both regions are up?
:::

Every committed write now waits at least 20 ms more, and placing an order commits several writes. Worse, if the link is cut, synchronous replication means the Mumbai leader **cannot commit anything**: Thali stops taking orders although Mumbai is healthy. The usual answer:

- **Synchronous within the region** (a follower in another availability zone in Mumbai, 1 to 2 ms away) so a machine or zone failure loses nothing.
- **Asynchronous to Hyderabad**, accepting a few seconds of possible loss in a full-region disaster, covered by reconciliation.
- **Promote Hyderabad by a human decision** (or a well-tested runbook), since a region failure is rare and an automatic cross-region failover on a network blip creates split brain.

State the two numbers that drive this choice: **RPO** (recovery point objective: how much data you may lose, here "seconds, reconciled") and **RTO** (recovery time objective: how long you may be down, here "15 minutes for a region").

:::qa
? Can a replica be used as a backup?
No. A replica copies mistakes too: a `DELETE` without `WHERE` is replicated within milliseconds. Keep real backups plus the write-ahead log archive, so you can restore to a point in time before the mistake.
? How many replicas should I run?
For availability: at least one synchronous standby in another zone, plus one more so a failover still leaves a standby. For reads: as many as read load needs, watching that each one adds load on the leader to stream its log.
? Multi-leader replication?
Two leaders (for example one per region) both accept writes and exchange changes. It gives local writes in each region but brings write conflicts that must be resolved by a rule or by merging. Avoid it unless writes must be local; use it for data where conflicts are rare or mergeable (user preferences, collaborative documents with CRDTs).
? Is replication lag the same as eventual consistency?
Lag is the cause; eventual consistency is the promise: if writes stop, all replicas eventually agree. It says nothing about how long that takes, which is why you measure lag.
? Does the app need to know which database is the leader?
It should not hard-code it. Use a DNS name or a proxy (PgBouncer, RDS Proxy, ProxySQL) that always points at the current leader, and a separate read endpoint for the replicas.
:::

## When not to use them

Do not send reads to replicas when the screen must show the user's own fresh writes, unless you add read-your-writes routing. Do not choose synchronous replication across regions for a service that must keep taking writes when regions are cut off. Do not set up automatic failover without fencing. And do not count replicas as backups.

:::exercise Choose the replication setup
Thali's three databases: (1) orders and payments; (2) restaurant menus and photos metadata, read 50 times for every write; (3) a cache of "estimated delivery time" per pincode, recomputed every minute. For each, choose synchronous, semi-synchronous or asynchronous replication, how many replicas, and whether reads go to replicas.
--- answer
(1) Orders and payments: semi-synchronous to a standby in another zone (no confirmed order lost on a machine or zone failure), plus asynchronous replicas for history and support reads, with read-your-writes routing for the customer's own new orders. Asynchronous copy to Hyderabad for region disasters, with reconciliation.
(2) Menus: asynchronous replicas, several of them, and most reads go to replicas; a menu a second old is fine. Restaurant owners editing their own menu read from the leader for a few seconds after an edit.
(3) Delivery-time cache: asynchronous at most, or no replication at all; it is rebuilt every minute, so losing it costs one minute of slightly worse estimates. Replicating it carefully would be wasted effort.
:::

:::exercise Write read-your-writes routing
Finish `Router`. `wrote(user, position)` records the log position of a user's latest write. `choose(user, replicas)` gets a dict of replica name to the log position that replica has applied, and returns the name of a replica that has applied at least the user's last write, choosing the one with the **lowest** position among those (to keep the freshest ones free), ties broken by name. If none qualifies, return `"leader"`. A user who never wrote can use any replica.
--- starter python
```python
class Router:
    def __init__(self):
        ...   # your code

    def wrote(self, user: str, position: int) -> None:
        ...   # your code

    def choose(self, user: str, replicas: dict[str, int]) -> str:
        ...   # your code
```
--- examples
```python
def test_lagging_replicas_send_reads_to_the_leader():
    """If no replica has the user's last write, read from the leader"""
    r = Router()
    r.wrote("cust_42", 120)
    assert r.choose("cust_42", {"r1": 110, "r2": 119}) == "leader"
```
--- tests
```python
def test_caught_up_replica_is_used():
    """A replica that has applied the user's write may serve the read"""
    r = Router()
    r.wrote("cust_42", 120)
    assert r.choose("cust_42", {"r1": 110, "r2": 125}) == "r2"

def test_lowest_qualifying_position_then_name():
    """Among qualifying replicas, the least advanced wins; ties go by name"""
    r = Router()
    r.wrote("u", 100)
    assert r.choose("u", {"r1": 140, "r2": 100, "r3": 120}) == "r2"
    assert r.choose("u", {"b": 105, "a": 105}) == "a"

def test_user_without_writes_uses_any_replica():
    """A user who never wrote can read anywhere"""
    r = Router()
    assert r.choose("new_user", {"r1": 3, "r2": 9}) == "r1"

def test_latest_write_counts():
    """Only the newest write position matters"""
    r = Router()
    r.wrote("u", 50)
    r.wrote("u", 90)
    assert r.choose("u", {"r1": 60}) == "leader"
```
--- answer
```python
class Router:
    def __init__(self):
        self.last_write: dict[str, int] = {}

    def wrote(self, user: str, position: int) -> None:
        self.last_write[user] = max(position, self.last_write.get(user, 0))

    def choose(self, user: str, replicas: dict[str, int]) -> str:
        need = self.last_write.get(user, 0)
        ok = [(pos, name) for name, pos in replicas.items() if pos >= need]
        return min(ok)[1] if ok else "leader"

router = Router()
router.wrote("cust_42", 120)
assert router.choose("cust_42", {"r1": 110, "r2": 125}) == "r2"
```

In production the "position" is the database's log sequence number (PostgreSQL's LSN, MySQL's GTID). The app gets it from the leader after the write and keeps it in the user's session or a cookie, so any API server can route correctly.
:::

## Your design toolbox

Added in this lesson:

- Replicate for availability, read scaling and locality; writes go to one leader, reads can go to followers.
- Async is fast but can lose confirmed writes on failover; semi-sync to one in-zone follower is the usual balance; sync across regions stops writes when the link breaks.
- Lag causes stale reads: route a user's reads by their last write position; pin users to one replica for monotonic reads; watch lag.
- Failover needs detection, promotion, re-pointing and fencing (epochs) to avoid split brain.
- Leaderless quorums need w + r > n; consensus (Raft, Paxos) makes leader choice safe at the cost of majority round trips.

## Interview notes

### What to say in two minutes

"The orders database runs a leader with a semi-synchronous standby in another zone, so a confirmed order survives a machine or zone loss, and automatic failover through a managed service or Patroni, with fencing so an old leader cannot accept writes. Read-heavy screens use asynchronous read replicas; I route a user's reads by the log position of their last write, so they always see their own changes, and pin a user to one replica so tracking never goes backwards. Lag is monitored and lagging replicas leave the read pool. For a region disaster, an asynchronous copy in a second region gives an RPO of seconds and an RTO of minutes, promoted by runbook, with payment reconciliation covering the gap."

### Trade-offs to name

| Choice | Buys | Costs |
|---|---|---|
| Asynchronous | Fast writes; a slow follower never blocks | Confirmed writes lost on failover; stale reads |
| Synchronous (all) | No loss | Every write waits for the slowest; one down follower stops writes |
| Semi-synchronous | No loss for one failure; writes keep going | A little latency per write |
| Read replicas | Read scale and locality | Lag bugs; routing logic |
| Leaderless quorum | No failover; tunable per request | Conflicts; last-write-wins can drop writes |
| Consensus replication | No loss, no split brain | Majority round trip per write; needs 3 or 5 nodes |

### Follow-ups interviewers ask

- **"A user updates their profile and doesn't see it."** Replica lag; read-your-writes routing by log position or leader reads for a few seconds.
- **"How long does failover take and what is lost?"** Detection 10-30 s plus promotion; async can lose the lag's worth of writes; say the RPO and RTO.
- **"What is split brain and how do you prevent it?"** Two leaders after a failover; fencing with epochs, shutting off the old leader, or consensus-based leadership.
- **"Why 3 or 5 nodes for consensus, not 4?"** A majority of 4 is 3, so 4 nodes tolerate only one failure, the same as 3, at more cost.

### The staff-level edge

- Replication lag spikes exactly when you need replicas most (peak load, long transactions on the leader, big migrations); test failover and lag under peak, not at noon.
- Long-running reads on replicas can conflict with replay (PostgreSQL cancels them or delays replay); keep analytics on a dedicated replica or a warehouse.
- Schema migrations replicate too: a migration that rewrites a big table causes lag on every replica.
- Practise failover regularly (game days). An untested failover is a guess.
