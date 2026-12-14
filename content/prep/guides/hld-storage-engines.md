---
id: hld-storage-engines
title: "Storage engines and indexes, on Thali's slow 'my orders' page and rider pings"
track: hld
kind: chapter
format: lesson
minutes: 45
summary: "Layer 5, inside the database: how data sits on disk and how a query finds it. Full scans and indexes, B-trees (pages, fan-out and why lookups take about four reads), composite and covering indexes and the leftmost-prefix rule, what every index costs on writes, and LSM trees (write-ahead log, memtable, sorted files, compaction, Bloom filters) for write-heavy data. Learned on Thali's slow order history and its 4,000 rider location writes a second."
sources:
  - { title: "Martin Kleppmann, Designing Data-Intensive Applications (O'Reilly, 2017), chapter 3, Storage and retrieval" }
  - { title: "PostgreSQL documentation, chapter 11, Indexes (multicolumn indexes, index-only scans)", url: "https://www.postgresql.org/docs/current/indexes.html" }
  - { title: "SQLite documentation, EXPLAIN QUERY PLAN", url: "https://www.sqlite.org/eqp.html" }
  - { title: "RocksDB wiki, RocksDB overview (memtable, SST files, compaction)", url: "https://github.com/facebook/rocksdb/wiki/RocksDB-Overview" }
  - { title: "Patrick O'Neil and others, The log-structured merge-tree (LSM-tree) (Acta Informatica, 1996)", url: "https://www.cs.umb.edu/~poneil/lsmtree.pdf" }
  - { title: "Thali row counts, sizes and write rates are planning assumptions for a made-up app, not measurements" }
lastVerified: 2026-12-14
---

## Before you start

The last lesson treated the database as a strict clerk who keeps the rules. This one opens the clerk's filing cabinet: how rows are laid out on disk, and how a query finds the few it needs among hundreds of millions. You do not need to build a database to pass an interview, but you do need to say **which index** a query uses and **which kind of engine** suits a workload, and to back both with numbers.

## The situation: two complaints in one week

**Monday.** The "My orders" screen takes 9 seconds to open. Thali has about **365 million** orders (a year at 1M a day), and the screen runs:

```text
SELECT * FROM orders WHERE customer = 42 ORDER BY placed_at DESC LIMIT 20
```

There is no index on `customer`, so the database reads **every row** to find customer 42's.

**Thursday.** The rider team wants to store every rider location ping: 20,000 riders every 5 seconds is **4,000 writes a second**, all day, mostly never read again except "where is rider 7 now" and "replay rider 7's route for this order". Someone proposes putting them in the same PostgreSQL table style as orders, with three indexes. The database team frowns.

:::think
Before reading on: an index makes reads faster. Why might the database team not want three indexes on a table that takes 4,000 writes a second? What does each insert have to do?
:::

## The obvious fix, and why it hurts

"Add an index on every column people filter by." Reads get faster, but every index is a second copy of some columns, kept sorted. Each insert must update the table **and every index**, each update moves entries in every index that covers a changed column, and all of it takes disk space and memory. On a write-heavy table, five indexes can make writes five or six times more expensive.

"Add more RAM so the whole table is cached." 365M rows at about 200 bytes each is 73 GB, and growing by 73 GB a year. Caching hides the problem for a while; the scan is still a scan.

What you need is to know exactly which index a query needs, and, for write-heavy data, an engine that is built to write.

## The idea, part 1: an index is a sorted copy you can jump into

The picture: a phone book. Finding "Sharma, R" in a pile of unsorted cards means reading every card. In a book sorted by surname you open the middle, see "Mehta", jump forward, and land on the page in a few tries. That jumping is **binary search**, and an index is a structure that lets the database do it.

Prove the difference on 200,000 customer ids:

```python
import math
import random

rnd = random.Random(1)
customers = [rnd.randrange(1_000_000) for _ in range(200_000)]
target = customers[123_456]

steps_scan = next(i for i, c in enumerate(customers) if c == target) + 1   # read until found
index = sorted(customers)
lo, hi, steps_index = 0, len(index), 0
while lo < hi:                       # binary search in the sorted copy
    mid = (lo + hi) // 2
    steps_index += 1
    if index[mid] < target:
        lo = mid + 1
    else:
        hi = mid
assert index[lo] == target
assert steps_index <= 18 and steps_scan > 100_000   # 17 looks against 123,457
```

## The idea, part 2: B-trees, the default index

Disks (even SSDs) read in **pages**, typically 8 KB in PostgreSQL. A **B-tree** stores the sorted keys in pages arranged as a shallow tree: the root page holds a few hundred keys that split the range, each pointing at a child page that splits its part again, down to **leaf** pages that point at the rows. Because each page has hundreds of children (the **fan-out**), the tree stays very short:

```python
def btree_height(rows: int, fanout: int) -> int:
    return math.ceil(math.log(rows, fanout))

rows = 365_000_000                       # a year of Thali orders
page = 8 * 1024
fanout = page // 16                      # about 16 bytes per key + child pointer: 512 children per page
assert fanout == 512
assert btree_height(rows, fanout) == 4   # 4 page reads, and the top 2-3 levels sit in memory
scan_gb = rows * 200 / 1e9               # about 200 bytes a row
assert scan_gb == 73.0                   # what a full scan reads instead
```

Four page reads instead of 73 GB. That is why a lookup by indexed key takes about a millisecond at any table size you will meet in an interview. B-trees update **in place**: an insert finds its leaf page and writes the key there, splitting the page when it is full. They are the default index in PostgreSQL, MySQL, SQL Server and Oracle.

## The idea, part 3: the right index for a query

An index on several columns, `(customer, placed_at)`, is sorted by `customer` first, then by `placed_at` within each customer, like a phone book sorted by surname then first name. That gives the **leftmost-prefix rule**: it helps queries that filter on `customer`, or on `customer` and `placed_at`, but not queries on `placed_at` alone (finding everyone named "Ravi" in a surname-sorted book means reading the whole book).

You do not have to guess: every database will tell you its plan. SQLite's `EXPLAIN QUERY PLAN` says `SCAN` for reading everything and `SEARCH ... USING INDEX` for jumping in:

```python
import sqlite3

db = sqlite3.connect(":memory:")
db.execute("CREATE TABLE orders (id INTEGER PRIMARY KEY, customer INTEGER, placed_at INTEGER, total INTEGER)")
db.executemany("INSERT INTO orders (customer, placed_at, total) VALUES (?, ?, ?)",
               [(rnd.randrange(5_000), t, 300) for t in range(20_000)])

def plan(sql: str) -> str:
    return " ".join(row[-1] for row in db.execute("EXPLAIN QUERY PLAN " + sql))

my_orders = "SELECT * FROM orders WHERE customer = 42 ORDER BY placed_at DESC LIMIT 20"
assert plan(my_orders).startswith("SCAN")                 # reads all rows, then sorts them
db.execute("CREATE INDEX orders_by_customer_time ON orders (customer, placed_at)")
assert "USING INDEX orders_by_customer_time" in plan(my_orders)
assert "TEMP B-TREE" not in plan(my_orders)               # already in order: no sort, stops after 20
recent = "SELECT * FROM orders WHERE placed_at > 19000"
assert plan(recent).startswith("SCAN")                    # placed_at alone: the index cannot help
```

One composite index fixed Monday's complaint completely: the database jumps to customer 42, reads their newest 20 entries in order, and stops. Three habits follow:

- **Design indexes from queries**, not from columns. List the top queries of the screen, then pick indexes whose leftmost columns match their filters and whose next column matches their sort.
- **Equality columns first, range or sort column last.** `(customer, placed_at)` serves `customer = ? AND placed_at > ?`; `(placed_at, customer)` does not serve it well.
- **A covering index** includes every column a query needs, so the database never visits the table (an index-only scan). Worth it for the hottest queries only.

## The idea, part 4: LSM trees, built for writes

Thursday's rider pings are the opposite workload: constant small writes, rare reads, and reads mostly of the latest value. Updating B-tree pages in place means random writes all over the disk, several per insert once you count indexes. A **log-structured merge tree (LSM tree)** writes only **sequentially**:

1. Append the write to a **write-ahead log** on disk (so a crash loses nothing).
2. Put it in a sorted in-memory table, the **memtable**.
3. When the memtable is full (say 64 MB), write it out as one sorted, never-changed file (an **SSTable**), in one sequential write.
4. In the background, **compaction** merges files, keeping only the newest value of each key and dropping deleted ones.

A read checks the memtable, then the files from newest to oldest; the first hit is the latest value. To skip files that cannot hold the key, each file keeps a **Bloom filter**: a small bit array that answers "definitely not here" or "maybe here".

The picture: a busy restaurant's order slips. Instead of filing each slip into a big ledger at once (slow, page flipping), the cashier spikes them on a pin in order. Every hour the pinned slips are sorted into a folder, and at night the folders are merged into one. Writing is quick; finding one slip means checking the pin, then the newest folder first.

Here is a tiny LSM store; watch what a miss costs before and after compaction:

```python
class TinyLSM:
    def __init__(self, memtable_limit: int = 3):
        self.log: list[tuple] = []            # write-ahead log: replayed after a crash
        self.memtable: dict = {}
        self.runs: list[dict] = []            # sorted files on disk, newest first
        self.limit = memtable_limit
        self.files_read = 0

    def put(self, key, value) -> None:
        self.log.append((key, value))         # 1. append to the log (sequential write)
        self.memtable[key] = value            # 2. update memory
        if len(self.memtable) >= self.limit:
            self.runs.insert(0, dict(sorted(self.memtable.items())))   # 3. flush as a new sorted file
            self.memtable, self.log = {}, []

    def get(self, key):
        if key in self.memtable:
            return self.memtable[key]
        for run in self.runs:                 # newest file first: the first hit is the latest value
            self.files_read += 1
            if key in run:
                return run[key]
        return None

    def compact(self) -> None:
        merged: dict = {}
        for run in reversed(self.runs):       # oldest first, so newer values overwrite older
            merged.update(run)
        self.runs = [dict(sorted(merged.items()))]

lsm = TinyLSM()
for second in range(4):
    for rider in ("r1", "r2", "r3"):
        lsm.put(rider, f"{rider} at t={second * 5}s")
assert len(lsm.runs) == 4
assert lsm.get("r1") == "r1 at t=15s"                      # newest file wins
lsm.files_read = 0
assert lsm.get("r9") is None and lsm.files_read == 4       # a miss reads every file
lsm.compact()
lsm.files_read = 0
assert lsm.get("r9") is None and lsm.files_read == 1 and lsm.get("r2") == "r2 at t=15s"
```

Step through one write and one read in an LSM store:

```scene
lsm-path
```

LSM engines power Cassandra, ScyllaDB, RocksDB (inside many databases, including CockroachDB and TiDB through their storage layers) and Bigtable-style stores. The trade-off has three names worth saying aloud in an interview:

| | B-tree | LSM tree |
|---|---|---|
| Write amplification | Higher: page rewrites, random I/O | Lower per write, but compaction rewrites data later |
| Read amplification | Low: one path down the tree | Higher: memtable plus several files, softened by Bloom filters and compaction |
| Space | Some empty space in half-full pages | Old versions until compaction removes them |
| Best at | Mixed reads and writes, range queries, transactions | Heavy writes, time series, logs, write-mostly keys |

For the rider pings, Thali chose an LSM store keyed by `(rider, time)`: one sequential write per ping, "latest location" is a read of the newest entry, and "replay a route" is a range read over one rider's keys. Pings older than 30 days expire (a time-to-live), which compaction cleans up for free.

## The change request: search orders by dish

Support asks: "find all orders in the last week that contained paneer tikka", to handle a food-safety complaint. The query is `WHERE dish = 'paneer tikka' AND placed_at > now - 7 days`.

:::think
Does `(customer, placed_at)` help this query? Would you add an index for it, given that support runs it a few times a month?
:::

It does not: `dish` is not the leftmost column (and dishes live on order items, not orders). An index `(dish, placed_at)` on order items would make the query fast, but every order insert would pay for it, forever, to speed up a query that runs a few times a month. Better: run it on a read replica (next lesson) or the analytics warehouse, where a slow scan hurts nobody. Add an index when a **frequent** query needs it, and drop indexes that no query uses (PostgreSQL's `pg_stat_user_indexes` shows how often each index is scanned).

:::qa
? Is a primary key an index?
Yes. Every table's primary key has a unique index. In MySQL's InnoDB the table itself is stored in primary-key order (a clustered index), so a lookup by another index finds the primary key first and then the row.
? Do hash indexes beat B-trees?
For exact-match lookups only, by a little. They cannot serve ranges or sorting, so B-trees remain the default. Key-value stores often use hash tables in memory for the same reason.
? Why do LSM reads not get slower forever?
Compaction keeps the number of files small, and Bloom filters let a read skip most files with no disk access. Tuning compaction is the main operational work on an LSM store.
? When does the database ignore my index?
When the query would match a big share of the table (reading most pages anyway is cheaper as a scan), when a function hides the column (`WHERE lower(email) = ?` needs an index on `lower(email)`), or when the column types differ. The query plan tells you.
? What is a full-text or geo index?
Special index types: inverted indexes map words to rows for text search, and R-trees or geohash-based indexes find points near a location. Thali's "restaurants within 5 km" uses a geo index; the typeahead design in week 9 uses ideas from text indexes.
:::

## When not to use them

Do not index columns no frequent query filters or sorts by. Do not index a low-variety column on its own (a `status` with 4 values matches a quarter of the table each time); put it after a selective column in a composite index, or use a partial index (`WHERE status = 'active'`). Do not pick an LSM store for data you update and read with complex queries and transactions; a B-tree database is simpler there. Do not tune storage engines before reading the query plan.

:::exercise Pick the indexes
Thali's restaurant dashboard runs three queries thousands of times a day: (1) a restaurant's orders today, newest first; (2) a restaurant's orders with status 'preparing'; (3) one order by id. Propose the fewest indexes that serve all three, and say which column goes first and why.
--- hint
Two of the queries start with the same equality filter. What could come second in one index so that both are served?
--- answer
Query 3 is served by the primary key. Queries 1 and 2 both filter `restaurant = ?` first. One option is two indexes: `(restaurant, placed_at)` for query 1, and `(restaurant, status)` for query 2. A cheaper option is one index, `(restaurant, placed_at)`, plus filtering by status in the database: a restaurant has a few hundred orders a day, so reading today's entries and checking status is cheap. If status queries over long periods matter, add a partial index `(restaurant) WHERE status = 'preparing'`, which stays tiny because few orders are preparing at once. Equality columns go first; the sort or range column (`placed_at`) goes last.
:::

:::exercise Write LSM compaction
Files are dicts, given **newest first**. A value of `None` is a **tombstone**: the key was deleted. Finish `compact(runs)` to return one dict holding the newest value of every key, without the deleted keys, with keys in sorted order. Then finish `get(memtable, runs, key)`, which checks the memtable, then the files newest first, and returns the value, or `None` if the key is missing or deleted.
--- starter python
```python
def compact(runs: list[dict]) -> dict:
    ...   # your code

def get(memtable: dict, runs: list[dict], key):
    ...   # your code
```
--- examples
```python
def test_newest_value_wins():
    """When two files hold a key, the newer file's value is kept"""
    assert compact([{"r1": "B"}, {"r1": "A"}]) == {"r1": "B"}
```
--- tests
```python
def test_tombstones_are_dropped():
    """A key deleted in a newer file is gone after compaction"""
    assert compact([{"r2": None}, {"r1": "A", "r2": "old"}]) == {"r1": "A"}

def test_keys_come_out_sorted():
    """The merged file is sorted by key"""
    assert list(compact([{"c": 3, "a": 1}, {"b": 2}])) == ["a", "b", "c"]

def test_get_follows_newest_first_and_tombstones():
    """get checks the memtable, then files newest first, and treats a tombstone as missing"""
    runs = [{"r1": None}, {"r1": "A", "r2": "B"}]
    assert get({}, runs, "r1") is None
    assert get({}, runs, "r2") == "B"
    assert get({"r2": "C"}, runs, "r2") == "C"
    assert get({}, runs, "r9") is None
```
--- answer
```python
def compact(runs: list[dict]) -> dict:
    merged: dict = {}
    for run in reversed(runs):            # oldest first, so newer files overwrite
        merged.update(run)
    return {k: v for k, v in sorted(merged.items()) if v is not None}

def get(memtable: dict, runs: list[dict], key):
    if key in memtable:
        return memtable[key]
    for run in runs:
        if key in run:
            return run[key]               # may be None: deleted
    return None

assert compact([{"r2": None}, {"r1": "A", "r2": "old"}]) == {"r1": "A"}
```

Real engines merge files that are already sorted with a streaming k-way merge, so compaction needs little memory however large the files are, and they keep a tombstone until no older file could still hold the key.
:::

## Your design toolbox

Added in this lesson:

- A query without a usable index reads the whole table; read the query plan before guessing.
- B-trees give about four page reads at any size; they are the default for mixed workloads and ranges.
- Design composite indexes from queries: equality columns first, the sort or range column last; leftmost prefix only.
- Every index costs every write; index frequent queries, send rare ones to a replica or warehouse.
- LSM trees turn writes into sequential appends; pay for it with compaction and multi-file reads; use them for write-heavy, time-ordered data.

## Interview notes

### What to say in two minutes

"Orders live in PostgreSQL, whose B-tree indexes give about four page reads for a lookup among hundreds of millions of rows. I design indexes from the hot queries: 'my orders' is `WHERE customer = ? ORDER BY placed_at DESC LIMIT 20`, so a composite index on `(customer, placed_at)` serves it with no sort and stops after 20 rows. I keep indexes few because each one taxes every write, and send rare queries to a replica or warehouse. The rider location stream, 4,000 writes a second, write-mostly and time-ordered, goes to an LSM-based store such as Cassandra keyed by `(rider, time)` with a 30-day TTL: writes are sequential appends to a log and memtable, reads check a few files guarded by Bloom filters, and compaction cleans up."

### Trade-offs to name

| Choice | Buys | Costs |
|---|---|---|
| No index | Cheapest writes | Full scans; latency grows with the table |
| B-tree index | Fast lookups and ranges | Slower writes; space; random I/O |
| Composite index | Filter and sort served together | Only helps leftmost-prefix queries |
| Covering index | No table visits for hot reads | Bigger index; more write cost |
| LSM engine | High write throughput; good compression | Read and space amplification; compaction to tune |

### Follow-ups interviewers ask

- **"Why is the query still slow with an index?"** Wrong column order, a function on the column, low selectivity, or the planner's statistics are stale; show the plan.
- **"How does an LSM store handle deletes?"** It writes a tombstone; compaction drops the key and the tombstone later.
- **"What is write amplification?"** Bytes written to disk per byte the app writes; B-trees pay it on each update, LSMs pay it during compaction.
- **"How would you store time-series metrics?"** An LSM or time-series store, keyed by series and time, with downsampling and a TTL.

### The staff-level edge

- Index bloat and unused indexes are a real cost at scale; audit index usage and drop dead ones.
- Many "database is slow" incidents are one missing composite index or a plan change after statistics shift; pin the hot queries' plans in monitoring.
- LSM compaction competes with foreground traffic for disk; size disks for compaction bursts, not average writes.
- Choose engines per workload, not per company: one product commonly runs a B-tree database for orders and an LSM store for events.
