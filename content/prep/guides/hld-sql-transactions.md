---
id: hld-sql-transactions
title: "SQL, transactions and isolation, on Thali's Diwali coupon"
track: hld
kind: chapter
format: lesson
minutes: 60
summary: "Layer 5, the data: why a relational database is the default home for orders and money. Tables, keys and constraints; transactions and what ACID really promises; the isolation levels (read committed, snapshot or repeatable read, serializable) and the anomalies each allows: dirty reads, lost updates and write skew; and the everyday fixes: atomic conditional updates, unique constraints, row locks and optimistic versions. Learned on the night a 1,000-use Diwali coupon was used 1,137 times."
sources:
  - { title: "PostgreSQL documentation, chapter 13.2, Transaction isolation", url: "https://www.postgresql.org/docs/current/transaction-iso.html" }
  - { title: "PostgreSQL documentation, explicit locking (SELECT ... FOR UPDATE)", url: "https://www.postgresql.org/docs/current/explicit-locking.html" }
  - { title: "MySQL 8.4 reference manual, InnoDB transaction isolation levels", url: "https://dev.mysql.com/doc/refman/8.4/en/innodb-transaction-isolation-levels.html" }
  - { title: "Martin Kleppmann, Designing Data-Intensive Applications (O'Reilly, 2017), chapter 7, Transactions" }
  - { title: "Hal Berenson and others, A critique of ANSI SQL isolation levels (SIGMOD 1995)", url: "https://www.microsoft.com/en-us/research/publication/a-critique-of-ansi-sql-isolation-levels/" }
  - { title: "Mark Callaghan, SSDs, power loss protection and fsync latency (2026)", url: "https://smalldatum.blogspot.com/2026/01/ssds-power-loss-protection-and-fsync.html" }
  - { title: "Thali's tables, coupon and order numbers are planning assumptions for a made-up app, not measurements" }
lastVerified: 2026-12-22
---

## Before you start

Last week's lessons ended layer 3: stateless services that call each other safely. Those services keep nothing worth losing; it all lives in **layer 5, the data**. This week has three lessons on it: this one (what a database promises when many requests write at once), then how a database stores data on disk, then how it keeps copies. Last week's idempotency table already leaned on one database feature, the unique constraint. Now you will see the rest.

You need basic SQL: `SELECT`, `INSERT`, `UPDATE`, `WHERE`. If `UPDATE ... WHERE` is new to you, read any short SQL tutorial first; the examples here are small.

## The situation: Diwali at Thali

Marketing runs a coupon: **DIWALI100**, ₹100 off, for the **first 1,000 orders**, **one per customer**. The checkout code does what anyone would write first:

```text
count = SELECT count(*) FROM redemptions WHERE code = 'DIWALI100'
if count < 1000 and customer has not used it:
    INSERT INTO redemptions ...
```

At 8 pm the coupon goes live to 1M customers by push notification. Thousands tap in the same second. Next morning finance finds **1,137** redemptions, and 41 customers who got the discount twice by tapping on two phones. That is ₹13,700 nobody budgeted, and the audit asks a harder question: **what else in Thali reads, decides and then writes?**

The same night, the kitchen side had a smaller bug: an API server crashed between saving an order and lowering the "biryani left tonight" count, so the restaurant sold 2 more biryanis than it had.

:::think
Two checkouts run the coupon code above at the same moment, when 999 coupons are used. Write down, step by step, what each one reads and writes. How many redemptions are there at the end?
:::

## The obvious fix, and why it hurts

"Check again just before the insert." It narrows the window from milliseconds to microseconds, and at Diwali scale the window is still hit. Any **read, then decide in the app, then write** has a gap where someone else can write.

"Put a lock in the app server." Thali runs 13 API servers; a lock in one server's memory means nothing to the other twelve. (A distributed lock is possible, and week 7 has an optional chapter on it, but it is the wrong tool here.)

"Use Redis to count." Then the count lives in Redis and the redemptions in the database, and a crash between the two leaves them disagreeing. You have moved the bug, not fixed it.

The real fix is to let the **database** make the decision, in one place, in one step. To do that you need to know what a database actually promises.

## The idea, part 1: tables, keys and constraints

A relational database stores **tables** (rows and columns) and lets you ask for data with SQL. For Thali's orders, payments and coupons it is the default choice, because it gives three things that are hard to build yourself:

- **Keys and constraints.** A primary key or `UNIQUE` constraint makes duplicates impossible, whoever writes. A `CHECK` constraint (stock never below zero) and a foreign key (every order points at a real customer) make bad states impossible. The database enforces them on every write, from every server.
- **Transactions.** Several writes that succeed or fail as one.
- **Queries you did not plan for.** "Revenue per city last Diwali" is one SQL query, not a new pipeline.

The picture: a bank's ledger kept by one strict clerk. You may hand the clerk many slips at once; the clerk either posts all of them or none, refuses any slip that breaks the rules of the book, and never lets two people write on the same line at the same instant.

## The idea, part 2: transactions and ACID

A **transaction** groups statements: `BEGIN`, several writes, then `COMMIT`. **ACID** names the promises:

| Letter | Promise | What it means at Thali |
|---|---|---|
| Atomicity | All the writes happen, or none | An order is never saved without its stock change |
| Consistency | Constraints hold after every commit | Stock never below zero, one coupon per customer |
| Isolation | Concurrent transactions do not see each other's half-done work | Two checkouts behave as if they ran one after the other (how strictly: part 3) |
| Durability | Once committed, it survives a crash | The commit is written to disk (the log) before "OK" is returned |

Prove atomicity on the biryani bug. Python's built-in SQLite runs a real transaction for each `with db:` block:

```python
import sqlite3

db = sqlite3.connect(":memory:")
db.executescript("""
CREATE TABLE dishes (id TEXT PRIMARY KEY, left_tonight INTEGER NOT NULL CHECK (left_tonight >= 0));
CREATE TABLE orders (id TEXT PRIMARY KEY, customer TEXT, dish TEXT, amount INTEGER);
INSERT INTO dishes VALUES ('biryani', 2);
""")

def place_order(order_id: str, customer: str, crash_before_stock: bool = False) -> None:
    with db:   # BEGIN ... COMMIT, or ROLLBACK if anything raises
        db.execute("INSERT INTO orders VALUES (?, ?, 'biryani', 320)", (order_id, customer))
        if crash_before_stock:
            raise ConnectionError("server died here")
        db.execute("UPDATE dishes SET left_tonight = left_tonight - 1 WHERE id = 'biryani'")

place_order("o1", "asha")
try:
    place_order("o2", "ravi", crash_before_stock=True)
except ConnectionError:
    pass
orders = db.execute("SELECT count(*) FROM orders").fetchone()[0]
left = db.execute("SELECT left_tonight FROM dishes").fetchone()[0]
assert (orders, left) == (1, 1)          # o2 left no trace: no order without its stock change

place_order("o3", "meena")
try:
    place_order("o4", "kiran")           # the CHECK refuses a negative stock: the whole order rolls back
except sqlite3.IntegrityError:
    pass
assert db.execute("SELECT count(*), (SELECT left_tonight FROM dishes) FROM orders").fetchone() == (2, 0)
```

Notice the last two lines: the constraint did the stock check for you, and atomicity removed the order that broke it. No app-side "if stock > 0" needed, and none of its races.

## The idea, part 3: isolation and its anomalies

Isolation is the letter with the most fine print. Perfect isolation (**serializable**: the result is as if transactions ran one at a time) costs throughput, so databases offer weaker **isolation levels** and most apps run on one of them without knowing. Each weaker level allows some **anomalies**. Three matter most:

**Dirty read.** Reading another transaction's write before it commits. If it rolls back, you acted on data that never existed. Almost every database prevents this by default.

**Lost update.** Two transactions read the same value, both compute a new one in the app, both write; one write silently overwrites the other:

```python
stock = {"biryani": 100}
a_read = stock["biryani"]         # checkout A reads 100
b_read = stock["biryani"]         # checkout B reads 100
stock["biryani"] = a_read - 1     # A writes 99
stock["biryani"] = b_read - 1     # B writes 99: A's sale vanished
assert stock["biryani"] == 99     # two sales, one decrement
```

**Write skew.** Two transactions read the **same** facts, each decides that its write is allowed, and they write **different** rows. Neither overwrote the other, yet together they broke a rule. This is the Diwali bug exactly. Under snapshot isolation each transaction reads from a frozen picture taken when it started:

```python
redemptions = [f"c{i}" for i in range(999)]
snapshot_a = list(redemptions)          # A's picture: 999 used
snapshot_b = list(redemptions)          # B's picture: 999 used
if len(snapshot_a) < 1_000:
    redemptions.append("asha")          # A inserts its row
if len(snapshot_b) < 1_000:
    redemptions.append("ravi")          # B inserts a different row: no conflict seen
assert len(redemptions) == 1_001        # the cap is broken without any overwrite
```

Here is what the common levels allow, as PostgreSQL implements them (other databases differ in the details, which is why you name yours in an interview):

| Level | Dirty read | Lost update (app read-then-write) | Write skew | Notes |
|---|---|---|---|---|
| Read committed | No | **Yes** | **Yes** | PostgreSQL's default; Oracle's too |
| Repeatable read (snapshot isolation in PostgreSQL) | No | No: the second writer gets a serialization error | **Yes** | MySQL InnoDB's default is called repeatable read but behaves differently |
| Serializable | No | No | No | The database aborts one of two conflicting transactions; the app must retry it |

Step through the Diwali race at snapshot isolation, then the fix:

```scene
coupon-race
```

## The idea, part 4: the everyday fixes

You rarely need to switch the whole database to serializable. Four tools fix most races, from the one to try first:

1. **One atomic statement.** Do the check and the write in a single `UPDATE ... WHERE`. The database locks the row while it runs, so the check and the write cannot be split. `UPDATE coupons SET used = used + 1 WHERE code = 'DIWALI100' AND used < cap` either changes one row (you got a coupon) or none (sold out).
2. **A constraint.** `UNIQUE (code, customer)` makes the second redemption by the same customer fail, from any server, at any isolation level.
3. **A row lock.** `SELECT ... FOR UPDATE` locks the rows you read until you commit, for when the decision is too complex for one statement. Others wanting the same rows wait.
4. **Optimistic concurrency.** Store a `version` column. Read the row with its version, and write with `UPDATE ... SET ..., version = version + 1 WHERE id = ? AND version = ?`. If someone else wrote first, zero rows change and you re-read and retry. No lock is held while the user thinks. You will write this in the exercises.

And when a rule spans many rows and none of these fit, run that one transaction at **serializable** and retry it on a serialization error.

Prove the coupon fix, with tools 1 and 2 together:

```python
db.executescript("""
CREATE TABLE coupons (code TEXT PRIMARY KEY, used INTEGER NOT NULL, cap INTEGER NOT NULL);
CREATE TABLE redemptions (code TEXT, customer TEXT, order_id TEXT, UNIQUE (code, customer));
INSERT INTO coupons VALUES ('DIWALI100', 0, 1000);
""")

def redeem(code: str, customer: str, order_id: str) -> bool:
    try:
        with db:
            taken = db.execute("UPDATE coupons SET used = used + 1 WHERE code = ? AND used < cap", (code,))
            if taken.rowcount == 0:
                return False                 # sold out: nothing changed
            db.execute("INSERT INTO redemptions VALUES (?, ?, ?)", (code, customer, order_id))
            return True
    except sqlite3.IntegrityError:
        return False                         # this customer already has it: the +1 rolled back too

results = [redeem("DIWALI100", f"cust_{i % 1_100}", f"o{i}") for i in range(1_250)]
used = db.execute("SELECT used FROM coupons").fetchone()[0]
assert sum(results) == used == 1_000
assert db.execute("SELECT count(*) FROM redemptions").fetchone()[0] == 1_000
assert redeem("DIWALI100", "cust_5", "o9999") is False
```

1,250 attempts, 1,100 distinct customers, exactly 1,000 coupons, nobody twice. The counter row is now the one place every checkout must pass through, and it is also a **hot row**: every redemption waits its turn for that row's lock. If each checkout holds the lock for about 1 ms, the row serves about 1,000 checkouts a second. So a burst of 5,000 taps at 8 pm takes about a second to use up the 1,000 coupons, and everyone after that is refused without needing the lock. For a coupon with a million uses, one row would be too slow. You would split the counter into several rows (10 rows of 100 each) or hand out coupons from a pre-filled pool, ideas that come back in next week's sharding lesson.

## The change request: wallet top-ups

Product adds a **Thali wallet**. A customer can pay from it, and a refund goes back into it. The first version stores `balance` on the customer row, and the API does: read balance, check it covers the order, write `balance - amount`.

:::think
Which anomaly from part 3 does that code have? Give two fixes from part 4, and say which you would choose for money.
:::

It is the lost update (two orders paid from the same wallet at once both see ₹500 and both succeed), and if two **different** rows were involved it would be write skew. `UPDATE wallets SET balance = balance - 320 WHERE customer = ? AND balance >= 320` fixes the spend. For money, though, teams go one step further: keep an append-only **ledger** of entries (`+500 top-up`, `-320 order o9`), write each entry in the same transaction as the balance update, and treat the balance as a cache of the ledger's sum. Then every rupee can be explained, and a nightly job can check that balances match their ledgers. The payment-ledger timed design in week 11 builds this out.

:::qa
? Why not run everything at serializable and stop worrying?
You can, and some teams do (CockroachDB runs serializable by default). The costs are more aborted transactions under contention, which every caller must retry, and lower throughput on busy rows. Most teams keep the default level and use atomic statements, constraints and row locks where it matters.
? Is a transaction across two databases possible?
Yes, with two-phase commit, but it is slow and blocks if the coordinator dies, so most services avoid it. The usual patterns are the outbox (week 7) and sagas (an optional chapter), which give up "all at once" for "eventually, with compensation".
? Does SELECT ... FOR UPDATE hurt performance?
It makes other transactions wanting the same rows wait. Keep such transactions short, never wait on a user or a network call while holding the lock, and lock rows in the same order everywhere to avoid deadlocks (the database detects a deadlock and aborts one transaction, which you then retry).
? When is NoSQL a better home than SQL?
When the access pattern is simple and huge (key-value reads at millions per second), the shape varies a lot per record, or you need writes in many regions at once. Even then, money and inventory usually stay in a database with transactions. Pick by access pattern and guarantees, not fashion.
? What does durability cost?
Each commit waits for the log to reach disk (an fsync). The time depends on the disk: in one 2026 test, about 0.01 ms on a server SSD that can finish its writes after a power cut, a little under 1 ms on a cloud network disk, and about 3 ms on a consumer SSD. Databases batch many commits into one fsync (group commit), which is why thousands of commits a second are normal.
:::

## When not to use them

Do not open a transaction around a network call to another service or provider: you hold locks for the length of someone else's latency. Do not reach for serializable or row locks when one atomic `UPDATE` or a constraint does the job. Do not put analytics queries that scan millions of rows on the same primary that takes orders; send them to a replica (this week's third lesson) or a warehouse.

:::exercise Name the anomaly
For each, name the anomaly and the simplest fix. (a) Two riders accept the same delivery: the code reads `rider IS NULL`, then sets `rider = me`. (b) A restaurant must keep at least one manager on shift; two managers each check "another manager is on shift" and both sign off. (c) The admin page shows an order total from a transaction that later rolled back.
--- answer
(a) A race on one row: lost update. Fix with one atomic statement: `UPDATE deliveries SET rider = ? WHERE id = ? AND rider IS NULL`, and treat zero rows changed as "someone else got it".
(b) Write skew: both read the same shift rows and write different rows. Fix with `SELECT ... FOR UPDATE` on the shift's rows (so the second manager waits and then sees the change), or run that transaction at serializable and retry it.
(c) A dirty read. Any normal isolation level (read committed or above) prevents it; something has been set to read uncommitted.
:::

:::exercise Write optimistic concurrency
Rows are stored as `{id: {"value": ..., "version": n}}`. Finish `update_if_version(rows, row_id, expected_version, new_value)`: if the row's version equals `expected_version`, set the value, add 1 to the version, and return `True`; otherwise change nothing and return `False`. Then finish `add_to_balance(rows, row_id, amount)`: read the row, try the update with the version you read, and retry until it succeeds; return the number of tries it took.
--- starter python
```python
def update_if_version(rows: dict, row_id: str, expected_version: int, new_value) -> bool:
    ...   # your code

def add_to_balance(rows: dict, row_id: str, amount: int) -> int:
    ...   # your code
```
--- examples
```python
def test_matching_version_writes():
    """A write with the current version succeeds and bumps the version"""
    rows = {"w1": {"value": 500, "version": 3}}
    assert update_if_version(rows, "w1", 3, 180) is True
    assert rows["w1"] == {"value": 180, "version": 4}
```
--- tests
```python
def test_stale_version_changes_nothing():
    """A write with an old version is refused and changes nothing"""
    rows = {"w1": {"value": 500, "version": 3}}
    assert update_if_version(rows, "w1", 3, 180) is True
    assert update_if_version(rows, "w1", 3, 999) is False
    assert rows["w1"] == {"value": 180, "version": 4}

def test_add_to_balance_first_try():
    """With nobody else writing, one try is enough"""
    rows = {"w1": {"value": 500, "version": 0}}
    assert add_to_balance(rows, "w1", -320) == 1
    assert rows["w1"] == {"value": 180, "version": 1}

def test_add_to_balance_retries_after_a_conflict():
    """A concurrent write in between forces a retry and both changes survive"""
    rows = {"w1": {"value": 500, "version": 0}}
    real = update_if_version
    sneaked = []
    def racing(rows_, row_id, expected, new_value):
        if not sneaked:
            sneaked.append(1)
            real(rows_, row_id, rows_[row_id]["version"], rows_[row_id]["value"] + 100)  # a refund lands first
        return real(rows_, row_id, expected, new_value)
    globals()["update_if_version"] = racing
    try:
        tries = add_to_balance(rows, "w1", -320)
    finally:
        globals()["update_if_version"] = real
    assert tries == 2
    assert rows["w1"] == {"value": 280, "version": 2}
```
--- answer
```python
def update_if_version(rows: dict, row_id: str, expected_version: int, new_value) -> bool:
    row = rows[row_id]
    if row["version"] != expected_version:
        return False
    row["value"] = new_value
    row["version"] += 1
    return True

def add_to_balance(rows: dict, row_id: str, amount: int) -> int:
    tries = 0
    while True:
        tries += 1
        seen = dict(rows[row_id])                        # read value and version together
        if update_if_version(rows, row_id, seen["version"], seen["value"] + amount):
            return tries

wallets = {"w1": {"value": 500, "version": 0}}
assert add_to_balance(wallets, "w1", -320) == 1 and wallets["w1"]["value"] == 180
```

In SQL the same thing is `UPDATE wallets SET balance = ?, version = version + 1 WHERE id = ? AND version = ?`, where zero rows changed means "retry". Cap the retries in real code, and prefer the plain atomic `balance = balance + ?` when the new value does not need app logic.
:::

## Your design toolbox

Added in this lesson:

- Keep orders, payments, stock and coupons in a database with transactions; let constraints make bad states impossible.
- A transaction is all or nothing; never hold one open across a network call.
- Know your isolation level and its anomalies: read committed allows lost updates and write skew; snapshot allows write skew; serializable allows neither but needs retries.
- Fix races in the database: one atomic conditional `UPDATE`, a unique constraint, `SELECT ... FOR UPDATE`, or a version column.

## Interview notes

### What to say in two minutes

"Orders, payments and inventory go in a relational database such as PostgreSQL, because I need transactions and constraints. Placing an order is one transaction: insert the order, decrement stock with a `CHECK (stock >= 0)`, record the payment intent; all or nothing. The default isolation is read committed, so anything shaped like read-check-write is a race; I make it one atomic conditional update (`UPDATE ... SET used = used + 1 WHERE used < cap`), back it with unique constraints for one-per-customer rules, and use `SELECT ... FOR UPDATE` or serializable with retry where a rule spans rows. Money uses an append-only ledger plus a balance updated in the same transaction. Analytics read from replicas."

### Trade-offs to name

| Choice | Buys | Costs |
|---|---|---|
| Read committed | Throughput, few aborts | Lost updates and write skew unless you design for them |
| Snapshot / repeatable read | Stable reads within a transaction | Write skew still possible; some aborts |
| Serializable | No anomalies; simplest to reason about | Aborts under contention; every caller must retry |
| Atomic conditional UPDATE | No race, no extra locks held | Logic must fit one statement; hot row under heavy load |
| SELECT ... FOR UPDATE | Complex checks made safe | Waiting, deadlock risk, held locks |
| Optimistic versions | No locks during think time | Retries when conflicts are common |

### Follow-ups interviewers ask

- **"Two users book the last seat."** One atomic `UPDATE seats SET holder = ? WHERE id = ? AND holder IS NULL`, or a unique constraint on (show, seat); zero rows changed means sold.
- **"Your counter row is hot."** Split it into N rows and sum them, or pre-allocate tokens; or accept a small overshoot with a reconciliation step if the business allows.
- **"What does ACID's C mean, really?"** Mostly the application's invariants, enforced by constraints the database checks; the database alone cannot know your business rules.
- **"How does the database give each transaction a snapshot?"** MVCC: it keeps old row versions and each transaction reads the versions committed before it started, so readers do not block writers.

### The staff-level edge

- Isolation levels have the same names but different behaviour across databases (MySQL's repeatable read is not PostgreSQL's); name the database and the specific anomaly, not just the level.
- Most real race bugs are write skew hiding in "check, then insert" code; look for it in code review.
- Long transactions hurt everything: they hold locks, bloat MVCC versions, and block vacuum. Keep them short and never span a network call.
- Constraints are the last line of defence: even code paths you forgot about cannot write a bad row.
