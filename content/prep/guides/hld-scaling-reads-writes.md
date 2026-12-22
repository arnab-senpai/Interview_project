---
id: hld-scaling-reads-writes
title: "Patterns: scaling reads, scaling writes"
track: hld
kind: chapter
minutes: 60
summary: "Two recurring moves in every design. Scaling reads: cache, replicas, denormalised read models, CDN, and how to keep them fresh. Scaling writes: batch, queue, partition, and spread hot keys. For each, the order to reach for it, the number that tells you it is needed, and the cost."
sources:
  - { title: "Martin Kleppmann, Designing Data-Intensive Applications (O'Reilly, 2017), chapters 5 and 6: replication and partitioning" }
  - { title: "Nishtala et al., Scaling Memcache at Facebook (NSDI 2013)", url: "https://www.usenix.org/conference/nsdi13/technical-sessions/presentation/nishtala" }
  - { title: "ClickHouse, PostgresBench (2026): pgbench read-write results for managed PostgreSQL", url: "https://clickhouse.com/blog/postgresbench" }
  - { title: "OpenBenchmarking, pgbench on PostgreSQL 17, read-only: median latency 0.54 ms with 1,000 clients and the data in memory", url: "https://openbenchmarking.org/performance/test/pts/pgbench/e9cab5a86b16ac6ec638c57e426992491c88d8e1" }
  - { title: "Hello Interview, Modern hardware numbers for system design interviews", url: "https://hellointerview.substack.com/p/modern-hardware-numbers-for-system" }
  - { title: "Martin Fowler, CQRS", url: "https://martinfowler.com/bliki/CQRS.html" }
  - { title: "Redis docs, client-side caching and key eviction", url: "https://redis.io/docs/latest/develop/reference/eviction/" }
lastVerified: 2026-12-22
---

## Why this comes up

Most designs reach a point where the numbers say one database cannot keep up. The interviewer wants to see you pick the right move for reads or for writes, in a sensible order, and name what it costs. These patterns tie together the layer chapters you have read (caching, replication, sharding, queues) into a playbook.

## First, which one is the problem?

Do the arithmetic before reaching for a pattern. Older guides give one database a few thousand writes a second. Today's servers do more. A large PostgreSQL machine handles very roughly **10,000 to 20,000 small write transactions a second**, and **100,000 or more reads by primary key** when the data fits in memory. Small machines, slow disks, big rows and heavy queries bring both down a lot. Say your number is a rough one, and that you would measure it. Often the first limit is not traffic but size: how long a backup takes to restore. Read-heavy systems (feeds, catalogues, profiles) are 10:1 to 100:1; write-heavy ones (metrics, logs, chat, IoT) can be the reverse.

## Scaling reads, in the order to reach for them

| Move | Use when | Cost |
|---|---|---|
| Indexes and query shape | Always first: a missing index is the usual "we need to scale" | Slower writes, more storage |
| Cache in front of the database (cache-aside) | Same data read many times; staleness of seconds is fine | Invalidation, a cold-start stampede, one more system |
| Read replicas | Many reads that must be close to fresh, or heavy queries | Replication lag: read-your-writes breaks without care |
| Denormalised read model (CQRS) | Reads need joins or shapes the write model cannot serve fast | Keeping it in sync (events or CDC), eventual consistency |
| CDN and edge caching | Public, mostly static content or API responses | Purge strategy, per-user data does not fit |

## Cache-aside and its three failure modes

Read: look in the cache; on a miss, read the database and fill the cache with a TTL. Write: update the database, then **delete** the cache key (not update it, which races with concurrent readers filling an old value).

- **Stale data:** set a TTL even when you invalidate, as a safety net for missed deletes.
- **Stampede:** a hot key expires and thousands of requests hit the database at once. Fix with a per-key lock or "single flight" so one request refills while others wait or get the old value, and with jittered TTLs so keys do not expire together.
- **Hot key:** one key read 100,000 times a second overloads one cache node. Copy it to several keys (key#1 .. key#N) and read a random one, or cache it in the app process for a second.

```python
import threading

class CacheAside:
    """Single-flight on miss: one caller loads, the rest wait for its result."""

    def __init__(self, load) -> None:
        self._load, self._data, self._lock = load, {}, threading.Lock()
        self._inflight: dict[str, threading.Event] = {}

    def get(self, key: str):
        while True:
            with self._lock:
                if key in self._data:
                    return self._data[key]
                ev = self._inflight.get(key)
                leader = ev is None
                if leader:
                    ev = self._inflight[key] = threading.Event()
            if leader:
                value = self._load(key)
                with self._lock:
                    self._data[key] = value
                    del self._inflight[key]
                ev.set()
                return value
            ev.wait()

    def invalidate(self, key: str) -> None:
        with self._lock:
            self._data.pop(key, None)

db_reads = []
gate = threading.Event()
def slow_db(key: str) -> str:
    db_reads.append(key)
    gate.wait()                                   # hold the first load until everyone has asked
    return key.upper()

cache = CacheAside(slow_db)
out: list[str] = []
threads = [threading.Thread(target=lambda: out.append(cache.get("hot"))) for _ in range(50)]
for t in threads: t.start()
while not db_reads:
    pass
gate.set()
for t in threads: t.join()
assert out == ["HOT"] * 50 and db_reads == ["hot"]   # 50 readers, one database read
```

## Read replicas and read-your-writes

Replicas lag (usually milliseconds, sometimes seconds). Route a user's own reads to the leader for a short window after they write, or carry the write's log position in a token and wait for a replica that has caught up. Everyone else's reads can go to any replica.

## Scaling writes, in the order to reach for them

| Move | Use when | Cost |
|---|---|---|
| Batch and buffer | Many small writes (counters, events) | Latency of the batch window; loss on crash unless logged |
| Queue in front (async) | The caller does not need the result now | Eventual processing, retries, ordering per key |
| Vertical scale and a write-optimised engine (LSM) | Before splitting data | Ceiling of one machine |
| Partition (shard) by key | One node cannot take the write rate or hold the data | Cross-shard queries, rebalancing, choosing the key |
| Spread hot keys (sub-keys) | One key takes most writes (a viral post's like count) | Reads must sum the parts |

## Choosing a shard key

A good key spreads writes evenly and keeps each request on one shard. user_id for user data; (chat_id) for messages so a conversation lives together; never a timestamp alone (every write goes to the newest shard). Hash the key for even spread, or use ranges when you need range scans and accept hot ranges.

```python
from collections import Counter
from hashlib import md5

def shard(key: str, shards: int) -> int:
    return int(md5(key.encode()).hexdigest(), 16) % shards

by_user = Counter(shard(f"user:{i}", 8) for i in range(80_000))
assert max(by_user.values()) < 1.1 * min(by_user.values())    # hashing spreads evenly

minute_keys = [f"2026-12-08T10:{m:02d}" for m in range(60)]
writes_now = Counter(shard(minute_keys[-1], 8) for _ in range(10_000))
assert len(writes_now) == 1                                   # all current writes hit one shard

def like(counter: dict[str, int], post: str, parts: int, writer_id: int) -> None:
    sub = f"{post}#{writer_id % parts}"                       # spread one hot key over N keys
    counter[sub] = counter.get(sub, 0) + 1

likes: dict[str, int] = {}
for w in range(1_000):
    like(likes, "post:42", parts=10, writer_id=w)
assert len(likes) == 10 and sum(likes.values()) == 1_000      # reads sum the parts
```

## Putting it together in a round

- State the read:write ratio and peak numbers first, then say which side needs help.
- Reads: index, then cache with a named TTL and invalidation rule, then replicas with a read-your-writes plan, then read models if the shape is wrong.
- Writes: batch or queue if the caller can wait, then shard with a named key and the reason, then the hot-key plan.
- For each move, one sentence of cost.

## Check yourself

- Why delete the cache key on write instead of writing the new value into the cache?
- A product page is read 50,000 times a second during a sale. Which two moves do you make first?
- Why is "shard by created_at" a bad key for an append-heavy table?
- A like counter on one post gets 20,000 writes a second. What do you change, and what does the read path now do?
