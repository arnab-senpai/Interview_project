---
id: hld-sharding
title: "Sharding and hot keys, on Thali's tenfold growth and a celebrity chef's Diwali drop"
track: hld
kind: chapter
format: lesson
minutes: 60
summary: "Layer 5, splitting data that no longer fits on one machine. When to shard (and the cheaper things to try first), choosing a shard key from the queries, range versus hash partitioning, why hash modulo N breaks when N changes, logical shards mapped onto fewer machines, queries that must ask every shard and their tail latency, secondary copies keyed another way, and hot keys. Learned when Thali grew tenfold and one restaurant took a fifth of Diwali's orders."
sources:
  - { title: "Martin Kleppmann, Designing Data-Intensive Applications (O'Reilly, 2017), chapter 6, Partitioning" }
  - { title: "Jeffrey Dean and Luiz Andre Barroso, The tail at scale (Communications of the ACM, 2013)", url: "https://research.google/pubs/the-tail-at-scale/" }
  - { title: "Instagram Engineering, Sharding and IDs at Instagram (2012)", url: "https://instagram-engineering.com/sharding-ids-at-instagram-1cf5a71e5a5c" }
  - { title: "Amazon DynamoDB developer guide, Best practices for designing and using partition keys effectively", url: "https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/bp-partition-key-design.html" }
  - { title: "Vitess documentation, Sharding (keyspaces, vindexes, resharding)", url: "https://vitess.io/docs/reference/features/sharding/" }
  - { title: "ClickHouse, PostgresBench (2026): pgbench read-write results for managed PostgreSQL", url: "https://clickhouse.com/blog/postgresbench" }
  - { title: "Thali growth, write rates and per-machine limits are planning assumptions for a made-up app, not measurements" }
lastVerified: 2026-12-22
---

## Before you start

Last week ended with one leader database, replicated for safety and read scale. Replicas copy **all** the data and take **no** writes, so they cannot help when the data or the writes outgrow one leader. This lesson splits the data itself. The next lesson (optional) shows consistent hashing, the standard way to place keys on machines that come and go, and this week's CAP lesson explains what each split piece can promise.

## The situation: Thali three years on

Thali now runs in 40 cities. The planning numbers for next year's dinner peak:

- **10M orders a day**, peaking at about **210 orders a second**.
- Each order writes about 30 rows over its life (items, status changes, payment records, rider assignments): about **6,300 writes a second** at peak.
- An order keeps about 3 KB on disk (its rows and their indexes), so the orders data grows by about 30 GB a day, or **11 TB a year**.

Which of these numbers forces a split? Not the writes, yet. In a public 2026 benchmark, managed PostgreSQL on 16 CPU cores ran roughly **5,000 to 29,000 small read-write transactions a second**, each changing four rows. So 6,300 row writes a second fits on one good machine, with less room on a sale night.

The **size** forces it. The database team wants each database under about **2 TB**, so that a restore from backup takes under an hour. One year of orders is more than five times that. Index builds and routine cleanup also get slower as one database grows.

Then, at Diwali, a celebrity chef opens orders for a one-night menu from one Thali restaurant. For 30 minutes, **one restaurant gets a fifth of all orders in India**.

:::think
Before reading on: if you split orders over several databases, which column decides where an order goes? Think about the three most common queries: a customer's order history, a restaurant's live orders, and one order by its id. Which split serves which query?
:::

## The obvious fix, and why it hurts

"Buy a bigger machine." Do it first, honestly: vertical scaling is simple and often enough. But it has a ceiling, the biggest machines cost far more per unit, and one machine is still one failure domain. At twice the ceiling, it stops being an option.

"Split by city: Mumbai's orders on one database, Delhi's on another." It feels natural, and queries for one city are easy. But cities are not equal: Mumbai alone is 30% of orders, so its database is the bottleneck while Jaipur's idles, and a customer who orders in both Mumbai and Pune has history on two databases.

"Split by `order_id % 4`." Even, simple. Then the 5th database arrives and almost every order is suddenly on the wrong one, and "my orders" must ask all four.

The choice of how to split is the whole lesson. Start with the vocabulary.

## The idea, part 1: shards and shard keys

**Sharding** (also called partitioning) splits one table's rows across several databases, the **shards**. Each row lives on exactly one shard, chosen from a column called the **shard key** (partition key). Each shard is still a normal leader with replicas, from last week.

The picture: a library that outgrew one building. Books are split across branches. If you split by the first letter of the author's surname, a reader looking for one author goes to one branch; a reader looking for "all books published in 2019" must visit every branch. The split serves some questions and punishes others.

The rule for choosing a shard key: **the most frequent queries must find all their rows on one shard.** List Thali's queries with their rates:

| Query | Rate at peak | Shard key that serves it |
|---|---|---|
| Customer's order history and live order | Very high | `customer_id` |
| Place an order (writes order, items, payment) | High | `customer_id` keeps the whole transaction on one shard |
| One order by id (tracking, support) | High | Any key, if the order id says where it lives |
| Restaurant's live orders | High | `restaurant_id` |
| Revenue per city per day | Low | None: warehouse |

Thali shards orders by **customer_id**. The order transaction stays on one shard (so last week's transactions still work), and order ids are built to **contain** the shard number, so a lookup by id goes straight to the right shard (you will build such ids in the exercises). The restaurant query needs another answer: part 4.

## The idea, part 2: range or hash

Two ways to turn a key into a shard:

- **Range partitioning:** shard 1 holds keys A to F, shard 2 G to M, and so on (or dates: one shard per month). Range queries are cheap ("orders from 1 to 7 December"), but load follows the data: the newest month takes all the writes, and popular ranges get hot.
- **Hash partitioning:** compute a hash of the key and use it to choose the shard. Neighbouring keys scatter, so load spreads evenly, but a range query must ask every shard.

Prove the difference on Thali's real mix of cities. The hash must be **stable**: the same on every server and every run (Python's built-in `hash()` changes between runs for strings, so never use it for this):

```python
import hashlib
import random

def stable_hash(key: str) -> int:
    """Same answer on every server and every run (Python's built-in hash() is not)."""
    return int.from_bytes(hashlib.md5(key.encode()).digest()[:8], "big")

def spread(counts: list[int]) -> float:
    """Busiest shard divided by the average: 1.0 is perfectly even."""
    return max(counts) / (sum(counts) / len(counts))

rnd = random.Random(5)
city_share = {"Mumbai": 30, "Delhi": 25, "Bengaluru": 20, "Pune": 10, "Kolkata": 8, "Jaipur": 7}
cities = list(city_share)
orders = [(f"cust_{rnd.randrange(2_000_000)}", rnd.choices(cities, weights=list(city_share.values()))[0])
          for _ in range(60_000)]

by_city = [0] * 6
for _, city in orders:
    by_city[cities.index(city)] += 1
by_customer = [0] * 6
for customer, _ in orders:
    by_customer[stable_hash(customer) % 6] += 1
assert spread(by_city) > 1.7          # Mumbai's shard does almost twice its share
assert spread(by_customer) < 1.03     # hashing spreads customers evenly
```

## The idea, part 3: never rehash everything

`hash % N` has a trap. Thali starts with 4 shards and adds a 5th:

```python
keys = [f"cust_{i}" for i in range(100_000)]
moved = sum(stable_hash(k) % 4 != stable_hash(k) % 5 for k in keys)
assert 0.78 < moved / len(keys) < 0.82   # adding a 5th shard moves 80% of all customers
```

Moving 80% of all data to add 25% capacity is a migration of weeks. Two standard ways out:

- **Many logical shards, few machines.** Hash into a fixed, large number of **logical shards** (say 1,024) that never changes, and keep a small table that maps logical shards to machines: shards 0-255 on machine A, 256-511 on B, and so on. Adding a machine moves a few whole logical shards to it and updates the table. No key ever changes its logical shard. Vitess, Citus, DynamoDB and most managed systems work this way.
- **Consistent hashing**, the next lesson: a ring where adding a machine moves only about 1/N of the keys.

The mapping table (which shard lives where) is small, read by every router, and must be right; keep it in a strongly consistent store (etcd, ZooKeeper, or the database's own metadata) and cache it in each router.

## The idea, part 4: queries that cross shards

The restaurant dashboard asks "live orders for restaurant 77". Orders are sharded by customer, so restaurant 77's orders sit on **every** shard. The router must send the query to all shards and merge the answers: **scatter-gather**. Two costs: every shard does work for every dashboard refresh, and the query is as slow as the **slowest** shard. If each of 16 shards is slow 1% of the time:

```python
shards = 16
slow_chance = 0.01
p_any_slow = 1 - (1 - slow_chance) ** shards
assert round(p_any_slow, 3) == 0.149     # 1 query in 7 waits for a slow shard
```

A 1% problem became a 15% problem. Scatter-gather is fine for rare queries (support's search, admin pages). For a frequent one, keep a **second copy of the data keyed the other way**: a `restaurant_orders` table sharded by `restaurant_id`, holding what the dashboard needs. It is updated from the main orders asynchronously (week 7's outbox and change data capture make that reliable), so it may lag by a second, which a dashboard accepts. Managed stores call this a global secondary index.

Step through both kinds of query:

```scene
scatter-gather
```

## The idea, part 5: hot keys

Hashing spreads **keys** evenly, not **traffic**. If one key gets a fifth of all traffic, its shard gets it all. The Diwali drop, on the restaurant-keyed copy with 16 shards:

```python
hot_share = 0.20                                  # one restaurant's share of all orders
busiest = hot_share + (1 - hot_share) / 16        # its shard: the hot key plus its normal share
assert round(busiest / (1 / 16), 1) == 4.0        # 4 times the load of an average shard

parts = 8                                         # split the hot key into rest_77#0 .. rest_77#7
busiest_split = hot_share / parts + (1 - hot_share) / 16
assert busiest_split / (1 / 16) < 1.3             # spread over 8 shards: near normal again
```

Fixes for hot keys, from cheapest:

- **Cache reads** of the hot key (the chef's menu, the restaurant's page) in front of the database; most hot traffic is reads.
- **Split the key:** write to `rest_77#0` through `rest_77#7` (pick a suffix at random or by order id) and read all 8 when you need the whole picture. Do this only for keys you know are hot, because every read of them becomes 8 reads.
- **Isolate it:** move the one hot tenant to its own shard for the event, which the logical-shard map makes easy.
- **Queue writes** for things that need not be instant (counters, analytics), and apply them in batches.

Know your hot keys before the event: Thali's marketing calendar is a capacity-planning input.

## The change request: "show me all orders in the last hour"

The operations team wants a live map of every order placed in the last hour across India, refreshed every 10 seconds.

:::think
Which shard key serves "all orders in the last hour"? What does each refresh cost if you query the sharded orders tables directly?
:::

No shard key serves it: it needs every shard's newest rows, every 10 seconds, forever. Each refresh is a scatter-gather over all shards plus a sort. Sharding by time would serve it but would put all new writes on one shard, the worst hot spot possible. The right answer is to **not** query the orders shards at all: stream order events (week 7) into a separate store built for this question, such as a time-bucketed table or an analytics system, and let the map read that. A sharded system keeps its main tables for its main queries and feeds other shapes of the data to other stores.

:::qa
? When should I shard?
Later than you think. First: indexes, query fixes, read replicas, caching, a bigger machine, archiving old data. Shard when writes or data size will outgrow the biggest leader you are willing to run within a year or so, because the migration takes months to do well.
? Can I still use transactions?
Within one shard, yes, which is why the shard key should keep one business transaction's rows together (an order with its items and payment). Across shards you need distributed transactions or the patterns in week 7 (outbox, sagas).
? How do joins work?
Joins inside one shard work normally. Joins across shards are expensive; avoid them by choosing the shard key well, copying small reference tables (cities, cuisines) to every shard, and denormalising (storing the restaurant name on the order).
? How do I reshard a live system?
Copy the moving logical shards to the new machine while it keeps up with changes (replication or change data capture), compare, then switch the map entry for those shards in one step, briefly pausing their writes. Tools such as Vitess automate this.
? Do NoSQL databases shard automatically?
Most do (DynamoDB, Cassandra, MongoDB): you choose the partition key and they place and move partitions. The shard key rules in this lesson apply unchanged; a bad partition key makes a hot partition there too.
:::

## When not to use them

Do not shard a database that fits on one machine with room to grow; the complexity is permanent. Do not shard by a key that most queries do not filter on. Do not choose a time-based or monotonically increasing key for write-heavy data (every write lands on the newest shard). And do not split every key "just in case": splitting multiplies reads.

:::exercise Pick a shard key
Thali's rider service stores each rider's profile, shifts and earnings. Its queries: a rider's own app reads and writes their profile, shifts and earnings constantly; the operations team lists riders active in one city each minute; finance totals each rider's earnings weekly. Choose the shard key and say how each query is served.
--- hint
Which query is by far the most frequent, and which key does it always know?
--- answer
Shard by `rider_id`. The rider app's constant reads and writes, and finance's weekly per-rider totals, all go to one shard per rider. "Riders active in one city" is frequent but small: keep a separate, city-keyed copy of active riders (updated when a shift starts or ends), or keep active-rider status in a cache keyed by city. Sharding by city would make big cities hot and split a rider's data when they change cities.
:::

:::exercise Put the shard inside the order id
Thali's order ids are 64-bit integers laid out like Instagram's: the top 41 bits are milliseconds since Thali's epoch, the next 13 bits are the logical shard (0 to 8,191), and the low 10 bits are a sequence number (0 to 1,023) within that millisecond. Finish `make_id(millis, shard, seq)`, which raises `ValueError` if any part is out of range, and `shard_of(order_id)`, which gives the shard back.
--- starter python
```python
def make_id(millis: int, shard: int, seq: int) -> int:
    ...   # your code

def shard_of(order_id: int) -> int:
    ...   # your code
```
--- examples
```python
def test_round_trip():
    """The shard put into an id comes back out"""
    assert shard_of(make_id(1_000, 77, 5)) == 77
```
--- tests
```python
def test_layout():
    """Time in the top 41 bits, shard in the next 13, sequence in the low 10"""
    assert make_id(1, 0, 0) == 1 << 23
    assert make_id(0, 1, 0) == 1 << 10
    assert make_id(0, 0, 1) == 1

def test_ids_sort_by_time():
    """A later millisecond always gives a bigger id, whatever the shard"""
    assert make_id(2_000, 0, 0) > make_id(1_999, 8_191, 1_023)

def test_out_of_range_parts_raise():
    """Each part must fit its bits"""
    for args in [(0, 8_192, 0), (0, 0, 1_024), (-1, 0, 0), (1 << 41, 0, 0)]:
        try:
            make_id(*args)
        except ValueError:
            continue
        raise AssertionError(f"expected ValueError for {args}")
```
--- answer
```python
def make_id(millis: int, shard: int, seq: int) -> int:
    if not (0 <= millis < 1 << 41 and 0 <= shard < 1 << 13 and 0 <= seq < 1 << 10):
        raise ValueError("part out of range")
    return (millis << 23) | (shard << 10) | seq

def shard_of(order_id: int) -> int:
    return (order_id >> 10) & ((1 << 13) - 1)

assert shard_of(make_id(1_000, 77, 5)) == 77
```

Because the shard is the customer's logical shard, every API server can route any order id with no lookup, and ids still sort roughly by time. 41 bits of milliseconds last about 69 years. The week 6 timed design, the unique ID generator, builds the rest.
:::

## Your design toolbox

Added in this lesson:

- Shard only when one leader cannot hold the writes or data, and say which of the two it is; try the cheaper fixes first.
- Choose the shard key from the most frequent queries; keep one business transaction on one shard.
- Hash for even spread, range for range queries; never `hash % N` on machines; use many logical shards mapped to machines.
- Scatter-gather is fine for rare queries; frequent ones get a second copy keyed their way.
- Hot keys: cache, split, isolate or queue; know them before the event.

## Interview notes

### What to say in two minutes

"Orders write about 6,000 rows a second, which one large leader can still take, but they grow about 11 TB a year. We want each database under 2 TB so we can restore it within an hour, so I shard by `customer_id`: history, live order and the place-order transaction all stay on one shard. I hash into 1,024 logical shards mapped to a handful of physical databases, each with replicas, so adding capacity moves whole logical shards with no rehash; the map lives in a consistent store and is cached in each router. Order ids embed the logical shard, so lookups by id route directly. Restaurant dashboards use a second copy sharded by `restaurant_id`, fed asynchronously from the orders shards; rare cross-shard queries scatter-gather, and analytics go to a warehouse. Known hot keys, like a celebrity restaurant at Diwali, get caching, key splitting or their own shard."

### Trade-offs to name

| Choice | Buys | Costs |
|---|---|---|
| Vertical scaling | No new complexity | Ceiling, cost, one failure domain |
| Range partitioning | Cheap range scans | Hot ranges; uneven growth |
| Hash partitioning | Even spread | Range queries hit every shard |
| Logical shards + map | Cheap resharding | A map to keep consistent and cached |
| Secondary copy by another key | Fast queries on the other key | Lag, extra storage, a pipeline to run |
| Splitting a hot key | Spreads one key's load | Every read of it gathers N parts |

### Follow-ups interviewers ask

- **"How do you find a customer's orders if you sharded by order id?"** You would scatter-gather; that is why customer id is the better key here.
- **"A shard is full. Now what?"** Move some of its logical shards to a new machine using replication, then switch the map.
- **"How do you get unique ids across shards?"** Time + shard + sequence ids (Snowflake or Instagram style), or UUIDs if order does not matter.
- **"What about cross-shard transactions?"** Avoid by key choice; otherwise outbox and sagas, or a distributed SQL database that runs consensus per shard.

### The staff-level edge

- The shard key is the hardest decision to change later; validate it against a year of query logs, not this quarter's screens.
- Tail latency grows with fan-out; budget for it (hedged requests, partial results, timeouts per shard).
- Tenant isolation is a feature: large customers or restaurants on their own shards contain noisy neighbours.
- Resharding tooling is part of the design, not a later project; plan the logical-shard map on day one.
